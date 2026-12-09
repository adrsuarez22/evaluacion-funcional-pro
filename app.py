"""App de evaluación funcional (Streamlit): las pantallas. Las piezas están en comun, estilo, ingreso, base_datos,
informes, componentes, calculos y validaciones (ver CLAUDE.md)."""
import html

import streamlit as st
import pandas as pd
import altair as alt
from datetime import date
from supabase import Client


from calculos import (
    calcular_edad_desde_fecha,
    color_estado_corporal,
    calcular_icc,
    calcular_ica,
    clasificacion_icc,
    clasificacion_ica,
    clasificar_imc,
    evaluar_perfil_morfofuncional,
    color_clasificacion,
    rango_percentilar,
    interpretacion_clinica,
    grupo_edad_prension,
    grupo_edad_silla,
    obtener_altura_referencia_caminata,
    calcular_resultado,
)
from validaciones import (
    validar_paciente,
    validar_peso,
    validar_prueba,
    validar_inbody,
    validar_medicacion,
)
from comun import (
    usar_cliente,
    INGRESO_USUARIOS,
    SUPABASE_KEY,
    SUPABASE_URL,
    _nuevo_cliente,
    es_modo_demo,
    hoy_usuario,
    usuario_actual_id,
)
from estilo import (
    ICONO_APP,
    ICONO_B64,
    aplicar_estilo,
)
from ingreso import (
    _cambiar_contrasena,
    _sesion_del_usuario,
    verificar_acceso,
)
from base_datos import (
    actualizar_paciente,
    eliminar_evaluacion,
    eliminar_paciente,
    eliminar_registro_corporal,
    eliminar_registro_peso,
    guardar_evaluacion,
    guardar_inbody,
    guardar_medicacion,
    guardar_paciente,
    guardar_peso,
    obtener_historial_inbody,
    obtener_historial_medicacion,
    obtener_historial_paciente,
    obtener_historial_peso,
    obtener_paciente_por_nombre,
    obtener_pacientes,
    registrar,
)
from informes import (
    color_estado_global_informe,
    construir_ficha_paciente,
    enriquecer_historial_corporal,
    generar_excel_general,
    generar_informe_integrado_paciente,
    generar_pdf_paciente,
)
from componentes import (
    ESTADOS_MEDICACION,
    VIAS_MEDICACION,
    _fecha_ar,
    _float0,
    _kpi,
    _num,
    _valor_txt,
    boton_borrar,
    cargar_datos_paciente_en_widgets,
    cargar_para_corregir,
    datos_html,
    obtener_ultimo_id_inbody,
    obtener_ultimo_id_peso,
    peso_anterior,
    puede_guardar,
    registro_en_correccion,
    resetear_pruebas_funcionales,
    selector_medicacion_corregir,
    terminar_correccion,
)




# =========================================================
# PREPARACION DATASET ESTADISTICO
# =========================================================


# =========================================================
# CONFIG
# =========================================================

st.set_page_config(
    page_title="Método Dra. Petratti",
    page_icon=str(ICONO_APP) if ICONO_APP.exists() else "💪",
    layout="wide"
)


# =========================================================
# ESTILO (restyling 09/12/2026: colores del logo, tarjetas blancas, encabezado con la marca)
# =========================================================


aplicar_estilo()


# =========================================================
# CONTROL DE ACCESO
# =========================================================


verificar_acceso()


# =========================================================
# SESION
# =========================================================


# =========================================================
# SUPABASE
# =========================================================
if not SUPABASE_URL or not SUPABASE_KEY:
    st.error("Falta configurar la conexión a la base (SUPABASE_URL y SUPABASE_KEY).")
    st.stop()

# Un cliente por vuelta de la página. Con ingreso por usuario lleva el token de quien entró: la base (RLS) le muestra
# solo sus pacientes. Sin ingreso por usuario, como antes (la clave de la app).
supabase: Client = _nuevo_cliente()
if INGRESO_USUARIOS and not es_modo_demo():
    _sesion_del_usuario(supabase)
usar_cliente(supabase)  # base_datos.py lo toma de acá (por hilo: cada vuelta de cada sesión tiene el suyo)

# =========================================================
# SESSION STATE / ESTADO UI
# =========================================================
if "mostrar_form_nuevo_paciente" not in st.session_state:
    st.session_state["mostrar_form_nuevo_paciente"] = False

if "paciente_id_seleccionado" not in st.session_state:
    st.session_state["paciente_id_seleccionado"] = None

if "paciente_cargado_id" not in st.session_state:
    st.session_state["paciente_cargado_id"] = None

if "busqueda_paciente" not in st.session_state:
    st.session_state["busqueda_paciente"] = ""

if "limpiar_busqueda_pendiente" not in st.session_state:
    st.session_state["limpiar_busqueda_pendiente"] = False

if "paciente_nombre_pendiente" not in st.session_state:
    st.session_state["paciente_nombre_pendiente"] = None

if "selector_paciente" not in st.session_state:
    st.session_state["selector_paciente"] = None

if "mostrar_form_editar_paciente" not in st.session_state:
    st.session_state["mostrar_form_editar_paciente"] = False


# =========================================================
# LECTURAS CACHEADAS
# =========================================================


# =========================================================
# TABLAS NORMATIVAS
# =========================================================


# =========================================================
# LECTURAS EN MODO DEMO
# =========================================================
# Los pacientes de demostración viven en demo_data.py, no en Supabase. Acá se
# arman las mismas estructuras que devuelven las lecturas reales, calculando
# los derivados (IMC, ICC, ICA, percentiles) con las funciones de la app para
# que la demo sea coherente con las tablas de referencia.
#
# El ruteo se hace en un wrapper y no adentro de las funciones cacheadas: el
# cache de @st.cache_data es compartido entre sesiones y mezclaría los datos
# de demostración con los reales.


# Puertas de entrada: la app sigue llamando a estos nombres.


# =========================================================
# BASE DE DATOS - ESCRITURAS
# =========================================================


# =========================================================
# CONTROLES AL CARGAR, CORRECCIÓN Y BORRADO CON CONFIRMACIÓN
# =========================================================


# =========================================================
# UTILIDADES PACIENTE / FICHA
# =========================================================


# =========================================================
# UTILIDADES CLÍNICAS - COMPOSICIÓN CORPORAL
# =========================================================


# =========================================================
# EXPORTACIÓN EXCEL
# =========================================================


# =========================================================
# EXCEL GENERAL: HOJA «RESUMEN» (09/12/2026, Adrián: descriptiva de edad, sexo, IMC y medicación, con gráficos)
# =========================================================


# =========================================================
# EXPORTACIÓN PDF
# =========================================================


    


# =========================================================
# UTILIDADES CLÍNICAS - FUNCIONALES
# =========================================================


# =========================================================
# UI
# =========================================================
if st.session_state.pop("registrar_ingreso", False):
    registrar("Ingresó")

pacientes = obtener_pacientes()

if not pacientes:
    st.warning("No hay pacientes cargados.")
    st.stop()

st.markdown(
    f'''<div class="ef-banda"><div class="ef-marca"><img src="data:image/png;base64,{ICONO_B64}" alt="">
    <div><div class="ef-nombre">Método Dra. Petratti</div>
    <div class="ef-sub">Evaluación clínica de condición física y riesgo cardiometabólico</div></div></div>
    <div class="ef-by">by velkis</div></div>''',
    unsafe_allow_html=True
)

if es_modo_demo():
    st.warning("Modo demo: pacientes de ejemplo y solo lectura, no se guarda ni se elimina nada.")

# =========================================================
# ENCABEZADO
# =========================================================
barra_pacientes = st.container(border=True, key="barra_pacientes")
with barra_pacientes:
    top1, top_sel, top_nuevo = st.columns([2, 3, 1.25], vertical_alignment="bottom")

with top_nuevo:
    if st.button("＋ Nuevo paciente", key="btn_mostrar_form_nuevo_paciente", type="primary", width="stretch"):
        st.session_state["mostrar_form_nuevo_paciente"] = True
        st.session_state["mostrar_form_editar_paciente"] = False

with top1:

    if st.session_state.get("limpiar_busqueda_pendiente", False):
        st.session_state["busqueda_paciente"] = ""
        st.session_state["limpiar_busqueda_pendiente"] = False

    busqueda_paciente = st.text_input(
        "Buscar paciente",
        placeholder="Escribí nombre o parte del nombre...",
        key="busqueda_paciente"
    )

with top_sel:
    busqueda_normalizada = busqueda_paciente.strip().lower()

    if busqueda_normalizada:
        pacientes_filtrados = [
            p for p in pacientes
            if busqueda_normalizada in str(p.get("nombre", "")).strip().lower()
        ]
    else:
        pacientes_filtrados = pacientes

    if not pacientes_filtrados:
        st.warning("No se encontraron pacientes con esa búsqueda.")
        st.stop()

    paciente_id_preseleccionado = st.session_state.get("paciente_id_seleccionado")
    paciente_nombre_pendiente = st.session_state.get("paciente_nombre_pendiente")

    etiquetas = []
    mapa_etiqueta_id = {}

    for p in pacientes_filtrados:
        etiqueta = f"{p['nombre']} | ID {p['id']}"

        if p.get("fecha_nacimiento"):
            etiqueta += f" | Nac: {p['fecha_nacimiento']}"

        etiquetas.append(etiqueta)
        mapa_etiqueta_id[etiqueta] = p["id"]

    indice_default = 0
    if paciente_id_preseleccionado is not None:
        for i, p in enumerate(pacientes_filtrados):
            if p.get("id") == paciente_id_preseleccionado:
                indice_default = i
                break
    elif paciente_nombre_pendiente:
        for i, p in enumerate(pacientes_filtrados):
            if str(p.get("nombre", "")).strip().lower() == paciente_nombre_pendiente:
                indice_default = i
                break

    etiqueta_preseleccionada = etiquetas[indice_default] if etiquetas else None

    if st.session_state.get("selector_paciente") not in etiquetas and etiqueta_preseleccionada is not None:
        st.session_state["selector_paciente"] = etiqueta_preseleccionada

    if paciente_nombre_pendiente:
        for etiqueta in etiquetas:
            if paciente_nombre_pendiente == str(etiqueta).split(" | ID ")[0].strip().lower():
                st.session_state["selector_paciente"] = etiqueta
                st.session_state["paciente_nombre_pendiente"] = None
                break

    seleccion = st.selectbox(
        "Seleccionar paciente",
        etiquetas,
        key="selector_paciente"
    )

    paciente_id = mapa_etiqueta_id[seleccion]
    paciente_actual = next(p for p in pacientes_filtrados if p["id"] == paciente_id)
    paciente_nombre = paciente_actual["nombre"]

    st.session_state["paciente_id_seleccionado"] = paciente_id

if st.session_state["mostrar_form_nuevo_paciente"]:
    with st.container(border=True, key="tarjeta_alta"):
        st.markdown("#### Nuevo paciente")
        nuevo_nombre = st.text_input("Nombre del nuevo paciente", key="nuevo_nombre_alta")
        nuevo_sexo = st.selectbox("Sexo del nuevo paciente", ["hombre", "mujer"], key="nuevo_sexo_alta")
        nueva_fecha_nacimiento = st.date_input(
            "Fecha de nacimiento",
            value=st.session_state.get("nueva_fecha_nacimiento_alta", date(1970, 1, 1)),
            min_value=date(1920, 1, 1),
            max_value=hoy_usuario(),
            format="DD/MM/YYYY",
            key="nueva_fecha_nacimiento_alta"
        )
        nueva_talla = st.number_input(
            "Talla (m)",
            min_value=0.50,
            max_value=2.50,
            step=0.01,
            format="%.2f",
            key="nueva_talla_alta"
        )

        col_guardar_paciente, col_cancelar_paciente = st.columns(2)

        with col_guardar_paciente:
            if st.button("Guardar paciente", key="btn_guardar_paciente", type="primary"):
                if puede_guardar("alta_paciente", validar_paciente(nuevo_nombre, nueva_fecha_nacimiento, nueva_talla, hoy_usuario()),
                                 (nuevo_nombre, nuevo_sexo, nueva_fecha_nacimiento, nueva_talla)):
                    try:
                        resp_nuevo_paciente = guardar_paciente(
                            nombre=nuevo_nombre,
                            sexo=nuevo_sexo,
                            fecha_nacimiento=nueva_fecha_nacimiento,
                            talla_m=nueva_talla
                        )

                        nuevo_paciente_id = None
                        if getattr(resp_nuevo_paciente, "data", None):
                            try:
                                nuevo_paciente_id = int(resp_nuevo_paciente.data[0]["id"])
                            except Exception:
                                nuevo_paciente_id = None

                        if nuevo_paciente_id is None:
                            paciente_recien_creado = obtener_paciente_por_nombre(nuevo_nombre)
                            if paciente_recien_creado is not None:
                                nuevo_paciente_id = paciente_recien_creado.get("id")

                        st.session_state["mostrar_form_nuevo_paciente"] = False
                        st.session_state["mostrar_form_editar_paciente"] = False
                        st.session_state["busqueda_paciente"] = ""
                        st.session_state["paciente_id_seleccionado"] = nuevo_paciente_id
                        st.session_state["paciente_nombre_pendiente"] = str(nuevo_nombre).strip().lower()
                        st.session_state["paciente_cargado_id"] = None

                        resetear_pruebas_funcionales()

                        st.success("Paciente agregado correctamente.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al guardar paciente: {e}")

        with col_cancelar_paciente:
            if st.button("Cancelar", key="btn_cancelar_nuevo_paciente"):
                st.session_state["mostrar_form_nuevo_paciente"] = False
                st.rerun()


if st.session_state.get("mostrar_form_editar_paciente", False):
    with st.container(border=True, key="tarjeta_editar"):
        st.markdown("#### Editar ficha del paciente")
        editar_nombre = st.text_input(
            "Nombre del paciente",
            value=str(paciente_actual.get("nombre", "")),
            key=f"editar_nombre_{paciente_id}"
        )
        sexo_actual = str(paciente_actual.get("sexo", "hombre")).strip().lower()
        indice_sexo = 1 if sexo_actual == "mujer" else 0
        editar_sexo = st.selectbox(
            "Sexo",
            ["hombre", "mujer"],
            index=indice_sexo,
            key=f"editar_sexo_{paciente_id}"
        )

        fecha_nac_actual = pd.to_datetime(
            paciente_actual.get("fecha_nacimiento"),
            errors="coerce"
        )
        if pd.isna(fecha_nac_actual):
            fecha_nac_default = date(1970, 1, 1)
        else:
            fecha_nac_default = fecha_nac_actual.date()

        editar_fecha_nacimiento = st.date_input(
            "Fecha de nacimiento",
            value=fecha_nac_default,
            min_value=date(1920, 1, 1),
            max_value=hoy_usuario(),
            format="DD/MM/YYYY",
            key=f"editar_fecha_nacimiento_{paciente_id}"
        )

        talla_actual = pd.to_numeric(paciente_actual.get("talla_m"), errors="coerce")
        if pd.isna(talla_actual) or float(talla_actual) <= 0:
            talla_actual = 1.60

        editar_talla = st.number_input(
            "Talla (m)",
            min_value=0.50,
            max_value=2.50,
            value=round(float(talla_actual), 2),
            step=0.01,
            format="%.2f",
            key=f"editar_talla_{paciente_id}"
        )

        col_ed1, col_ed2 = st.columns(2)

        with col_ed1:
            if st.button("Guardar cambios", key=f"btn_guardar_edicion_{paciente_id}", type="primary"):
                if puede_guardar(f"editar_paciente_{paciente_id}",
                                 validar_paciente(editar_nombre, editar_fecha_nacimiento, editar_talla, hoy_usuario()),
                                 (editar_nombre, editar_sexo, editar_fecha_nacimiento, editar_talla)):
                    try:
                        actualizar_paciente(
                            paciente_id=paciente_id,
                            nombre=editar_nombre,
                            sexo=editar_sexo,
                            fecha_nacimiento=editar_fecha_nacimiento,
                            talla_m=editar_talla
                        )
                        st.session_state["mostrar_form_editar_paciente"] = False
                        st.session_state["paciente_nombre_pendiente"] = str(editar_nombre).strip().lower()
                        st.session_state["paciente_id_seleccionado"] = paciente_id
                        st.session_state["paciente_cargado_id"] = None
                        st.success("Ficha del paciente actualizada correctamente.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al actualizar paciente: {e}")

        with col_ed2:
            if st.button("Cancelar edición", key=f"btn_cancelar_edicion_{paciente_id}"):
                st.session_state["mostrar_form_editar_paciente"] = False
                st.rerun()

# =========================================================
# FICHA + DATAFRAMES BASE
# =========================================================
df_peso_export = obtener_historial_peso(paciente_id) if paciente_id is not None else pd.DataFrame()
df_inbody_export = obtener_historial_inbody(paciente_id) if paciente_id is not None else pd.DataFrame()
df_eval_export = obtener_historial_paciente(paciente_id) if paciente_id is not None else pd.DataFrame()
df_medicacion_export = obtener_historial_medicacion(paciente_id) if paciente_id is not None else pd.DataFrame()

if st.session_state.get("paciente_cargado_id") != paciente_id:
    cargar_datos_paciente_en_widgets(paciente_actual, df_peso_export)
    registrar("Abrió la ficha", paciente_id)

ficha = construir_ficha_paciente(paciente_actual, df_eval_export)

ultimo_id_peso = obtener_ultimo_id_peso(df_peso_export)
ultimo_id_inbody = obtener_ultimo_id_inbody(df_inbody_export)

# =========================================================
# EXPORTACIONES ON DEMAND
# =========================================================
excel_state_key = "excel_general_bytes"
pdf_state_key = f"pdf_paciente_{paciente_id}"


# Encabezado del paciente: nombre, datos y acciones
edad_paciente = calcular_edad_desde_fecha(ficha["fecha_nacimiento"])
sexo_txt = str(ficha["sexo"]).capitalize() if ficha["sexo"] not in (None, "-") else "-"
chips = [f"{sexo_txt} · {edad_paciente} años" if edad_paciente else sexo_txt]
if ficha["talla_m"] is not None:
    chips.append(f"Talla {float(ficha['talla_m']):.2f} m".replace(".", ","))
fechas_seguimiento = pd.concat([
    pd.to_datetime(df.get("fecha"), errors="coerce")
    for df in (df_peso_export, df_inbody_export, df_eval_export) if df is not None and not df.empty and "fecha" in df
] or [pd.Series(dtype="datetime64[ns]")]).dropna()
if not fechas_seguimiento.empty:
    chips.append(f"En seguimiento desde {fechas_seguimiento.min().strftime('%m/%Y')}")
chips.append(f"{ficha['cantidad_evaluaciones']} evaluaciones funcionales")

cab_izq, cab_der = st.columns([3, 2.2], vertical_alignment="bottom")
with cab_izq:
    st.markdown(
        '<div class="ef-ruta">Pacientes › Ficha</div>'
        f'<div class="ef-paciente">{html.escape(str(ficha["nombre"]))}</div>'
        '<div class="ef-chips">' + "".join(f'<span class="ef-chip">{html.escape(c)}</span>' for c in chips) + '</div>',
        unsafe_allow_html=True
    )

with cab_der:
    acc_editar, acc_pdf, acc_mas = st.columns([1, 1.1, 0.9])

with acc_editar:
    if st.button("✏️ Editar ficha", key=f"btn_mostrar_editar_paciente_{paciente_id}", width="stretch"):
        st.session_state["mostrar_form_editar_paciente"] = True
        st.session_state["mostrar_form_nuevo_paciente"] = False
        st.rerun()

with acc_pdf:
    if pdf_state_key in st.session_state:
        st.download_button(
            label="⬇ Descargar PDF",
            data=st.session_state[pdf_state_key],
            file_name=f"{paciente_nombre.replace(' ', '_')}_reporte.pdf",
            mime="application/pdf",
            key=f"descargar_pdf_final_{paciente_id}",
            type="primary",
            width="stretch"
        )
    elif st.button("Informe PDF", key=f"btn_preparar_pdf_{paciente_id}", width="stretch"):
        registrar("Generó el informe PDF", paciente_id)
        with st.spinner("Generando PDF..."):
            st.session_state[pdf_state_key] = generar_pdf_paciente(
                ficha,
                df_peso_export,
                df_inbody_export,
                df_eval_export,
                df_medicacion_export
            ).getvalue()
        st.rerun()

with acc_mas:
    with st.popover("Más", width="stretch"):
        st.markdown("**Excel de todos los pacientes**")
        if st.button("Preparar Excel", key="btn_preparar_excel", width="stretch"):
            registrar("Generó el Excel de todos los pacientes")
            with st.spinner("Generando Excel..."):
                st.session_state[excel_state_key] = generar_excel_general(pacientes).getvalue()

        if excel_state_key in st.session_state:
            st.download_button(
                label="⬇ Descargar Excel",
                data=st.session_state[excel_state_key],
                file_name="reporte_pacientes.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="descargar_excel_final",
                width="stretch"
            )

        st.divider()
        st.markdown("**Eliminar este paciente**")

        confirmar_eliminar = st.checkbox(
            "Confirmar borrado",
            key=f"confirmar_borrado_{paciente_id}"
        )

        if st.button("Eliminar paciente", key=f"btn_eliminar_paciente_{paciente_id}"):

            if not confirmar_eliminar:
                st.warning("Marcá la confirmación antes de eliminar.")

            else:
                try:
                    eliminar_paciente(paciente_id)

                    st.session_state["paciente_id_seleccionado"] = None
                    st.session_state["paciente_nombre_pendiente"] = None
                    st.session_state["paciente_cargado_id"] = None
                    st.session_state["mostrar_form_nuevo_paciente"] = False
                    st.session_state["limpiar_busqueda_pendiente"] = True

                    st.success("Paciente eliminado correctamente.")
                    st.rerun()

                except Exception as e:
                    st.error(f"Error al eliminar paciente: {e}")

        st.divider()
        if INGRESO_USUARIOS and usuario_actual_id() and not es_modo_demo():
            _cambiar_contrasena()
        if usuario_actual_id():
            st.caption(f"Entraste como {(st.session_state.get('auth') or {}).get('email') or 'usuario'}")
        if st.button("Salir", key="btn_salir", width="stretch"):
            registrar("Salió")
            try:
                if INGRESO_USUARIOS and not es_modo_demo():
                    supabase.auth.sign_out({"scope": "local"})
            except Exception:
                pass
            st.session_state.clear()
            st.rerun()


kpis = []
if not df_peso_export.empty:
    df_peso_tmp = df_peso_export.copy()
    df_peso_tmp["fecha"] = pd.to_datetime(df_peso_tmp["fecha"], errors="coerce")
    df_peso_tmp = df_peso_tmp.dropna(subset=["fecha"]).sort_values("fecha", ascending=False)
    ultimo_peso = df_peso_tmp.iloc[0]
    primero_peso = df_peso_tmp.iloc[-1]
    detalle_peso, clase_peso = ultimo_peso["fecha"].strftime("%d/%m/%Y"), ""
    if len(df_peso_tmp) > 1 and pd.notna(primero_peso.get("peso_kg")):
        dif = float(ultimo_peso["peso_kg"]) - float(primero_peso["peso_kg"])
        detalle_peso = f"{'+' if dif > 0 else '−' if dif < 0 else ''}{_num(abs(dif))} kg desde {primero_peso['fecha'].strftime('%m/%Y')}"
    kpis.append(_kpi("Peso", f"{_num(ultimo_peso['peso_kg'])} kg", detalle_peso, clase_peso))
    if pd.notna(ultimo_peso.get("imc")):
        kpis.append(_kpi("IMC", _num(ultimo_peso["imc"], 2), clasificar_imc(float(ultimo_peso["imc"]))[0]))
    if pd.notna(ultimo_peso.get("icc")):
        kpis.append(_kpi("Índice cintura-cadera", _num(ultimo_peso["icc"], 2), clasificacion_icc(ficha["sexo"], ultimo_peso["icc"])))
    if pd.notna(ultimo_peso.get("ica")):
        kpis.append(_kpi("Índice cintura-talla", _num(ultimo_peso["ica"], 2), clasificacion_ica(ultimo_peso["ica"])))
else:
    kpis.append(_kpi("Peso", "—", "Sin registros"))

if not df_inbody_export.empty and ficha["talla_m"] is not None:
    df_corporal_tmp = enriquecer_historial_corporal(
        df_inbody_export,
        str(ficha["sexo"]).strip().lower(),
        ficha["talla_m"]
    )
    df_corporal_tmp["fecha"] = pd.to_datetime(df_corporal_tmp["fecha"], errors="coerce")
    df_corporal_tmp = df_corporal_tmp.dropna(subset=["fecha"]).sort_values("fecha", ascending=False)
    ultimo_corporal = df_corporal_tmp.iloc[0]
    kpis.append(_kpi(
        "Estado corporal",
        str(ultimo_corporal.get("diagnostico_corporal", "-")),
        f"Grasa {str(ultimo_corporal.get('clasif_grasa', '-')).lower()} · músculo {str(ultimo_corporal.get('clasif_musculo', '-')).lower()}",
        chico=True
    ))

if ficha["ultima_fecha"] != "-":
    kpis.append(_kpi(
        "Última evaluación funcional",
        str(ficha["ultima_prueba"]),
        f"{ficha['ultima_fecha'].replace('-', '/')} · {ficha['ultima_clasificacion']}",
        chico=True
    ))

st.markdown('<div class="ef-kpis">' + "".join(kpis) + "</div>", unsafe_allow_html=True)


# =========================================================
# INGRESO DE DATOS
# =========================================================
tab_resumen, tab_peso, tab_funcional, tab_corporal, tab_medicacion = st.tabs(
    ["Resumen", "Peso e IMC", "Pruebas funcionales", "Composición corporal", "Medicación"],
    key="seccion_paciente"
)

with tab_peso:

    # =========================================================
    # PESO E IMC
    # =========================================================

    col_peso_centro = st.container()

    with col_peso_centro:
        with st.container(border=True, key="tarjeta_5"):
            if ficha["talla_m"] is None or float(ficha["talla_m"]) <= 0:
                st.warning("Este paciente no tiene una talla válida cargada en la tabla pacientes.")
            else:
                peso_corrigiendo = registro_en_correccion("peso", paciente_id, "un registro de peso")
                cp1, cp2, cp3, cp4 = st.columns(4)

                with cp1:
                    st.session_state.setdefault(f"fecha_peso_{paciente_id}", hoy_usuario())
                    fecha_peso = st.date_input(
                        "Fecha de peso",
                        max_value=hoy_usuario(),
                        format="DD/MM/YYYY",
                        key=f"fecha_peso_{paciente_id}"
                    )

                with cp2:
                    peso_kg = st.number_input(
                        "Peso (kg)",
                        min_value=0.0,
                        max_value=300.0,
                        step=0.1,
                        format="%.1f",
                        key=f"peso_kg_{paciente_id}"
                    )

                with cp3:
                    cintura_cm = st.number_input(
                        "Cintura (cm)",
                        min_value=0.0,
                        max_value=300.0,
                        step=0.1,
                        format="%.1f",
                        key=f"cintura_cm_{paciente_id}"
                    )

                with cp4:
                    cadera_cm = st.number_input(
                        "Cadera (cm)",
                        min_value=0.0,
                        max_value=300.0,
                        step=0.1,
                        format="%.1f",
                        key=f"cadera_cm_{paciente_id}"
                    )

                imc_calculado = round(float(peso_kg) / (float(ficha["talla_m"]) ** 2), 2)
                clasificacion_imc, color_imc = clasificar_imc(imc_calculado)
                icc_calculado = calcular_icc(cintura_cm, cadera_cm)
                ica_calculado = calcular_ica(cintura_cm, ficha["talla_m"])

                st.markdown(datos_html([
                    ("IMC", _valor_txt(imc_calculado, 2), f"{color_imc} {clasificacion_imc}"),
                    ("Índice cintura-cadera", _valor_txt(icc_calculado, 2), clasificacion_icc(ficha["sexo"], icc_calculado)),
                    ("Índice cintura-talla", _valor_txt(ica_calculado, 2), clasificacion_ica(ica_calculado)),
                ]), unsafe_allow_html=True)

                guardar_peso_click = st.button("Guardar peso", key=f"btn_guardar_peso_{paciente_id}", type="primary")
                if guardar_peso_click:
                    control = validar_peso(fecha_peso, peso_kg, ficha["talla_m"], cintura_cm, cadera_cm,
                                           peso_anterior(df_peso_export, fecha_peso, peso_corrigiendo), hoy_usuario())
                    if puede_guardar("peso", control, (fecha_peso, peso_kg, cintura_cm, cadera_cm, peso_corrigiendo)):
                        try:
                            guardar_peso(
                                paciente_id=paciente_id,
                                fecha_medicion=fecha_peso,
                                peso_kg=peso_kg,
                                talla_m=ficha["talla_m"],
                                cintura_cm=cintura_cm,
                                cadera_cm=cadera_cm,
                                registro_id=peso_corrigiendo
                            )
                            terminar_correccion("peso")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error al guardar peso: {e}")


    st.markdown("#### Historial de peso / IMC")

    df_peso_hist = df_peso_export.copy()

    if not df_peso_hist.empty:
        df_peso_hist["fecha"] = pd.to_datetime(df_peso_hist["fecha"], errors="coerce")
        df_peso_hist = df_peso_hist.dropna(subset=["fecha"]).sort_values("fecha", ascending=False)

        with st.container(key="tabla_historial_peso"):
            h1, h2, h3, h4, h5, h6, h7, h8, h9 = st.columns([1.2, 0.9, 0.9, 0.9, 0.9, 0.8, 0.8, 0.45, 0.45])
            h1.markdown("**Fecha**")
            h2.markdown("**Peso**")
            h3.markdown("**IMC**")
            h4.markdown("**Cintura**")
            h5.markdown("**Cadera**")
            h6.markdown("**ICC**")
            h7.markdown("**ICA**")


            for _, row in df_peso_hist.iterrows():
                c1, c2, c3, c4, c5, c6, c7, c8, c9 = st.columns([1.2, 0.9, 0.9, 0.9, 0.9, 0.8, 0.8, 0.45, 0.45])

                fecha_txt = row["fecha"].strftime("%d/%m/%Y") if pd.notna(row.get("fecha")) else ""
                peso_txt = f"{float(row['peso_kg']):.1f}" if pd.notna(row.get("peso_kg")) else ""
                imc_txt = f"{float(row['imc']):.2f}" if pd.notna(row.get("imc")) else ""
                cintura_txt = f"{float(row['cintura_cm']):.1f}" if pd.notna(row.get("cintura_cm")) else ""
                cadera_txt = f"{float(row['cadera_cm']):.1f}" if pd.notna(row.get("cadera_cm")) else ""
                icc_txt = f"{float(row['icc']):.2f}" if pd.notna(row.get("icc")) else ""
                ica_txt = f"{float(row['ica']):.2f}" if pd.notna(row.get("ica")) else ""

                c1.write(fecha_txt)
                c2.write(peso_txt)
                c3.write(imc_txt)
                c4.write(cintura_txt)
                c5.write(cadera_txt)
                c6.write(icc_txt)
                c7.write(ica_txt)

                if c8.button("✏️", key=f"corregir_peso_{row['id']}", help="Corregir"):
                    cargar_para_corregir("peso", paciente_id, row["id"], {
                        f"fecha_peso_{paciente_id}": row["fecha"].date(),
                        f"peso_kg_{paciente_id}": _float0(row.get("peso_kg")),
                        f"cintura_cm_{paciente_id}": _float0(row.get("cintura_cm")),
                        f"cadera_cm_{paciente_id}": _float0(row.get("cadera_cm")),
                    })
                boton_borrar(c9, f"peso_{row['id']}", f"el peso del {fecha_txt}", eliminar_registro_peso, row["id"])
    else:
        st.info("Sin historial de peso / IMC.")

    st.markdown("#### Evolución de peso e IMC")

    df_peso = df_peso_export.copy()

    if not df_peso.empty:
        df_peso["fecha"] = pd.to_datetime(df_peso["fecha"], errors="coerce")
        df_peso["peso_kg"] = pd.to_numeric(df_peso["peso_kg"], errors="coerce")
        df_peso["imc"] = pd.to_numeric(df_peso["imc"], errors="coerce")
        df_peso = df_peso.dropna(subset=["fecha", "peso_kg", "imc"]).sort_values("fecha", ascending=True)

        if not df_peso.empty:
            df_peso["fecha_str"] = df_peso["fecha"].dt.strftime("%Y-%m-%d")

            valor_max = max(df_peso["peso_kg"].max(), df_peso["imc"].max())
            valor_max = max(10, round(valor_max * 1.10, 1))

            df_peso_long = df_peso.melt(
                id_vars=["fecha_str"],
                value_vars=["peso_kg", "imc"],
                var_name="variable",
                value_name="valor"
            )

            grafico_doble = (
                alt.Chart(df_peso_long)
                .mark_line(point=True)
                .encode(
                    x=alt.X("fecha_str:O", title="Fecha", axis=alt.Axis(labelFontSize=12, titleFontSize=14)),
                    y=alt.Y(
                        "valor:Q",
                        title="Valor",
                        scale=alt.Scale(domain=[0, valor_max], nice=False, zero=True),
                        axis=alt.Axis(labelFontSize=12, titleFontSize=14)
                    ),
                    color=alt.Color("variable:N", title="Serie", scale=alt.Scale(range=["#0f7c7e", "#8db52a"])),
                    tooltip=[
                        alt.Tooltip("fecha_str:O", title="Fecha"),
                        alt.Tooltip("variable:N", title="Serie"),
                        alt.Tooltip("valor:Q", title="Valor", format=".2f")
                    ]
                )
                .properties(height=350)
            )

            col_g1, col_g2, col_g3 = st.columns([1,6,1])
            with col_g2:
                st.altair_chart(grafico_doble.properties(background="#ffffff"), width="stretch")
        else:
            st.info("Sin datos válidos de peso / IMC.")
    else:
        st.info("Sin datos de peso / IMC.")

with tab_funcional:

    with st.container(border=True, key="tarjeta_6"):
        sexo_paciente = str(paciente_actual.get("sexo", "")).strip().lower() if paciente_actual else ""
        sexo = "Mujer" if sexo_paciente == "mujer" else "Hombre"
        edad_real = calcular_edad_desde_fecha(paciente_actual.get("fecha_nacimiento")) if paciente_actual else 0
        talla_m_paciente = paciente_actual.get("talla_m") if paciente_actual else None
        altura_ref_caminata = obtener_altura_referencia_caminata(talla_m_paciente)
        eval_corrigiendo = registro_en_correccion("evaluacion", paciente_id, "una evaluación funcional")

        ce1, ce2 = st.columns([2, 1])
        with ce1:
            prueba = st.selectbox(
                "Seleccionar prueba",
                ["Caminata 6 minutos", "Prensión manual", "Levantarse de la silla"],
                key="selector_prueba"
            )
        with ce2:
            st.session_state.setdefault(f"eval_fecha_{paciente_id}", hoy_usuario())
            fecha_eval = st.date_input("Fecha de la evaluación", max_value=hoy_usuario(), format="DD/MM/YYYY",
                                       key=f"eval_fecha_{paciente_id}")
        # Edad a la fecha de la evaluación (una evaluación vieja se compara con la tabla de la edad que tenía)
        if paciente_actual:
            edad_real = calcular_edad_desde_fecha(paciente_actual.get("fecha_nacimiento"), al=fecha_eval)

        st.write(f"**Sexo del paciente:** {sexo}")
        st.write(f"**Edad del paciente:** {edad_real} años")
        if talla_m_paciente is not None:
            st.write(f"**Talla del paciente:** {float(talla_m_paciente):.2f} m")
        else:
            st.write("**Talla del paciente:** -")

        valor_medido = 0.0
        altura = None

        if prueba == "Caminata 6 minutos":
            altura = altura_ref_caminata
            st.write(f"**Altura de referencia aplicada:** {altura_ref_caminata if altura_ref_caminata is not None else '-'} cm")
            if 40 <= edad_real <= 80:
                edad_ref_preview = min([40, 50, 60, 70, 80], key=lambda x: abs(x - edad_real))
                st.write(f"**Edad de referencia aplicada:** {edad_ref_preview} años")
            else:
                st.write("**Edad de referencia aplicada:** fuera del rango validado")

            valor_medido = st.number_input(
                "Distancia caminada (metros)",
                min_value=0.0,
                max_value=2000.0,
                step=1.0,
                format="%.2f",
                key="valor_caminata"
            )

        elif prueba == "Prensión manual":
            if 20 <= edad_real <= 100:
                st.write(f"**Grupo etario aplicado:** {grupo_edad_prension(edad_real)}")
            else:
                st.write("**Grupo etario aplicado:** fuera del rango validado")

            valor_medido = st.number_input(
                "Fuerza de prensión (kg)",
                min_value=0.0,
                max_value=100.0,
                step=0.1,
                format="%.1f",
                key="valor_prension"
            )

        elif prueba == "Levantarse de la silla":
            grupo_preview = grupo_edad_silla(edad_real)
            st.write(f"**Grupo etario aplicado:** {grupo_preview if grupo_preview is not None else 'No validado (< 65 años)'}")

            valor_medido = st.number_input(
                "Cantidad de repeticiones",
                min_value=0.0,
                max_value=60.0,
                step=1.0,
                format="%.0f",
                key="valor_silla"
            )

        percentil, clasificacion, referencia_p50, referencia_altura, referencia_edad = calcular_resultado(
            prueba=prueba,
            sexo=sexo,
            edad=edad_real,
            altura=altura,
            valor_medido=valor_medido
        )

        if valor_medido > 0:
            color = color_clasificacion(clasificacion)

            st.markdown(
                f"""
                <div style="
                    background-color:{color};
                    color:white;
                    padding:10px 12px;
                    border-radius:8px;
                    text-align:center;
                    font-size:18px;
                    font-weight:600;
                    margin-top:18px;
                    margin-bottom:10px;
                ">
                    {clasificacion}
                </div>
                """,
                unsafe_allow_html=True
            )

            st.markdown(
                f"""
                <div style="
                    background-color:#dff0e6;
                    color:#1b5e20;
                    padding:8px 12px;
                    border-radius:8px;
                    font-size:15px;
                    margin-bottom:14px;
                ">
                    Percentil estimado: <b>{f'P{percentil}' if percentil is not None else '-'}</b>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.write(f"**Rango percentilar:** {rango_percentilar(percentil)}")
            st.write(f"**Referencia P50:** {referencia_p50}")

            if referencia_altura != "-":
                st.write(f"**Referencia de altura:** {referencia_altura}")

            if referencia_edad != "-":
                st.write(f"**Referencia etaria:** {referencia_edad}")

            st.write(f"**Interpretación clínica:** {interpretacion_clinica(clasificacion)}")
        else:
            st.info("Ingresá el valor logrado para calcular el percentil y la clasificación.")

        if st.button("Guardar evaluación", key="btn_guardar_evaluacion", type="primary"):
            control = validar_prueba(prueba, valor_medido, fecha_eval, hoy_usuario())
            if not paciente_nombre:
                st.warning("Seleccioná un paciente antes de guardar.")
            elif not control[0] and percentil is None:
                st.warning(referencia_edad if referencia_edad not in ["-", None, ""] else "No se pudo calcular el percentil con las tablas validadas.")
            elif puede_guardar("evaluacion", control, (prueba, valor_medido, fecha_eval, eval_corrigiendo)):
                try:
                    guardar_evaluacion(
                        paciente_id=paciente_id,
                        paciente_nombre=paciente_nombre,
                        sexo=sexo,
                        edad=edad_real,
                        prueba=prueba,
                        valor_medido=valor_medido,
                        percentil=percentil,
                        clasificacion=clasificacion,
                        fecha=fecha_eval,
                        registro_id=eval_corrigiendo
                    )
                    terminar_correccion("evaluacion")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error al guardar: {e}")


    st.markdown("#### Historial funcional")

    df_historial = df_eval_export.copy()

    if not df_historial.empty:
        filtro_historial_global = st.selectbox(
            "Filtrar historial por prueba",
            options=["Todas", "Caminata 6 minutos", "Prensión manual", "Levantarse de la silla"],
            index=0,
            key="filtro_historial_prueba"
        )

        prueba_filtro = filtro_historial_global

        if prueba_filtro == "Todas":
            df_historial_filtrado = df_historial.copy()
        else:
            df_historial_filtrado = df_historial[
                df_historial["prueba"].astype(str).str.strip() == prueba_filtro
            ].copy()

        columnas_mostrar = ["id", "fecha", "prueba", "valor_medido", "percentil", "clasificacion"]
        columnas_existentes = [c for c in columnas_mostrar if c in df_historial_filtrado.columns]

        df_historial_mostrar = df_historial_filtrado[columnas_existentes].copy()

        if "fecha" in df_historial_mostrar.columns:
            df_historial_mostrar["fecha"] = pd.to_datetime(
                df_historial_mostrar["fecha"],
                errors="coerce"
            ).dt.strftime("%Y-%m-%d")

        df_historial_mostrar = df_historial_mostrar.sort_values(by="fecha", ascending=False)

        with st.container(key="tabla_historial_funcional"):
            h1, h2, h3, h4, h5, h6, h7 = st.columns([1, 2, 1, 1, 1, 0.45, 0.45])
            h1.markdown("**Fecha**")
            h2.markdown("**Prueba**")
            h3.markdown("**Valor**")
            h4.markdown("**Percentil**")
            h5.markdown("**Clasificación**")


            for _, row in df_historial_mostrar.iterrows():
                c1, c2, c3, c4, c5, c6, c7 = st.columns([1, 2, 1, 1, 1, 0.45, 0.45])

                c1.write(_fecha_ar(row.get("fecha", "")))
                c2.write(row.get("prueba", ""))
                c3.write(_valor_txt(row.get("valor_medido", "")))
                c4.write(_valor_txt(row.get("percentil", "")))
                c5.write(row.get("clasificacion", ""))

                prueba_fila = str(row.get("prueba", "")).strip()
                if c6.button("✏️", key=f"corregir_eval_{row['id']}", help="Corregir"):
                    clave_valor = {"Caminata 6 minutos": "valor_caminata", "Prensión manual": "valor_prension",
                                   "Levantarse de la silla": "valor_silla"}.get(prueba_fila)
                    valores = {f"eval_fecha_{paciente_id}": pd.to_datetime(row.get("fecha")).date()}
                    if clave_valor:
                        valores.update({"selector_prueba": prueba_fila, clave_valor: _float0(row.get("valor_medido"))})
                    cargar_para_corregir("evaluacion", paciente_id, row["id"], valores)
                boton_borrar(c7, f"eval_{row['id']}", f"la evaluación de {prueba_fila} del {_fecha_ar(row.get('fecha', ''))}",
                             eliminar_evaluacion, row["id"])

        st.markdown("#### Evolución del percentil funcional")

        df_graf_base = df_eval_export.copy()

        if not df_graf_base.empty and {"fecha", "percentil", "prueba", "clasificacion"}.issubset(df_graf_base.columns):
            df_graf_base["fecha"] = pd.to_datetime(df_graf_base["fecha"], errors="coerce")
            df_graf_base["percentil"] = pd.to_numeric(df_graf_base["percentil"], errors="coerce")
            df_graf_base["prueba"] = df_graf_base["prueba"].astype(str).str.strip()
            df_graf_base["clasificacion"] = df_graf_base["clasificacion"].astype(str).str.strip()
            df_graf_base = df_graf_base.dropna(subset=["fecha", "percentil", "prueba"])

            filtro_historial = st.session_state.get("filtro_historial_prueba", "Todas")
            opciones_prueba = ["Caminata 6 minutos", "Prensión manual", "Levantarse de la silla"]

            if filtro_historial != "Todas":
                prueba_grafico = filtro_historial
                st.markdown(f"**Prueba para gráfico:** {prueba_grafico}")
            else:
                prueba_grafico = st.selectbox(
                    "Prueba para gráfico",
                    options=opciones_prueba,
                    key="selector_grafico_prueba"
                )

            df_prueba = df_graf_base[df_graf_base["prueba"] == prueba_grafico].copy()

            if not df_prueba.empty:
                df_prueba = (
                    df_prueba.sort_values("fecha")
                    .groupby("fecha", as_index=False)
                    .agg({
                        "percentil": "mean",
                        "clasificacion": "last"
                    })
                )

                df_prueba["fecha_str"] = df_prueba["fecha"].dt.strftime("%Y-%m-%d")
                df_prueba["Etiqueta"] = df_prueba["percentil"].apply(lambda x: f"P{round(x, 1)}")

                dominio_x = df_prueba["fecha_str"].tolist()

                linea_p50_df = pd.DataFrame({
                    "fecha_str": dominio_x,
                    "p50": [50] * len(dominio_x)
                })

                linea_p50 = alt.Chart(linea_p50_df).mark_line(strokeDash=[6, 4]).encode(
                    x=alt.X("fecha_str:O", title="Fecha", sort=dominio_x),
                    y=alt.Y(
                        "p50:Q",
                        title="Percentil",
                        scale=alt.Scale(domain=[0, 100], nice=False, zero=True)
                    ),
                    tooltip=[alt.Tooltip("p50:Q", title="Referencia", format=".0f")]
                )

                linea = alt.Chart(df_prueba).mark_line().encode(
                    x=alt.X("fecha_str:O", title="Fecha", sort=dominio_x),
                    y=alt.Y(
                        "percentil:Q",
                        title="Percentil",
                        scale=alt.Scale(domain=[0, 100], nice=False, zero=True)
                    ),
                    tooltip=[
                        alt.Tooltip("fecha_str:O", title="Fecha"),
                        alt.Tooltip("percentil:Q", title="Percentil", format=".1f"),
                        alt.Tooltip("clasificacion:N", title="Clasificación")
                    ]
                )

                puntos = alt.Chart(df_prueba).mark_circle(size=110).encode(
                    x=alt.X("fecha_str:O", sort=dominio_x),
                    y=alt.Y(
                        "percentil:Q",
                        scale=alt.Scale(domain=[0, 100], nice=False, zero=True)
                    ),
                    color=alt.Color(
                        "clasificacion:N",
                        title="Clasificación",
                        scale=alt.Scale(
                            domain=["Muy bajo", "Bajo", "Ligeramente bajo", "Normal", "Bueno", "Muy bueno"],
                            range=["#d32f2f", "#f57c00", "#fbc02d", "#388e3c", "#1976d2", "#00796b"]
                        )
                    ),
                    tooltip=[
                        alt.Tooltip("fecha_str:O", title="Fecha"),
                        alt.Tooltip("percentil:Q", title="Percentil", format=".1f"),
                        alt.Tooltip("clasificacion:N", title="Clasificación")
                    ]
                )

                etiquetas = alt.Chart(df_prueba).mark_text(
                    dy=-12,
                    fontSize=12
                ).encode(
                    x=alt.X("fecha_str:O", sort=dominio_x),
                    y=alt.Y(
                        "percentil:Q",
                        scale=alt.Scale(domain=[0, 100], nice=False, zero=True)
                    ),
                    text="Etiqueta:N"
                )

                grafico = (linea_p50 + linea + puntos + etiquetas).properties(height=280)
                st.altair_chart(grafico.properties(background="#ffffff"), width="stretch")
            else:
                st.info("Sin datos funcionales para esa prueba.")
        else:
            st.info("Sin historial funcional para graficar.")
    else:
        st.info("Sin historial funcional.")

with tab_corporal:

    with st.container(border=True, key="tarjeta_7"):
        if ficha["talla_m"] is None or float(ficha["talla_m"]) <= 0:
            st.warning("Para cargar composición corporal primero hay que tener una talla válida en el paciente.")
        else:
            sexo_corporal = str(ficha["sexo"]).strip().lower()
            inbody_corrigiendo = registro_en_correccion("inbody", paciente_id, "un estudio de composición corporal")

            cc1, cc2, cc3, cc4 = st.columns(4)
            with cc1:
                st.session_state.setdefault(f"inbody_fecha_{paciente_id}", hoy_usuario())
                fecha_inbody = st.date_input("Fecha estudio", max_value=hoy_usuario(), format="DD/MM/YYYY", key=f"inbody_fecha_{paciente_id}")
            with cc2:
                peso_inbody = st.number_input("Peso (kg)", min_value=0.0, max_value=300.0, step=0.1, key=f"inbody_peso_{paciente_id}")
            with cc3:
                grasa_pct = st.number_input("% grasa corporal", min_value=0.0, max_value=80.0, step=0.1, key=f"inbody_grasa_{paciente_id}")
            with cc4:
                masa_muscular = st.number_input("Masa muscular (kg)", min_value=0.0, max_value=100.0, step=0.1, key=f"inbody_musculo_{paciente_id}")

            cc5, cc6, cc7, cc8 = st.columns(4)
            with cc5:
                agua_pct = st.number_input("% agua corporal", min_value=0.0, max_value=100.0, step=0.1, key=f"inbody_agua_{paciente_id}")
            with cc6:
                grasa_visceral = st.number_input("Grasa visceral", min_value=0.0, max_value=30.0, step=0.1, key=f"inbody_visceral_{paciente_id}")
            with cc7:
                metabolismo = st.number_input("Metabolismo basal", min_value=0.0, max_value=4000.0, step=10.0, key=f"inbody_metabolismo_{paciente_id}")
            with cc8:
                imc_inbody_calc = round(float(peso_inbody) / (float(ficha["talla_m"]) ** 2), 2) if peso_inbody and ficha["talla_m"] else 0.0
                st.markdown(datos_html([("IMC calculado", _valor_txt(imc_inbody_calc, 2), "")]), unsafe_allow_html=True)

            observaciones_inbody = st.text_area("Observaciones", key=f"inbody_obs_{paciente_id}", height=80)

            resultado_corporal = evaluar_perfil_morfofuncional(
                sexo=sexo_corporal,
                peso_kg=peso_inbody,
                talla_m=ficha["talla_m"],
                grasa_pct=grasa_pct,
                masa_muscular_kg=masa_muscular,
                agua_pct=agua_pct,
                grasa_visceral=grasa_visceral
            )

            bg_estado, fg_estado = color_estado_corporal(resultado_corporal["estado"])

            st.markdown(
                f"""
                <div class="result-card" style="background-color:{bg_estado}; color:{fg_estado};">
                    Diagnóstico corporal: {resultado_corporal["estado"]}
                </div>
                """,
                unsafe_allow_html=True
            )

            st.markdown(datos_html([
                ("IMC", _valor_txt(resultado_corporal["imc"], 2), resultado_corporal["clasif_imc"]),
                ("% grasa", _valor_txt(grasa_pct), resultado_corporal["clasif_grasa"]),
                ("% agua corporal", _valor_txt(agua_pct), resultado_corporal["clasif_agua"]),
                ("Grasa visceral", _valor_txt(grasa_visceral), resultado_corporal["clasif_visceral"]),
                ("Músculo relativo", f"{_valor_txt(resultado_corporal['musculo_rel_pct'])} %", resultado_corporal["clasif_musculo"]),
                ("Metabolismo basal", _valor_txt(metabolismo, 0), f"Referencia: {sexo_corporal.capitalize() if sexo_corporal else '-'}"),
            ]), unsafe_allow_html=True)

            motivos_texto = resultado_corporal["motivos"] if resultado_corporal["motivos"] else ["Sin hallazgos relevantes"]
            motivos_html = "".join([f"<li>{m}</li>" for m in motivos_texto])

            st.markdown(
                f"""
                <div class="motivo-box">
                    <b>Motivos:</b>
                    <ul style="margin-top:8px; margin-bottom:0;">
                        {motivos_html}
                    </ul>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.markdown(
                f"""
                <div class="reco-box">
                    <b>Sugerencia:</b><br>
                    {resultado_corporal["recomendacion"]}
                </div>
                """,
                unsafe_allow_html=True
            )

            if st.button("Guardar composición corporal", key=f"guardar_inbody_{paciente_id}", type="primary"):
                control = validar_inbody(fecha_inbody, peso_inbody, grasa_pct, masa_muscular, agua_pct, grasa_visceral, metabolismo,
                                         hoy_usuario())
                valores = (fecha_inbody, peso_inbody, grasa_pct, masa_muscular, agua_pct, grasa_visceral, metabolismo,
                           observaciones_inbody, inbody_corrigiendo)
                if puede_guardar("inbody", control, valores):
                    try:
                        guardar_inbody(
                            paciente_id=paciente_id,
                            fecha_estudio=fecha_inbody,
                            peso_kg=peso_inbody,
                            talla_m=ficha["talla_m"],
                            grasa_corporal_pct=grasa_pct,
                            masa_muscular_kg=masa_muscular,
                            agua_corporal_pct=agua_pct,
                            grasa_visceral=grasa_visceral,
                            metabolismo_basal=metabolismo,
                            observaciones=observaciones_inbody,
                            registro_id=inbody_corrigiendo
                        )
                        terminar_correccion("inbody")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al guardar composición corporal: {e}")

    # =========================================================
    # MEDICACIÓN
    # =========================================================


    st.markdown("#### Historial corporal")

    df_inbody = df_inbody_export.copy()
    if not df_inbody.empty:
        df_inbody = enriquecer_historial_corporal(
            df_inbody,
            str(ficha["sexo"]).strip().lower(),
            ficha["talla_m"]
        )
        df_inbody["fecha"] = pd.to_datetime(df_inbody["fecha"], errors="coerce")
        df_inbody = df_inbody.dropna(subset=["fecha"]).sort_values("fecha", ascending=False)

        with st.container(key="tabla_historial_corporal"):
            h1, h2, h3, h4, h5, h6, h7, h8 = st.columns([1.2, 1, 0.8, 1, 1, 1.8, 0.45, 0.45])
            h1.markdown("**Fecha**")
            h2.markdown("**Peso**")
            h3.markdown("**IMC**")
            h4.markdown("**% Grasa**")
            h5.markdown("**Músculo**")
            h6.markdown("**Diagnóstico**")


            for _, row in df_inbody.iterrows():
                c1, c2, c3, c4, c5, c6, c7, c8 = st.columns([1.2, 1, 0.8, 1, 1, 1.8, 0.45, 0.45])

                fecha_txt = row["fecha"].strftime("%d/%m/%Y") if pd.notna(row.get("fecha")) else ""
                peso_txt = f"{float(row['peso_kg']):.1f}" if pd.notna(row.get("peso_kg")) else ""
                imc_txt = f"{float(row['imc']):.2f}" if pd.notna(row.get("imc")) else ""
                grasa_txt = f"{float(row['grasa_corporal_pct']):.1f}" if pd.notna(row.get("grasa_corporal_pct")) else ""
                musculo_txt = f"{float(row['masa_muscular_kg']):.1f}" if pd.notna(row.get("masa_muscular_kg")) else ""
                diagnostico_txt = str(row.get("diagnostico_corporal", ""))

                c1.write(fecha_txt)
                c2.write(peso_txt)
                c3.write(imc_txt)
                c4.write(grasa_txt)
                c5.write(musculo_txt)
                c6.write(diagnostico_txt)

                if c7.button("✏️", key=f"corregir_inbody_{row['id']}", help="Corregir"):
                    obs = row.get("observaciones")
                    cargar_para_corregir("inbody", paciente_id, row["id"], {
                        f"inbody_fecha_{paciente_id}": row["fecha"].date(),
                        f"inbody_peso_{paciente_id}": _float0(row.get("peso_kg")),
                        f"inbody_grasa_{paciente_id}": _float0(row.get("grasa_corporal_pct")),
                        f"inbody_musculo_{paciente_id}": _float0(row.get("masa_muscular_kg")),
                        f"inbody_agua_{paciente_id}": _float0(row.get("agua_corporal_pct")),
                        f"inbody_visceral_{paciente_id}": _float0(row.get("grasa_visceral")),
                        f"inbody_metabolismo_{paciente_id}": _float0(row.get("metabolismo_basal")),
                        f"inbody_obs_{paciente_id}": "" if obs is None or pd.isna(obs) else str(obs),
                    })
                boton_borrar(c8, f"inbody_{row['id']}", f"el estudio del {fecha_txt}", eliminar_registro_corporal, row["id"])
    else:
        st.info("Sin historial corporal.")

with tab_medicacion:

    with st.container(border=True, key="tarjeta_8"):
        med_corrigiendo = registro_en_correccion("medicacion", paciente_id, "un registro de medicación")
        cm1, cm2, cm3 = st.columns(3)
        with cm1:
            st.session_state.setdefault(f"med_fecha_{paciente_id}", hoy_usuario())
            fecha_cambio = st.date_input("Fecha de cambio", format="DD/MM/YYYY", key=f"med_fecha_{paciente_id}")
        with cm2:
            droga = st.text_input("Droga", key=f"med_droga_{paciente_id}")
        with cm3:
            estado_medicacion = st.selectbox("Estado", ESTADOS_MEDICACION, key=f"med_estado_{paciente_id}")

        cm4, cm5, cm6, cm7 = st.columns(4)
        with cm4:
            dosis = st.number_input("Dosis", min_value=0.0, max_value=99999.0, step=0.1, format="%.2f", key=f"med_dosis_{paciente_id}")
        with cm5:
            unidad = st.text_input("Unidad", placeholder="mg / mcg / ml / comprimidos", key=f"med_unidad_{paciente_id}")
        with cm6:
            frecuencia = st.text_input("Frecuencia", placeholder="Cada 24 h / Cada 12 h", key=f"med_frecuencia_{paciente_id}")
        with cm7:
            via_administracion = st.selectbox(
                "Vía de administración",
                VIAS_MEDICACION,
                key=f"med_via_{paciente_id}"
            )

        observaciones_medicacion = st.text_area(
            "Observaciones",
            key=f"med_obs_{paciente_id}",
            height=80
        )

        if st.button("Guardar medicación", key=f"btn_guardar_medicacion_{paciente_id}", type="primary") and puede_guardar(
                "medicacion", validar_medicacion(fecha_cambio, droga, dosis, unidad, hoy_usuario()),
                (fecha_cambio, droga, dosis, unidad, frecuencia, via_administracion, estado_medicacion,
                 observaciones_medicacion, med_corrigiendo)):
            try:
                guardar_medicacion(
                    paciente_id=paciente_id,
                    fecha_cambio=fecha_cambio,
                    droga=droga,
                    dosis=dosis,
                    unidad=unidad,
                    frecuencia=frecuencia,
                    via_administracion=via_administracion,
                    estado=estado_medicacion,
                    observaciones=observaciones_medicacion,
                    registro_id=med_corrigiendo
                )
                terminar_correccion("medicacion")
                st.rerun()
            except Exception as e:
                st.error(f"Error al guardar medicación: {e}")

        st.markdown("#### Historial de medicación")

        df_medicacion = df_medicacion_export.copy()

        if not df_medicacion.empty:
            if "fecha_cambio" in df_medicacion.columns:
                df_medicacion["fecha_cambio"] = pd.to_datetime(df_medicacion["fecha_cambio"], errors="coerce")
                df_medicacion = df_medicacion.sort_values("fecha_cambio", ascending=False)
                df_medicacion["fecha_cambio"] = df_medicacion["fecha_cambio"].dt.strftime("%d/%m/%Y")

            columnas_medicacion = [
                "fecha_cambio",
                "droga",
                "dosis",
                "unidad",
                "frecuencia",
                "via_administracion",
                "estado",
                "observaciones"
            ]
            columnas_medicacion = [c for c in columnas_medicacion if c in df_medicacion.columns]

            st.dataframe(
                df_medicacion[columnas_medicacion],
                width="stretch",
                hide_index=True,
                height=220,
                column_config={
                    "fecha_cambio": "Fecha",
                    "droga": "Droga",
                    "dosis": st.column_config.NumberColumn("Dosis", format="%.2f"),
                    "unidad": "Unidad",
                    "frecuencia": "Frecuencia",
                    "via_administracion": "Vía",
                    "estado": "Estado",
                    "observaciones": st.column_config.TextColumn("Observaciones", width="large"),
                }
            )
            if "id" in df_medicacion_export.columns:
                selector_medicacion_corregir(df_medicacion_export, paciente_id)
        else:
            st.info("Sin historial de medicación.")

filtro_historial_global = "Todas"

with tab_resumen:
    # =========================================================
    # INFORME INTEGRADO
    # =========================================================
    informe_integrado = generar_informe_integrado_paciente(
        ficha=ficha,
        df_peso=df_peso_export,
        df_inbody=df_inbody_export,
        df_eval=df_eval_export,
        df_medicacion=df_medicacion_export
    )


    bg_estado_global, fg_estado_global = color_estado_global_informe(informe_integrado["estado_global"])

    st.markdown(
        f"""
        <div class="result-card" style="background-color:{bg_estado_global}; color:{fg_estado_global};">
            Estado global: {informe_integrado["estado_global"]}
        </div>
        """,
        unsafe_allow_html=True
    )

    ii1, ii2, ii3 = st.columns(3)

    with ii1:
        with st.container(border=True, key="tarjeta_9"):
            st.markdown("#### Funcional")
            percentiles_funcionales = informe_integrado.get("percentiles_funcionales", {})

            p_caminata = percentiles_funcionales.get("Caminata 6 minutos")
            p_prension = percentiles_funcionales.get("Prensión manual")
            p_silla = percentiles_funcionales.get("Levantarse de la silla")

            st.write(f"**Caminata 6 min:** {f'P{p_caminata}' if p_caminata is not None else '-'}")
            st.write(f"**Prensión manual:** {f'P{p_prension}' if p_prension is not None else '-'}")
            st.write(f"**Levantarse silla:** {f'P{p_silla}' if p_silla is not None else '-'}")

    with ii2:
        with st.container(border=True, key="tarjeta_10"):
            st.markdown("#### Corporal")
            st.write(f"**Estado corporal:** {informe_integrado['estado_corporal']}")
            st.write(f"**Paciente:** {ficha['nombre']}")
            st.write(f"**Sexo / talla:** {str(ficha['sexo']).capitalize() if ficha['sexo'] else '-'} / {ficha['talla_m'] if ficha['talla_m'] is not None else '-'}")

    with ii3:
        with st.container(border=True, key="tarjeta_11"):
            st.markdown("#### Conclusión")
            st.write(f"**Estado integrado:** {informe_integrado['estado_global']}")
            st.write(f"**Última prueba:** {ficha['ultima_prueba']}")
            st.write(f"**Última clasificación:** {ficha['ultima_clasificacion']}")

    df_tabla_resumen = informe_integrado["tabla_resumen"]

    if df_tabla_resumen is not None and not df_tabla_resumen.empty:
        st.markdown("### Resumen unificado de percentiles y clasificaciones")
        st.dataframe(
            df_tabla_resumen,
            width="stretch",
            hide_index=True
        )

    st.markdown(
        f"""
        <div class="motivo-box">
            <b>Comentario clínico unificado:</b><br><br>
            {informe_integrado["comentario_unificado"]}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class="reco-box">
            <b>Recomendación unificada:</b><br>
            {informe_integrado["recomendacion_final"]}
        </div>
        """,
        unsafe_allow_html=True
    )
