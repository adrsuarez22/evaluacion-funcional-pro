"""Prueba de la carga de datos en la pantalla, con Supabase simulado: controles (frena lo imposible, pide confirmar lo
raro), corregir un registro con ✏️, borrar con confirmación y la fecha de las evaluaciones.

Corre: python pruebas/prueba_carga.py  (con streamlit y supabase instalados). Termina con «OK: N controles».
"""
import os
import pathlib
import sys
from datetime import date

os.environ.update(SUPABASE_URL="https://ejemplo.supabase.co", SUPABASE_KEY="clave-publica", INGRESO_USUARIOS="1",
                  APP_PASSWORD="no-se-usa", DEMO_PASSWORD="demo123", CODIGO_CELULAR="0")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from supabase_simulado import DB, ESTADO  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = pathlib.Path(__file__).resolve().parent.parent / "app.py"
CONTROLES = 0


def control(ok, que):
    global CONTROLES
    CONTROLES += 1
    if not ok:
        raise AssertionError(que)


def textos(at):
    return {"error": [e.value for e in at.error], "warning": [w.value for w in at.warning], "info": [i.value for i in at.info]}


def acciones():
    return [f["accion"] for t, f in ESTADO["insertados"] if t == "registro_accesos"]


at = AppTest.from_file(str(APP), default_timeout=120).run()
ti = {t.label: t for t in at.text_input}
ti["Correo"].input("profesional@ejemplo.com"); ti["Contraseña"].input("clave-buena")
[b for b in at.button if b.label == "Ingresar"][0].click(); at.run()
control(not at.exception, f"entra sin errores: {at.exception}")

# --- Peso: 250 kg pide confirmar; el segundo Guardar lo guarda ---
at.number_input(key="peso_kg_1").set_value(250.0); at.button(key="btn_guardar_peso_1").click(); at.run()
control(any("Peso 250,0 kg" in w for w in textos(at)["warning"]), f"aviso de peso raro: {textos(at)}")
control(not DB.get("seguimiento_peso"), "con aviso no guarda a la primera")
at.button(key="btn_guardar_peso_1").click(); at.run()
control(len(DB.get("seguimiento_peso", [])) == 1 and DB["seguimiento_peso"][0]["peso_kg"] == 250.0, "segundo Guardar guarda")
control(not at.exception, f"sin excepciones: {at.exception}")

# --- Peso 0: no guarda ---
at.number_input(key="peso_kg_1").set_value(0.0); at.button(key="btn_guardar_peso_1").click(); at.run()
control(any("Falta el peso" in e for e in textos(at)["error"]), f"peso 0 frena: {textos(at)}")

# --- Corregir el peso con ✏️ ---
id_peso = DB["seguimiento_peso"][0]["id"]
at.button(key=f"corregir_peso_{id_peso}").click(); at.run()
control(at.number_input(key="peso_kg_1").value == 250.0, "✏️ carga el valor en el formulario")
control(any("Corrigiendo un registro de peso" in i for i in textos(at)["info"]), "muestra que se está corrigiendo")
at.number_input(key="peso_kg_1").set_value(70.0); at.button(key="btn_guardar_peso_1").click(); at.run()
control(len(DB["seguimiento_peso"]) == 1 and DB["seguimiento_peso"][0]["peso_kg"] == 70.0, "la corrección reemplaza el registro")
control("Corrigió un registro de peso" in acciones(), f"queda en el registro: {acciones()}")
control(not any("Corrigiendo" in i for i in textos(at)["info"]), "al guardar termina la corrección")

# --- Borrar pide confirmación ---
at.button(key=f"btn_borrar_peso_{id_peso}").click(); at.run()
control(any("¿Borrar el peso del" in w for w in textos(at)["warning"]) and DB["seguimiento_peso"], "primer toque solo pregunta")
at.button(key=f"no_borrar_peso_{id_peso}").click(); at.run()
control(len(DB["seguimiento_peso"]) == 1, "«No» no borra")
at.button(key=f"btn_borrar_peso_{id_peso}").click(); at.run()
at.button(key=f"si_borrar_peso_{id_peso}").click(); at.run()
control(not DB["seguimiento_peso"] and "Borró un registro de peso" in acciones(), "«Sí, borrar» borra y lo registra")

# --- Evaluación con fecha vieja: usa la edad que tenía ---
at.selectbox(key="selector_prueba").set_value("Prensión manual"); at.run()
at.date_input(key="eval_fecha_1").set_value(date(2020, 6, 1)); at.number_input(key="valor_prension").set_value(25.0)
at.button(key="btn_guardar_evaluacion").click(); at.run()
ev = DB.get("evaluaciones", [])
control(len(ev) == 1 and ev[0]["fecha"] == "2020-06-01" and ev[0]["edad"] == 50, f"evaluación con fecha y edad de ese día: {ev}")

# --- Evaluación con valor raro: pide confirmar ---
at.date_input(key="eval_fecha_1").set_value(date.today()); at.number_input(key="valor_prension").set_value(95.0)
at.button(key="btn_guardar_evaluacion").click(); at.run()
control(len(DB["evaluaciones"]) == 1 and any("Prensión manual: 95" in w for w in textos(at)["warning"]), "prensión 95 pide confirmar")

# --- Corregir la evaluación ---
at.button(key=f"corregir_eval_{ev[0]['id']}").click(); at.run()
control(at.number_input(key="valor_prension").value == 25.0 and at.date_input(key="eval_fecha_1").value == date(2020, 6, 1),
        "✏️ carga prueba, valor y fecha")
at.number_input(key="valor_prension").set_value(27.0); at.button(key="btn_guardar_evaluacion").click(); at.run()
control(len(DB["evaluaciones"]) == 1 and DB["evaluaciones"][0]["valor_medido"] == 27.0, "corrige la evaluación")

# --- Composición corporal: músculo mayor que el peso no se guarda ---
at.number_input(key="inbody_peso_1").set_value(60.0); at.number_input(key="inbody_musculo_1").set_value(70.0)
at.button(key="guardar_inbody_1").click(); at.run()
control(not DB.get("inbody_registros") and any("masa muscular" in e for e in textos(at)["error"]), "músculo > peso frena")

# --- Medicación: guardar, corregir y borrar desde el selector ---
at.text_input(key="med_droga_1").input("Metformina"); at.number_input(key="med_dosis_1").set_value(850.0)
at.text_input(key="med_unidad_1").input("mg"); at.button(key="btn_guardar_medicacion_1").click(); at.run()
control(len(DB.get("medicacion_evolucion", [])) == 1, f"guarda la medicación: {textos(at)}")
at.button(key="corregir_med_1").click(); at.run()
control(at.text_input(key="med_droga_1").value == "Metformina", "✏️ carga la medicación")
at.number_input(key="med_dosis_1").set_value(1000.0); at.button(key="btn_guardar_medicacion_1").click(); at.run()
control(len(DB["medicacion_evolucion"]) == 1 and DB["medicacion_evolucion"][0]["dosis"] == 1000.0, "corrige la dosis")
id_med = DB["medicacion_evolucion"][0]["id"]
at.button(key=f"btn_borrar_med_{id_med}").click(); at.run()
at.button(key=f"si_borrar_med_{id_med}").click(); at.run()
control(not DB["medicacion_evolucion"], "borra la medicación con confirmación")

# --- Informe PDF y Excel de todos los pacientes (leen de la base por base_datos.py) ---
at.button(key="btn_preparar_pdf_1").click(); at.run()
at.button(key="btn_preparar_excel").click(); at.run()
descargas = [d.label for d in at.get("download_button")]
control("⬇ Descargar PDF" in descargas and "⬇ Descargar Excel" in descargas, f"arma PDF y Excel: {descargas}")

control(not at.exception, f"sin excepciones al final: {at.exception}")
print(f"OK: {CONTROLES} controles")
