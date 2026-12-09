"""Piezas de pantalla: controles al cargar (puede_guardar), corregir con ✏️, borrar con confirmación, tarjetas y textos con formato."""
import html
import streamlit as st
import pandas as pd
from base_datos import (
    eliminar_medicacion,
)
from informes import (
    obtener_ultimo_registro,
)


def obtener_ultimo_peso_historial(df_peso):
    if df_peso is None or df_peso.empty:
        return 0.0

    df_tmp = df_peso.copy()

    if "fecha" in df_tmp.columns:
        df_tmp["fecha"] = pd.to_datetime(df_tmp["fecha"], errors="coerce")

    if "created_at" in df_tmp.columns:
        df_tmp["created_at"] = pd.to_datetime(df_tmp["created_at"], errors="coerce")

    columnas_sort = []
    ascending_sort = []

    if "fecha" in df_tmp.columns:
        columnas_sort.append("fecha")
        ascending_sort.append(False)

    if "created_at" in df_tmp.columns:
        columnas_sort.append("created_at")
        ascending_sort.append(False)

    if "id" in df_tmp.columns:
        columnas_sort.append("id")
        ascending_sort.append(False)

    if columnas_sort:
        df_tmp = df_tmp.sort_values(columnas_sort, ascending=ascending_sort)

    if "peso_kg" not in df_tmp.columns or df_tmp.empty:
        return 0.0

    peso = pd.to_numeric(df_tmp.iloc[0].get("peso_kg"), errors="coerce")

    if pd.isna(peso):
        return 0.0

    return float(peso)


def resetear_form_nuevo_paciente():
    return


def resetear_pruebas_funcionales():
    st.session_state["selector_prueba"] = "Caminata 6 minutos"
    st.session_state["valor_caminata"] = 0.0
    st.session_state["valor_prension"] = 0.0
    st.session_state["valor_silla"] = 0.0


def cargar_datos_paciente_en_widgets(paciente_actual, df_peso):
    if paciente_actual is None:
        return

    paciente_id = paciente_actual.get("id")
    peso_actual = obtener_ultimo_peso_historial(df_peso)

    resetear_pruebas_funcionales()

    st.session_state[f"peso_kg_{paciente_id}"] = float(peso_actual)
    st.session_state[f"inbody_peso_{paciente_id}"] = float(peso_actual)

    ultimo_peso = obtener_ultimo_registro(df_peso, "fecha")
    if ultimo_peso is not None:
        st.session_state[f"cintura_cm_{paciente_id}"] = float(ultimo_peso.get("cintura_cm")) if pd.notna(ultimo_peso.get("cintura_cm")) else 0.0
        st.session_state[f"cadera_cm_{paciente_id}"] = float(ultimo_peso.get("cadera_cm")) if pd.notna(ultimo_peso.get("cadera_cm")) else 0.0

    st.session_state["paciente_cargado_id"] = paciente_id


def puede_guardar(clave, control, valores):
    """control = (errores, avisos) de validaciones.py. Con errores no se guarda. Con avisos, la primera vez se muestran
    y se guarda recién si se toca Guardar de nuevo sin cambiar nada (valores = lo que se va a guardar)."""
    errores, avisos = control
    marca = f"_aviso_{clave}"
    if errores:
        st.session_state.pop(marca, None)
        st.error("No se guardó:\n\n" + "\n".join(f"- {e}" for e in errores))
        return False
    if not avisos:
        st.session_state.pop(marca, None)
        return True
    firma = repr(valores)
    if st.session_state.get(marca) == firma:
        st.session_state.pop(marca, None)
        return True
    st.session_state[marca] = firma
    st.warning("Revisá antes de guardar:\n\n" + "\n".join(f"- {a}" for a in avisos)
               + "\n\nSi está bien, tocá **Guardar** de nuevo.")
    return False


def cargar_para_corregir(tabla, paciente_id, registro_id, valores):
    """El ✏️ de una fila: pone los valores del registro en el formulario (en la vuelta siguiente, antes de dibujarlo)."""
    st.session_state[f"corrigiendo_{tabla}"] = (paciente_id, registro_id)
    st.session_state[f"_cargar_{tabla}"] = valores
    st.rerun()


def registro_en_correccion(tabla, paciente_id, texto):
    """Arriba del formulario: aplica los valores pendientes y, si se está corrigiendo, lo avisa con «Cancelar».
    Devuelve el id del registro que se corrige o None (carga nueva)."""
    for k, v in (st.session_state.pop(f"_cargar_{tabla}", None) or {}).items():
        st.session_state[k] = v
    actual = st.session_state.get(f"corrigiendo_{tabla}")
    if not actual or actual[0] != paciente_id:
        st.session_state.pop(f"corrigiendo_{tabla}", None)
        return None
    ca, cb = st.columns([4, 1], vertical_alignment="center")
    ca.info(f"Corrigiendo {texto}. Al guardar se reemplaza ese registro.")
    if cb.button("Cancelar corrección", key=f"cancelar_correccion_{tabla}", width="stretch"):
        terminar_correccion(tabla)
        st.rerun()
    return actual[1]


def terminar_correccion(tabla):
    st.session_state.pop(f"corrigiendo_{tabla}", None)


def _float0(v):
    try:
        v = float(v)
        return 0.0 if pd.isna(v) else v
    except (TypeError, ValueError):
        return 0.0


VIAS_MEDICACION = ["Oral", "Subcutánea", "Intravenosa", "Intramuscular", "Tópica", "Inhalatoria", "Otra"]


ESTADOS_MEDICACION = ["Activa", "Modificada", "Suspendida"]


def selector_medicacion_corregir(df_med, paciente_id):
    """Debajo del historial de medicación (una tabla sin botones por fila): elegir un registro para corregir o borrar."""
    filas = df_med.copy()
    filas["_fecha"] = pd.to_datetime(filas["fecha_cambio"], errors="coerce")
    filas = filas.sort_values("_fecha", ascending=False)

    def txt(v):
        return "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v).strip()

    opciones = {}
    for _, r in filas.iterrows():
        fecha = r["_fecha"].strftime("%d/%m/%Y") if pd.notna(r["_fecha"]) else "sin fecha"
        dosis = _valor_txt(r.get("dosis"), 2) if pd.notna(r.get("dosis")) else ""
        opciones[f"{fecha} · {txt(r.get('droga'))} {dosis} {txt(r.get('unidad'))} ({txt(r.get('estado'))})"] = r
    m1, m2, m3 = st.columns([4, 1, 1], vertical_alignment="bottom")
    elegido = m1.selectbox("Corregir o borrar un registro", list(opciones), key=f"med_elegido_{paciente_id}")
    r = opciones[elegido]
    if m2.button("✏️ Corregir", key=f"corregir_med_{paciente_id}", width="stretch"):
        valores = {
            f"med_droga_{paciente_id}": txt(r.get("droga")),
            f"med_dosis_{paciente_id}": _float0(r.get("dosis")),
            f"med_unidad_{paciente_id}": txt(r.get("unidad")),
            f"med_frecuencia_{paciente_id}": txt(r.get("frecuencia")),
            f"med_obs_{paciente_id}": txt(r.get("observaciones")),
        }
        if pd.notna(r["_fecha"]):
            valores[f"med_fecha_{paciente_id}"] = r["_fecha"].date()
        if txt(r.get("estado")) in ESTADOS_MEDICACION:
            valores[f"med_estado_{paciente_id}"] = txt(r.get("estado"))
        if txt(r.get("via_administracion")) in VIAS_MEDICACION:
            valores[f"med_via_{paciente_id}"] = txt(r.get("via_administracion"))
        cargar_para_corregir("medicacion", paciente_id, r["id"], valores)
    boton_borrar(m3, f"med_{r['id']}", f"el registro de {elegido}", eliminar_medicacion, r["id"], etiqueta="🗑 Borrar")


def peso_anterior(df_peso, fecha, excluir_id=None):
    """(fecha, kg) del último peso anterior a `fecha` (sin el registro que se corrige), para avisar saltos grandes."""
    if df_peso is None or df_peso.empty or "fecha" not in df_peso.columns:
        return None
    d = df_peso.copy()
    d["fecha"] = pd.to_datetime(d["fecha"], errors="coerce").dt.date
    d = d[d["fecha"].notna() & (d["fecha"] < fecha)]
    if excluir_id is not None and "id" in d.columns:
        d = d[d["id"] != excluir_id]
    if d.empty:
        return None
    r = d.sort_values("fecha").iloc[-1]
    return (r["fecha"], _float0(r.get("peso_kg")) or None)


def boton_borrar(col, clave, descripcion, funcion, registro_id, etiqueta="🗑"):
    """Borrar pide confirmación: el primer toque muestra «¿Borrar …?» con Sí / No."""
    if col.button(etiqueta, key=f"btn_borrar_{clave}", help="Borrar"):
        st.session_state["_borrar_pendiente"] = clave
        st.rerun()
    if st.session_state.get("_borrar_pendiente") != clave:
        return
    with st.container(border=True, key=f"confirmar_borrar_{clave}"):
        st.warning(f"¿Borrar {descripcion}? No se puede deshacer.")
        si, no, _ = st.columns([1, 1, 3])
        if si.button("Sí, borrar", key=f"si_borrar_{clave}", type="primary", width="stretch"):
            st.session_state.pop("_borrar_pendiente", None)
            try:
                funcion(registro_id)
                st.rerun()
            except Exception as e:
                st.error(f"No se pudo borrar: {e}")
        if no.button("No", key=f"no_borrar_{clave}", width="stretch"):
            st.session_state.pop("_borrar_pendiente", None)
            st.rerun()


def obtener_ultimo_id_peso(df_peso):
    if df_peso is None or df_peso.empty or "id" not in df_peso.columns:
        return None

    df_tmp = df_peso.copy()

    if "fecha" in df_tmp.columns:
        df_tmp["fecha"] = pd.to_datetime(df_tmp["fecha"], errors="coerce")
    if "created_at" in df_tmp.columns:
        df_tmp["created_at"] = pd.to_datetime(df_tmp["created_at"], errors="coerce")

    columnas_sort = []
    ascending_sort = []

    if "fecha" in df_tmp.columns:
        columnas_sort.append("fecha")
        ascending_sort.append(False)

    if "created_at" in df_tmp.columns:
        columnas_sort.append("created_at")
        ascending_sort.append(False)

    columnas_sort.append("id")
    ascending_sort.append(False)

    df_tmp = df_tmp.sort_values(columnas_sort, ascending=ascending_sort)
    return int(df_tmp.iloc[0]["id"])


def obtener_ultimo_id_inbody(df_inbody):
    if df_inbody is None or df_inbody.empty or "id" not in df_inbody.columns:
        return None

    df_tmp = df_inbody.copy()

    if "fecha" in df_tmp.columns:
        df_tmp["fecha"] = pd.to_datetime(df_tmp["fecha"], errors="coerce")
        df_tmp = df_tmp.sort_values(["fecha", "id"], ascending=[False, False])
    else:
        df_tmp = df_tmp.sort_values("id", ascending=False)

    return int(df_tmp.iloc[0]["id"])


def _fecha_ar(v):
    f = pd.to_datetime(v, errors="coerce")
    return f.strftime("%d/%m/%Y") if pd.notna(f) else ("" if v is None else str(v))


def _valor_txt(v, dec=1):
    try:
        if v is None or pd.isna(v):
            return "-"
        return f"{float(v):.{dec}f}".replace(".", ",")
    except (TypeError, ValueError):
        return str(v)


def datos_html(items):
    """Datos calculados como tarjetitas: [(título, valor, detalle)]."""
    return '<div class="ef-datos">' + "".join(
        f'<div class="ef-dato"><div class="t">{html.escape(str(t))}</div><div class="v">{html.escape(str(v))}</div>'
        + (f'<div class="d">{html.escape(str(d))}</div>' if d else "") + "</div>"
        for t, v, d in items
    ) + "</div>"


# Indicadores del paciente
def _num(v, dec=1):
    return f"{float(v):.{dec}f}".replace(".", ",")


def _kpi(titulo, valor, detalle="", clase="", chico=False):
    return (f'<div class="ef-kpi"><div class="t">{html.escape(titulo)}</div>'
            f'<div class="v{" chico" if chico else ""}">{html.escape(valor)}</div>'
            f'<div class="d {clase}">{html.escape(detalle)}</div></div>')
