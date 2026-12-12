"""Ingreso a la app: contraseña compartida o usuario de Supabase Auth (con código del celular opcional), bloqueo por intentos, cierre por inactividad y cambio de contraseña."""
import base64
import hmac
import json
import os
import re
import threading
import time
import urllib.parse
import streamlit as st
from comun import (
    INGRESO_USUARIOS,
    _nuevo_cliente,
    pedir_codigo_celular,
    secreto,
)
from estilo import (
    ICONO_B64,
)
from base_datos import (
    registrar,
)


# Seguridad del ingreso (09/12/2026):
#  - 5 contraseñas equivocadas desde la misma conexión = 15 minutos sin poder probar (el contador es del servidor, no de la
#    pestaña: abrir otra pestaña no lo reinicia). Corre una sola réplica, así que alcanza con tenerlo en memoria.
#  - La sesión se cierra sola después de 30 minutos sin usar la app (se vuelve a pedir la contraseña).
INTENTOS_MAX = 5


BLOQUEO_MIN = 15


INACTIVIDAD_MIN = float(os.environ.get("INACTIVIDAD_MIN", "30"))  # se puede cambiar para probar


@st.cache_resource
def _intentos_fallidos():
    """{origen: [momentos de los intentos fallidos]} compartido por todas las sesiones del servidor."""
    return {"lock": threading.Lock(), "por_origen": {}}


def _origen_conexion():
    try:
        reenviado = st.context.headers.get("X-Forwarded-For", "")
        if reenviado:
            return reenviado.split(",")[0].strip()
        return st.context.ip_address or "local"
    except Exception:
        return "local"


def _minutos_bloqueado(origen):
    reg = _intentos_fallidos()
    ahora = time.time()
    with reg["lock"]:
        recientes = [t for t in reg["por_origen"].get(origen, []) if ahora - t < BLOQUEO_MIN * 60]
        reg["por_origen"][origen] = recientes
        if len(recientes) >= INTENTOS_MAX:
            return max(1, int((BLOQUEO_MIN * 60 - (ahora - recientes[-INTENTOS_MAX])) // 60) + 1)
    return 0


def _anotar_fallo(origen):
    reg = _intentos_fallidos()
    with reg["lock"]:
        reg["por_origen"].setdefault(origen, []).append(time.time())
        return len(reg["por_origen"][origen])


def _limpiar_fallos(origen):
    reg = _intentos_fallidos()
    with reg["lock"]:
        reg["por_origen"].pop(origen, None)


def _normalizar_correo(correo):
    """Correo listo para Supabase: sin espacios (ni en el medio: el teclado del celular los mete) y en minusculas."""
    return "".join((correo or "").split()).lower()


def _clave_correcta(ingresada, esperada):
    return bool(esperada) and hmac.compare_digest(str(ingresada).encode(), str(esperada).encode())


def _vence_token(token):
    try:
        carga = token.split(".")[1]
        carga += "=" * (-len(carga) % 4)
        return int(json.loads(base64.urlsafe_b64decode(carga)).get("exp", 0))
    except Exception:
        return 0


def _guardar_tokens(sesion):
    st.session_state["auth"] = {
        "access": sesion.access_token,
        "refresh": sesion.refresh_token,
        "usuario_id": str(sesion.user.id) if sesion.user else st.session_state.get("auth", {}).get("usuario_id"),
        "email": (sesion.user.email if sesion.user else None) or st.session_state.get("auth", {}).get("email"),
    }


def _sesion_del_usuario(cliente):
    """Pone en el cliente el token de quien entró; si está por vencer, lo renueva. Si no se puede, vuelve al ingreso."""
    auth = st.session_state.get("auth")
    try:
        if not auth:
            raise RuntimeError("sin sesión")
        if _vence_token(auth["access"]) <= time.time() + 60:
            r = cliente.auth.refresh_session(auth["refresh"])
            _guardar_tokens(r.session)
            auth = st.session_state["auth"]
        cliente.postgrest.auth(auth["access"])
    except Exception:
        st.session_state.clear()
        st.session_state["aviso_inactividad"] = True
        st.rerun()


def _codigo_valido(codigo):
    codigo = re.sub(r"\D", "", codigo or "")
    return codigo if len(codigo) == 6 else None


def _terminar_ingreso(cliente):
    _guardar_tokens(cliente.auth.get_session())
    for k in ("ingreso_paso", "ingreso_factor", "ingreso_qr", "ingreso_secreto", "_cli_ingreso"):
        st.session_state.pop(k, None)
    st.session_state["acceso_ok"] = True
    st.session_state["modo_demo"] = False
    st.session_state["ultima_actividad"] = time.time()
    st.session_state["registrar_ingreso"] = True
    st.rerun()


CLAVE_MIN = 10


def _cambiar_contrasena():
    """Formulario del menú «Más»: verifica la contraseña actual (cuenta como intento, igual que el ingreso) y pone la nueva."""
    with st.expander("Cambiar contraseña"):
        with st.form("form_cambiar_clave", border=False, clear_on_submit=True):
            actual = st.text_input("Contraseña actual", type="password")
            nueva = st.text_input(f"Nueva (mínimo {CLAVE_MIN} caracteres)", type="password")
            repetida = st.text_input("Repetir la nueva", type="password")
            cambiar = st.form_submit_button("Cambiar contraseña", width="stretch")
        if not cambiar:
            return
        if len(nueva) < CLAVE_MIN:
            st.error(f"La nueva tiene que tener al menos {CLAVE_MIN} caracteres.")
            return
        if nueva != repetida:
            st.error("La nueva y la repetida no coinciden.")
            return
        if nueva == actual:
            st.error("La nueva tiene que ser distinta de la actual.")
            return
        origen = _origen_conexion()
        bloqueo = _minutos_bloqueado(origen)
        if bloqueo:
            st.error(f"Demasiados intentos equivocados. Probá de nuevo en {bloqueo} minutos.")
            return
        correo = (st.session_state.get("auth") or {}).get("email")
        cli = _nuevo_cliente()
        try:
            cli.auth.sign_in_with_password({"email": correo, "password": actual})
        except Exception as e:
            texto = str(e).lower()
            if "invalid login credentials" in texto or "invalid_credentials" in texto:
                _anotar_fallo(origen)
                time.sleep(1)
                st.error("La contraseña actual no es correcta.")
            else:
                st.error(f"No se pudo verificar la contraseña actual: {str(e)[:160]}")
            return
        try:
            cli.auth.update_user({"password": nueva})
        except Exception as e:
            st.error(f"No se pudo cambiar: {str(e)[:160]}")
            return
        _limpiar_fallos(origen)
        _guardar_tokens(cli.auth.get_session())
        registrar("Cambió la contraseña")
        st.success("Listo: la próxima vez entrá con la contraseña nueva.")


def _ingreso_usuarios(centro, origen):
    paso = st.session_state.get("ingreso_paso", "clave")
    cli = st.session_state.get("_cli_ingreso")
    with centro:
        if paso == "clave":
            with st.form("form_ingreso", border=True):
                correo = st.text_input("Correo")
                clave = st.text_input("Contraseña", type="password")
                entrar = st.form_submit_button("Ingresar", type="primary", width="stretch")
            if not entrar:
                return
            bloqueo = _minutos_bloqueado(origen)
            if bloqueo:
                st.error(f"Demasiados intentos equivocados. Probá de nuevo en {bloqueo} minutos.")
                return
            try:
                cli = _nuevo_cliente()
                cli.auth.sign_in_with_password({"email": _normalizar_correo(correo), "password": clave})
            except Exception as e:
                texto = str(e).lower()
                if "invalid login credentials" not in texto and "invalid_credentials" not in texto:
                    # No es la contraseña: clave de la app mal cargada, correo sin confirmar, servicio caído. Se muestra la
                    # causa (no tiene datos de nadie) y no cuenta como intento equivocado.
                    if "not confirmed" in texto:
                        st.error("El usuario todavía no está confirmado: en Supabase → Authentication → Users, confirmarlo.")
                    elif "api key" in texto or "apikey" in texto or "jwt" in texto:
                        st.error("La app no pudo usar la clave de Supabase (SUPABASE_KEY): revisar que sea la clave pública (anon).")
                    else:
                        st.error(f"No se pudo verificar el ingreso: {str(e)[:160]}")
                    return
                fallos = _anotar_fallo(origen)
                time.sleep(1)
                restan = INTENTOS_MAX - fallos
                st.error("Demasiados intentos equivocados. Probá de nuevo en 15 minutos." if restan <= 0 else
                         f"Correo o contraseña incorrectos. Te queda{'n' if restan > 1 else ''} {restan} intento{'s' if restan > 1 else ''}.")
                return
            _limpiar_fallos(origen)
            st.session_state["_cli_ingreso"] = cli
            factores = cli.auth.mfa.list_factors()
            if not factores.totp and not pedir_codigo_celular():
                _terminar_ingreso(cli)
            if factores.totp:
                st.session_state["ingreso_factor"] = factores.totp[0].id
                st.session_state["ingreso_paso"] = "codigo"
            else:
                # Primera vez: se da de alta el código del celular (si quedó uno a medias, se borra y se empieza de nuevo)
                for f in factores.all:
                    if f.factor_type == "totp" and f.status != "verified":
                        cli.auth.mfa.unenroll({"factor_id": f.id})
                alta = cli.auth.mfa.enroll({"factor_type": "totp", "friendly_name": "Celular",
                                            "issuer": "Método Dra. Petratti"})
                st.session_state["ingreso_factor"] = alta.id
                st.session_state["ingreso_qr"] = alta.totp.qr_code
                st.session_state["ingreso_secreto"] = alta.totp.secret
                st.session_state["ingreso_paso"] = "alta"
            st.rerun()

        if cli is None:
            st.session_state.pop("ingreso_paso", None)
            st.rerun()

        if paso == "alta":
            st.markdown("**Activá el código del celular** (se hace una sola vez)")
            st.caption("1. Instalá Google Authenticator o Microsoft Authenticator en tu celular. "
                       "2. Tocá «+» y escaneá este código. 3. Escribí abajo los 6 números que muestra.")
            svg = st.session_state["ingreso_qr"].split(",", 1)[1]
            st.markdown(f'<div style="text-align:center"><img alt="Código QR" width="200" '
                        f'src="data:image/svg+xml;utf8,{urllib.parse.quote(svg)}"></div>', unsafe_allow_html=True)
            with st.expander("No puedo escanear: cargar la clave a mano"):
                st.code(st.session_state["ingreso_secreto"], language=None)
        else:
            st.markdown("**Código del celular**")
            st.caption("Abrí la app de códigos de tu celular y escribí los 6 números de «Método Dra. Petratti».")

        with st.form("form_codigo", border=True):
            codigo = st.text_input("Código de 6 números", max_chars=7)
            listo = st.form_submit_button("Confirmar", type="primary", width="stretch")
        if st.button("Volver", key="ingreso_volver"):
            for k in ("ingreso_paso", "ingreso_factor", "ingreso_qr", "ingreso_secreto", "_cli_ingreso"):
                st.session_state.pop(k, None)
            st.rerun()
        if not listo:
            return
        bloqueo = _minutos_bloqueado(origen)
        if bloqueo:
            st.error(f"Demasiados intentos equivocados. Probá de nuevo en {bloqueo} minutos.")
            return
        valor = _codigo_valido(codigo)
        try:
            if not valor:
                raise ValueError("formato")
            cli.auth.mfa.challenge_and_verify({"factor_id": st.session_state["ingreso_factor"], "code": valor})
        except Exception:
            _anotar_fallo(origen)
            time.sleep(1)
            st.error("El código no es correcto o ya venció. Probá con el que muestra ahora el celular.")
            return
        _limpiar_fallos(origen)
        _terminar_ingreso(cli)


def verificar_acceso():
    if st.session_state.get("acceso_ok", False) and INGRESO_USUARIOS and not st.session_state.get("modo_demo") \
            and not st.session_state.get("auth"):
        st.session_state.clear()   # entró con la contraseña compartida antes del cambio: vuelve a entrar con su usuario
    if st.session_state.get("acceso_ok", False):
        ultima = st.session_state.get("ultima_actividad", time.time())
        if time.time() - ultima > INACTIVIDAD_MIN * 60:
            st.session_state.clear()
            st.session_state["aviso_inactividad"] = True
        else:
            st.session_state["ultima_actividad"] = time.time()
            return

    _, centro, _ = st.columns([1, 1.3, 1])
    with centro:
        st.markdown(
            f'''<div class="ef-login"><img src="data:image/png;base64,{ICONO_B64}" alt="">
            <div class="n">Método Dra. Petratti</div><div class="s">Evaluación funcional</div></div>''',
            unsafe_allow_html=True
        )
        if st.session_state.pop("aviso_inactividad", False):
            st.info(f"La sesión se cerró después de {INACTIVIDAD_MIN:g} minutos sin uso. Volvé a ingresar.")
        if INGRESO_USUARIOS:
            entrar = False
        else:
            with st.form("form_acceso", border=True):
                clave = st.text_input("Contraseña", type="password")
                entrar = st.form_submit_button("Ingresar", type="primary", width="stretch")

    if INGRESO_USUARIOS:
        _ingreso_usuarios(centro, _origen_conexion())
        if secreto("DEMO_PASSWORD") and not st.session_state.get("ingreso_paso"):
            with centro:
                with st.expander("Ver la demo (pacientes de ejemplo)"):
                    with st.form("form_demo", border=False):
                        clave = st.text_input("Contraseña de la demo", type="password")
                        if st.form_submit_button("Entrar a la demo"):
                            origen = _origen_conexion()
                            if _minutos_bloqueado(origen):
                                st.error("Demasiados intentos equivocados. Probá más tarde.")
                            elif _clave_correcta(clave, secreto("DEMO_PASSWORD")):
                                _limpiar_fallos(origen)
                                st.session_state.update(acceso_ok=True, modo_demo=True, ultima_actividad=time.time())
                                st.rerun()
                            else:
                                _anotar_fallo(origen)
                                st.error("Contraseña incorrecta.")
        st.stop()

    if entrar:
        origen = _origen_conexion()
        bloqueo = _minutos_bloqueado(origen)
        if bloqueo:
            with centro:
                st.error(f"Demasiados intentos equivocados. Probá de nuevo en {bloqueo} minutos.")
            st.stop()

        if _clave_correcta(clave, secreto("APP_PASSWORD")):
            _limpiar_fallos(origen)
            st.session_state["acceso_ok"] = True
            st.session_state["modo_demo"] = False
            st.session_state["ultima_actividad"] = time.time()
            st.rerun()
        elif _clave_correcta(clave, secreto("DEMO_PASSWORD")):
            _limpiar_fallos(origen)
            st.session_state["acceso_ok"] = True
            st.session_state["modo_demo"] = True
            st.session_state["ultima_actividad"] = time.time()
            st.rerun()
        else:
            fallos = _anotar_fallo(origen)
            time.sleep(1)  # frena a quien prueba claves en serie
            with centro:
                if fallos >= INTENTOS_MAX:
                    st.error(f"Demasiados intentos equivocados. Probá de nuevo en {BLOQUEO_MIN} minutos.")
                else:
                    restan = INTENTOS_MAX - fallos
                    st.error(f"Contraseña incorrecta. Te queda{'n' if restan > 1 else ''} {restan} intento{'s' if restan > 1 else ''}.")

    st.stop()
