"""Prueba del ingreso por usuario con un Supabase simulado (sin red, sin datos reales).

Corre: python pruebas/prueba_ingreso.py  (con streamlit y supabase instalados). Recorre clave equivocada, alta del
código del celular, código equivocado, ingreso, ficha, registro de accesos, segunda entrada, demo, renovación del token,
ingreso sin código, error de la clave de Supabase y cambio de contraseña. Termina con «OK: N controles» o con el primer error.
"""
import os, sys, time
os.environ.update(SUPABASE_URL="https://ejemplo.supabase.co", SUPABASE_KEY="clave-publica", INGRESO_USUARIOS="1",
                  APP_PASSWORD="no-se-usa", DEMO_PASSWORD="demo123", CODIGO_CELULAR="1")
import pathlib
APP = pathlib.Path(__file__).resolve().parent.parent / "app.py"
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from supabase_simulado import ESTADO, jwt  # noqa: E402


CONTROLES = 0


def control(ok, que):
    global CONTROLES
    CONTROLES += 1
    if not ok:
        raise AssertionError(que)


def hay(lista, texto):
    return any(texto in x.value for x in lista)


def acciones():
    return [f["accion"] for t, f in ESTADO["insertados"] if t == "registro_accesos"]


def entrar(at, correo, clave):
    ti = {t.label: t for t in at.text_input}
    ti["Correo"].input(correo); ti["Contraseña"].input(clave)
    [b for b in at.button if b.label == "Ingresar"][0].click(); at.run()


def codigo(at, valor):
    [t for t in at.text_input if t.label.startswith("Código")][0].input(valor)
    [b for b in at.button if b.label == "Confirmar"][0].click(); at.run()


# --- Con código del celular: clave mala, alta con QR, código malo, ingreso ---
at = AppTest.from_file(str(APP), default_timeout=90).run()
control(not at.exception, f"arranca: {at.exception}")
entrar(at, "profesional@ejemplo.com", "clave-mala")
control(hay(at.error, "Correo o contraseña incorrectos. Te quedan 4 intentos."), "clave mala descuenta un intento")
entrar(at, "profesional@ejemplo.com", "clave-buena")
control(hay(at.markdown, "Activá el código"), "primera vez: alta del código con QR")
codigo(at, "000000")
control(hay(at.error, "El código no es correcto"), "código malo")
codigo(at, "123 456")
control(not at.exception, f"sin excepciones: {at.exception}")
control(hay(at.markdown, "Paciente Prueba"), "adentro, con la ficha")
control(bool(ESTADO["auth_tokens"]), "el token de quien entró va en las consultas")
control(acciones() == ["Ingresó", "Abrió la ficha"], f"registro: {acciones()}")

# --- Segunda vez: pide solo el código ---
ESTADO["insertados"].clear()
at2 = AppTest.from_file(str(APP), default_timeout=90).run()
entrar(at2, "profesional@ejemplo.com", "clave-buena")
control(not hay(at2.markdown, "Activá el código") and hay(at2.markdown, "Código del celular"), "segunda vez: código sin QR")
codigo(at2, "123456")
control(hay(at2.markdown, "Paciente Prueba") and not at2.exception, "adentro la segunda vez")

# --- Demo desde el ingreso ---
at3 = AppTest.from_file(str(APP), default_timeout=90).run()
[t for t in at3.text_input if t.label == "Contraseña de la demo"][0].input("demo123")
[b for b in at3.button if b.label == "Entrar a la demo"][0].click(); at3.run()
control(hay(at3.warning, "Modo demo") and not at3.exception, "demo")

# --- Token vencido: se renueva solo ---
at2.session_state["auth"] = dict(at2.session_state["auth"], access=jwt(int(time.time()) - 10))
antes = ESTADO["refrescos"]; at2.run()
control(ESTADO["refrescos"] == antes + 1 and hay(at2.markdown, "Paciente Prueba"), "renueva el token y sigue adentro")

# --- Sin código del celular (como entra Cristina) ---
os.environ["CODIGO_CELULAR"] = "0"; ESTADO["factor_verificado"] = False; ESTADO["insertados"].clear()
at4 = AppTest.from_file(str(APP), default_timeout=90).run()
entrar(at4, "profesional@ejemplo.com", "clave-buena")
control(hay(at4.markdown, "Paciente Prueba") and not hay(at4.markdown, "Activá el código") and not at4.exception,
        "sin código: correo y contraseña y adentro")
control(acciones() == ["Ingresó", "Abrió la ficha"], f"registro sin código: {acciones()}")

# --- Correo con espacios y mayúsculas (el teclado del celular los mete) ---
os.environ["CODIGO_CELULAR"] = "0"; ESTADO["factor_verificado"] = False; ESTADO["insertados"].clear()
at_esp = AppTest.from_file(str(APP), default_timeout=90).run()
entrar(at_esp, " Profesional@Ejemplo. com ", "clave-buena")
control(hay(at_esp.markdown, "Paciente Prueba") and not at_esp.exception,
        "correo con espacios y mayúsculas: entra igual")

# --- Error que no es la contraseña: muestra la causa ---
at5 = AppTest.from_file(str(APP), default_timeout=90).run()
entrar(at5, "otro@ejemplo.com", "clave-rota")
control(hay(at5.error, "SUPABASE_KEY"), "clave de Supabase mal: lo dice")


# --- Cambiar contraseña (menú «Más») ---
def cambiar(at, actual, nueva, repetida):
    ti = {t.label: t for t in at.text_input}
    ti["Contraseña actual"].input(actual); ti["Nueva (mínimo 10 caracteres)"].input(nueva); ti["Repetir la nueva"].input(repetida)
    [b for b in at.button if b.label == "Cambiar contraseña"][0].click(); at.run()


cambiar(at4, "otra-cosa", "nueva-clave-123", "nueva-clave-123")
control(hay(at4.error, "La contraseña actual no es correcta."), "cambiar: actual equivocada")
cambiar(at4, "clave-buena", "nueva-clave-123", "nueva-clave-124")
control(hay(at4.error, "no coinciden"), "cambiar: no coinciden")
ESTADO["insertados"].clear()
cambiar(at4, "clave-buena", "nueva-clave-123", "nueva-clave-123")
control(hay(at4.success, "Listo") and ESTADO.get("clave_nueva") == "nueva-clave-123" and not at4.exception, "cambiar: bien")
control(acciones() == ["Cambió la contraseña"], f"registro del cambio: {acciones()}")

print(f"OK: {CONTROLES} controles")
