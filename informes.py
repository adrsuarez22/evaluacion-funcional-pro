"""Informes: PDF del paciente, Excel de todos los pacientes (con hoja Resumen y gráficos) e informe integrado del Resumen."""
import pandas as pd
from io import BytesIO
from calculos import (
    normalizar_sexo,
    calcular_edad_desde_fecha,
    clasificacion_icc,
    clasificacion_ica,
    clasificacion_obesidad_abdominal,
    clasificar_imc,
    evaluar_perfil_morfofuncional,
)
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import get_column_letter
from comun import (
    APP_DIR,
    ahora_usuario,
)
from base_datos import (
    obtener_historial_inbody,
    obtener_historial_medicacion,
    obtener_historial_paciente,
    obtener_historial_peso,
)


def preparar_df_estadistico(df):
    df = df.copy()

    columnas_fecha = ["FechaNacimiento", "Fecha"]
    for col in columnas_fecha:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.date

    if "Sexo" in df.columns:
        df["Sexo"] = df["Sexo"].apply(normalizar_sexo)

    if "FechaNacimiento" in df.columns and "Fecha" in df.columns:
        fecha_nac = pd.to_datetime(df["FechaNacimiento"], errors="coerce")
        fecha_med = pd.to_datetime(df["Fecha"], errors="coerce")
        df["Edad"] = ((fecha_med - fecha_nac).dt.days / 365.25).round(1)

    columnas_numericas = [
        "Peso_kg",
        "IMC",
        "Cintura_cm",
        "Cadera_cm",
        "ICC",
        "ICA",
        "Riesgo_ICC",
        "Riesgo_ICA",
        "Clasificacion_Abdominal",
        "Grasa_pct",
        "Musculo_kg",
        "Agua_pct",
        "Grasa_Visceral",
        "Prension",
        "Sit_to_Stand",
        "Marcha_4m",
        "SPPB",
        "TUG",
        "VO2max"
    ]

    for col in columnas_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def preparar_dataset_longitudinal(df_estadistico):

    columnas_base = [
        "Paciente",
        "PacienteID_Ficha",
        "Sexo",
        "FechaNacimiento",
        "Edad",
        "Fecha"
    ]

    columnas_base = [c for c in columnas_base if c in df_estadistico.columns]

    value_vars = [c for c in df_estadistico.columns if c not in columnas_base]

    df_long = df_estadistico.melt(
        id_vars=columnas_base,
        value_vars=value_vars,
        var_name="Variable",
        value_name="Valor"
    )

    df_long["Valor"] = pd.to_numeric(df_long["Valor"], errors="coerce")

    df_long = df_long.dropna(subset=["Valor"])

    mapa_unidades = {
        "Peso_kg": "kg",
        "IMC": "kg/m2",
        "Cintura_cm": "cm",
        "Cadera_cm": "cm",
        "ICC": "ratio",
        "ICA": "ratio",
        "Grasa_pct": "%",
        "Musculo_kg": "kg",
        "Agua_pct": "%",
        "Grasa_Visceral": "nivel",
        "Prension": "kg"
    }

    df_long["Unidad"] = df_long["Variable"].map(mapa_unidades).fillna("")

    df_long = df_long.sort_values(["Paciente", "Fecha", "Variable"])

    return df_long


def construir_ficha_paciente(paciente_actual, df_historial):
    if paciente_actual is None:
        return {
            "id": None,
            "nombre": "-",
            "sexo": "-",
            "fecha_nacimiento": None,
            "talla_m": None,
            "cantidad_evaluaciones": 0,
            "ultima_fecha": "-",
            "ultima_clasificacion": "-",
            "ultima_prueba": "-"
        }

    cantidad_evaluaciones = 0
    ultima_fecha = "-"
    ultima_clasificacion = "-"
    ultima_prueba = "-"

    if df_historial is not None and not df_historial.empty:
        df_tmp = df_historial.copy()

        if "fecha" in df_tmp.columns:
            df_tmp["fecha"] = pd.to_datetime(df_tmp["fecha"], errors="coerce")
            df_tmp = df_tmp.sort_values("fecha", ascending=False)

        cantidad_evaluaciones = len(df_tmp)

        if "fecha" in df_tmp.columns and pd.notna(df_tmp.iloc[0]["fecha"]):
            ultima_fecha = df_tmp.iloc[0]["fecha"].strftime("%d-%m-%Y")

        if "clasificacion" in df_tmp.columns and pd.notna(df_tmp.iloc[0]["clasificacion"]):
            ultima_clasificacion = str(df_tmp.iloc[0]["clasificacion"])

        if "prueba" in df_tmp.columns and pd.notna(df_tmp.iloc[0]["prueba"]):
            ultima_prueba = str(df_tmp.iloc[0]["prueba"])

    return {
        "id": paciente_actual.get("id"),
        "nombre": paciente_actual.get("nombre", "-"),
        "sexo": paciente_actual.get("sexo", "-"),
        "fecha_nacimiento": paciente_actual.get("fecha_nacimiento"),
        "talla_m": paciente_actual.get("talla_m"),
        "cantidad_evaluaciones": cantidad_evaluaciones,
        "ultima_fecha": ultima_fecha,
        "ultima_clasificacion": ultima_clasificacion,
        "ultima_prueba": ultima_prueba
    }


def preparar_df_exportacion(df):
    if df is None or df.empty:
        return pd.DataFrame()

    df_out = df.copy()

    for col in df_out.columns:
        if "fecha" in col.lower() or "created" in col.lower():
            try:
                df_out[col] = pd.to_datetime(df_out[col], errors="coerce")
                df_out[col] = df_out[col].dt.strftime("%Y-%m-%d")
            except Exception:
                pass

    return df_out


def enriquecer_historial_corporal(df, sexo, talla_m):
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    for col in [
        "peso_kg",
        "imc",
        "grasa_corporal_pct",
        "masa_muscular_kg",
        "agua_corporal_pct",
        "grasa_visceral",
        "metabolismo_basal"
    ]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    diagnosticos = []
    sugerencias = []
    motivos_lista = []
    clasif_imc_lista = []
    clasif_grasa_lista = []
    clasif_agua_lista = []
    clasif_visceral_lista = []
    musculo_rel_lista = []
    clasif_musculo_lista = []

    for _, row in df.iterrows():
        res = evaluar_perfil_morfofuncional(
            sexo=sexo,
            peso_kg=row.get("peso_kg"),
            talla_m=talla_m,
            grasa_pct=row.get("grasa_corporal_pct"),
            masa_muscular_kg=row.get("masa_muscular_kg"),
            agua_pct=row.get("agua_corporal_pct"),
            grasa_visceral=row.get("grasa_visceral")
        )

        diagnosticos.append(res["estado"])
        sugerencias.append(res["recomendacion"])
        motivos_lista.append(" | ".join(res["motivos"]) if res["motivos"] else "")
        clasif_imc_lista.append(res["clasif_imc"])
        clasif_grasa_lista.append(res["clasif_grasa"])
        clasif_agua_lista.append(res["clasif_agua"])
        clasif_visceral_lista.append(res["clasif_visceral"])
        musculo_rel_lista.append(res["musculo_rel_pct"])
        clasif_musculo_lista.append(res["clasif_musculo"])

    df["diagnostico_corporal"] = diagnosticos
    df["sugerencia_corporal"] = sugerencias
    df["motivos_corporal"] = motivos_lista
    df["clasif_imc"] = clasif_imc_lista
    df["clasif_grasa"] = clasif_grasa_lista
    df["clasif_agua"] = clasif_agua_lista
    df["clasif_visceral"] = clasif_visceral_lista
    df["musculo_rel_pct"] = musculo_rel_lista
    df["clasif_musculo"] = clasif_musculo_lista

    return df


def agregar_identificacion_paciente(df, ficha, origen=""):
    if df is None or df.empty:
        return pd.DataFrame(columns=[
            "Paciente",
            "PacienteID_Ficha",
            "Sexo",
            "Talla_m",
            "Origen"
        ])

    df_out = df.copy()

    rename_map = {}
    if "id" in df_out.columns:
        rename_map["id"] = "RegistroID"
    if "paciente_id" in df_out.columns:
        rename_map["paciente_id"] = "PacienteID_Registro"
    df_out = df_out.rename(columns=rename_map)

    columnas_identificacion = {
        "Paciente": ficha.get("nombre"),
        "PacienteID_Ficha": ficha.get("id"),
        "Sexo": ficha.get("sexo"),
        "Talla_m": ficha.get("talla_m"),
        "Origen": origen
    }

    for nombre_col, valor in reversed(list(columnas_identificacion.items())):
        if nombre_col in df_out.columns:
            df_out.drop(columns=[nombre_col], inplace=True)
        df_out.insert(0, nombre_col, valor)

    return df_out


def generar_df_analisis_cientifico(ficha, df_peso, df_inbody, df_eval, df_medicacion):
    filas = []

    sexo = ficha.get("sexo")
    talla_m = ficha.get("talla_m")

    def obtener_tratamiento_vigente(fecha_referencia):
        if df_medicacion is None or df_medicacion.empty or pd.isna(fecha_referencia):
            return ""

        meds = df_medicacion.copy()

        if "fecha_cambio" not in meds.columns:
            return ""

        meds["fecha_cambio"] = pd.to_datetime(meds["fecha_cambio"], errors="coerce")
        fecha_ref = pd.to_datetime(fecha_referencia, errors="coerce")

        meds = meds.dropna(subset=["fecha_cambio"])
        meds = meds[meds["fecha_cambio"] <= fecha_ref]

        if meds.empty:
            return ""

        meds = meds.sort_values("fecha_cambio", ascending=True)
        ultima = meds.iloc[-1]

        droga = str(ultima.get("droga", "")).strip()
        dosis = ultima.get("dosis")
        unidad = str(ultima.get("unidad", "")).strip()

        dosis_txt = ""
        if pd.notna(dosis):
            try:
                if float(dosis).is_integer():
                    dosis_txt = str(int(float(dosis)))
                else:
                    dosis_txt = str(round(float(dosis), 2))
            except Exception:
                dosis_txt = str(dosis).strip()

        if droga and dosis_txt and unidad:
            return f"{droga} {dosis_txt} {unidad}"
        elif droga and dosis_txt:
            return f"{droga} {dosis_txt}"
        elif droga:
            return droga
        else:
            return ""

    if df_eval is not None and not df_eval.empty:
        df_f = df_eval.copy()
        if "fecha" in df_f.columns:
            df_f["fecha"] = pd.to_datetime(df_f["fecha"], errors="coerce")

        for _, row in df_f.iterrows():
            fecha_row = row.get("fecha")
            prueba = str(row.get("prueba", "")).strip()
            valor = row.get("valor_medido")
            percentil = row.get("percentil")
            clasificacion = str(row.get("clasificacion", "")).strip()

            if prueba == "Prensión manual":
                resultado = f"{valor} kg" if pd.notna(valor) else ""
                evento = "Prensión manual"
            elif prueba == "Levantarse de la silla":
                resultado = f"{valor} rep" if pd.notna(valor) else ""
                evento = "Levantarse de la silla"
            elif prueba == "Caminata 6 minutos":
                resultado = f"{valor} m" if pd.notna(valor) else ""
                evento = "Caminata 6 minutos"
            else:
                resultado = str(valor) if pd.notna(valor) else ""
                evento = prueba

            filas.append({
                "Fecha": fecha_row,
                "Evento": evento,
                "Resultado": resultado,
                "Percentil": percentil,
                "Diagnostico": clasificacion,
                "Tratamiento": obtener_tratamiento_vigente(fecha_row)
            })

    if df_peso is not None and not df_peso.empty:
        df_p = df_peso.copy()
        if "fecha" in df_p.columns:
            df_p["fecha"] = pd.to_datetime(df_p["fecha"], errors="coerce")

        for _, row in df_p.iterrows():
            fecha_row = row.get("fecha")
            peso = row.get("peso_kg")
            imc = row.get("imc")

            peso_txt = f"{round(float(peso), 1)} kg" if pd.notna(peso) else "-"
            imc_txt = f"IMC {round(float(imc), 2)}" if pd.notna(imc) else "-"
            icc = row.get("icc")
            ica = row.get("ica")
            icc_txt = f"ICC {round(float(icc), 2)}" if pd.notna(icc) else ""
            ica_txt = f"ICA {round(float(ica), 2)}" if pd.notna(ica) else ""

            diagnostico = clasificar_imc(imc)[0] if pd.notna(imc) else ""

            partes_resultado = [peso_txt, imc_txt]
            if icc_txt:
                partes_resultado.append(icc_txt)
            if ica_txt:
                partes_resultado.append(ica_txt)

            filas.append({
                "Fecha": fecha_row,
                "Evento": "Peso / IMC",
                "Resultado": " / ".join(partes_resultado),
                "Percentil": None,
                "Diagnostico": diagnostico,
                "Tratamiento": obtener_tratamiento_vigente(fecha_row)
            })

    if df_inbody is not None and not df_inbody.empty:
        df_c = enriquecer_historial_corporal(df_inbody, str(sexo).strip().lower(), talla_m)
        if "fecha" in df_c.columns:
            df_c["fecha"] = pd.to_datetime(df_c["fecha"], errors="coerce")

        for _, row in df_c.iterrows():
            fecha_row = row.get("fecha")
            grasa = row.get("grasa_corporal_pct")
            musculo = row.get("masa_muscular_kg")
            diagnostico = str(row.get("diagnostico_corporal", "")).strip()

            partes = []
            if pd.notna(grasa):
                partes.append(f"{round(float(grasa), 1)}% grasa")
            if pd.notna(musculo):
                partes.append(f"{round(float(musculo), 1)} kg músculo")

            resultado = " / ".join(partes)

            filas.append({
                "Fecha": fecha_row,
                "Evento": "Composición corporal",
                "Resultado": resultado,
                "Percentil": None,
                "Diagnostico": diagnostico,
                "Tratamiento": obtener_tratamiento_vigente(fecha_row)
            })

    if df_medicacion is not None and not df_medicacion.empty:
        df_m = df_medicacion.copy()
        if "fecha_cambio" in df_m.columns:
            df_m["fecha_cambio"] = pd.to_datetime(df_m["fecha_cambio"], errors="coerce")

        for _, row in df_m.iterrows():
            fecha_row = row.get("fecha_cambio")
            droga = str(row.get("droga", "")).strip()
            dosis = row.get("dosis")
            unidad = str(row.get("unidad", "")).strip()
            frecuencia = str(row.get("frecuencia", "")).strip()
            via = str(row.get("via_administracion", "")).strip()
            estado = str(row.get("estado", "")).strip()

            dosis_txt = ""
            if pd.notna(dosis):
                try:
                    if float(dosis).is_integer():
                        dosis_txt = str(int(float(dosis)))
                    else:
                        dosis_txt = str(round(float(dosis), 2))
                except Exception:
                    dosis_txt = str(dosis).strip()

            resultado_partes = []
            if droga:
                resultado_partes.append(droga)
            if dosis_txt and unidad:
                resultado_partes.append(f"{dosis_txt} {unidad}")
            elif dosis_txt:
                resultado_partes.append(dosis_txt)
            if frecuencia:
                resultado_partes.append(f"{frecuencia}")
            if via:
                resultado_partes.append(via)

            filas.append({
                "Fecha": fecha_row,
                "Evento": "Tratamiento",
                "Resultado": " / ".join(resultado_partes),
                "Percentil": None,
                "Diagnostico": estado,
                "Tratamiento": obtener_tratamiento_vigente(fecha_row)
            })

    df_final = pd.DataFrame(filas)

    if not df_final.empty:
        df_final["Fecha"] = pd.to_datetime(df_final["Fecha"], errors="coerce")
        df_final = df_final.sort_values(["Fecha", "Evento"], ascending=[True, True]).reset_index(drop=True)

    return df_final


def _formatear_hoja_excel(ws):
    if ws.max_row == 0 or ws.max_column == 0:
        return

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    fill_header = PatternFill(fill_type="solid", fgColor="1F4E78")
    font_header = Font(color="FFFFFF", bold=True)

    for cell in ws[1]:
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for col_idx, column_cells in enumerate(ws.columns, start=1):
        max_length = 0
        for cell in column_cells:
            try:
                cell_value = "" if cell.value is None else str(cell.value)
                if len(cell_value) > max_length:
                    max_length = len(cell_value)
            except Exception:
                pass

        ancho = min(max(max_length + 2, 12), 40)
        ws.column_dimensions[get_column_letter(col_idx)].width = ancho

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def generar_tabla_estadistica(ficha, df_peso, df_inbody, df_eval, df_medicacion):
    from functools import reduce

    def normalizar_fecha_df(df, col_fecha):
        if df is None or df.empty:
            return df
        df = df.copy()
        df[col_fecha] = pd.to_datetime(df[col_fecha], errors="coerce").dt.normalize()
        df = df.dropna(subset=[col_fecha])
        return df

    if df_peso is not None and not df_peso.empty:
        peso = df_peso.copy()
        peso = normalizar_fecha_df(peso, "fecha")
        columnas_peso = ["fecha", "peso_kg", "imc", "cintura_cm", "cadera_cm", "icc", "ica"]
        columnas_peso = [c for c in columnas_peso if c in peso.columns]
        peso = peso[columnas_peso]
        peso["Riesgo_ICC"] = peso["icc"].apply(lambda x: clasificacion_icc(ficha.get("sexo"), x) if pd.notna(x) else "-") if "icc" in peso.columns else "-"
        peso["Riesgo_ICA"] = peso["ica"].apply(lambda x: clasificacion_ica(x) if pd.notna(x) else "-") if "ica" in peso.columns else "-"
        if "icc" in peso.columns and "ica" in peso.columns:
            peso["Clasificacion_Abdominal"] = peso.apply(
                lambda row: clasificacion_obesidad_abdominal(ficha.get("sexo"), row.get("icc"), row.get("ica")),
                axis=1
            )
        else:
            peso["Clasificacion_Abdominal"] = "-"
    else:
        peso = pd.DataFrame(columns=["fecha", "peso_kg", "imc", "cintura_cm", "cadera_cm", "icc", "ica", "Riesgo_ICC", "Riesgo_ICA", "Clasificacion_Abdominal"])

    if df_inbody is not None and not df_inbody.empty:
        inbody = df_inbody.copy()
        inbody = normalizar_fecha_df(inbody, "fecha")
        inbody = inbody[
            [
                "fecha",
                "grasa_corporal_pct",
                "masa_muscular_kg",
                "agua_corporal_pct",
                "grasa_visceral"
            ]
        ]
    else:
        inbody = pd.DataFrame(columns=[
            "fecha",
            "grasa_corporal_pct",
            "masa_muscular_kg",
            "agua_corporal_pct",
            "grasa_visceral"
        ])

    if df_eval is not None and not df_eval.empty:
        evals = df_eval.copy()
        evals = normalizar_fecha_df(evals, "fecha")

        prension = evals[evals["prueba"] == "Prensión manual"][["fecha", "valor_medido", "percentil"]].copy()
        prension.columns = ["fecha", "Prension_kg", "Prension_percentil"]

        silla = evals[evals["prueba"] == "Levantarse de la silla"][["fecha", "valor_medido", "percentil"]].copy()
        silla.columns = ["fecha", "SitToStand_rep", "SitToStand_percentil"]

        caminata = evals[evals["prueba"] == "Caminata 6 minutos"][["fecha", "valor_medido", "percentil"]].copy()
        caminata.columns = ["fecha", "Caminata6m_m", "Caminata6m_percentil"]
    else:
        prension = pd.DataFrame(columns=["fecha", "Prension_kg", "Prension_percentil"])
        silla = pd.DataFrame(columns=["fecha", "SitToStand_rep", "SitToStand_percentil"])
        caminata = pd.DataFrame(columns=["fecha", "Caminata6m_m", "Caminata6m_percentil"])

    if df_medicacion is not None and not df_medicacion.empty:
        med = df_medicacion.copy()
        med = normalizar_fecha_df(med, "fecha_cambio")
        med = med[
            [
                "fecha_cambio",
                "droga",
                "dosis",
                "unidad",
                "frecuencia",
                "via_administracion",
                "estado"
            ]
        ].copy()
        med.columns = [
            "fecha",
            "Droga",
            "Dosis",
            "Unidad",
            "Frecuencia",
            "Via",
            "Estado"
        ]
        med["fecha"] = pd.to_datetime(med["fecha"], errors="coerce").dt.normalize()
        med = med.dropna(subset=["fecha"])
    else:
        med = pd.DataFrame(columns=["fecha", "Droga", "Dosis", "Unidad", "Frecuencia", "Via", "Estado"])

    dfs = [peso, inbody, prension, silla, caminata, med]
    dfs_validos = [df for df in dfs if df is not None and not df.empty]

    if not dfs_validos:
        return pd.DataFrame()

    for i in range(len(dfs_validos)):
        dfs_validos[i] = dfs_validos[i].copy()
        dfs_validos[i]["fecha"] = pd.to_datetime(dfs_validos[i]["fecha"], errors="coerce").dt.normalize()

    df_final = reduce(lambda left, right: pd.merge(left, right, on="fecha", how="outer"), dfs_validos)

    df_final = df_final.sort_values("fecha").reset_index(drop=True)

    df_final.rename(
        columns={
            "fecha": "Fecha",
            "peso_kg": "Peso_kg",
            "imc": "IMC",
            "cintura_cm": "Cintura_cm",
            "cadera_cm": "Cadera_cm",
            "icc": "ICC",
            "ica": "ICA",
            "Riesgo_ICC": "Riesgo_ICC",
            "Riesgo_ICA": "Riesgo_ICA",
            "Clasificacion_Abdominal": "Clasificacion_Abdominal",
            "grasa_corporal_pct": "Grasa_pct",
            "masa_muscular_kg": "Musculo_kg",
            "agua_corporal_pct": "Agua_pct",
            "grasa_visceral": "Grasa_Visceral"
        },
        inplace=True
    )

    df_final.insert(0, "PacienteID_Ficha", ficha.get("id"))
    df_final.insert(0, "Paciente", ficha.get("nombre"))
    df_final.insert(2, "Sexo", ficha.get("sexo"))
    df_final.insert(3, "FechaNacimiento", ficha.get("fecha_nacimiento"))

    df_final["Fecha"] = pd.to_datetime(df_final["Fecha"], errors="coerce")
    df_final["FechaNacimiento"] = pd.to_datetime(df_final["FechaNacimiento"], errors="coerce")
    df_final["Edad"] = ((df_final["Fecha"] - df_final["FechaNacimiento"]).dt.days / 365.25).round(1)

    columnas_orden = [
        "Paciente",
        "PacienteID_Ficha",
        "Sexo",
        "FechaNacimiento",
        "Edad",
        "Fecha",
        "Peso_kg",
        "IMC",
        "Cintura_cm",
        "Cadera_cm",
        "ICC",
        "ICA",
        "Grasa_pct",
        "Musculo_kg",
        "Agua_pct",
        "Grasa_Visceral",
        "Prension_kg",
        "Prension_percentil",
        "SitToStand_rep",
        "SitToStand_percentil",
        "Caminata6m_m",
        "Caminata6m_percentil",
        "Droga",
        "Dosis",
        "Unidad",
        "Frecuencia",
        "Via",
        "Estado"
    ]

    columnas_presentes = [c for c in columnas_orden if c in df_final.columns]
    df_final = df_final[columnas_presentes]

    return df_final


ORDEN_IMC = ["Bajo peso", "Normal", "Sobrepeso", "Obesidad"]


GRUPOS_EDAD = [("Menos de 40", 0, 39), ("40 a 49", 40, 49), ("50 a 59", 50, 59), ("60 a 69", 60, 69), ("70 o más", 70, 200)]


def _fila_resumen_paciente(p, df_peso, df_eval, df_medicacion):
    """Lo que la hoja Resumen necesita de un paciente: sexo, edad, primer y último IMC, droga activa."""
    sexo = normalizar_sexo(p.get("sexo"))
    sexo = {"mujer": "Mujer", "hombre": "Hombre"}.get(sexo, "Sin dato")
    edad = calcular_edad_desde_fecha(p.get("fecha_nacimiento")) or None

    imc_inicio = imc_actual = None
    mediciones = 0
    if df_peso is not None and not df_peso.empty and "imc" in df_peso.columns:
        d = df_peso.copy()
        d["fecha"] = pd.to_datetime(d.get("fecha"), errors="coerce")
        d["imc"] = pd.to_numeric(d["imc"], errors="coerce")
        d = d.dropna(subset=["fecha", "imc"]).sort_values("fecha")
        mediciones = len(d)
        if mediciones:
            imc_inicio, imc_actual = float(d["imc"].iloc[0]), float(d["imc"].iloc[-1])

    droga = "Sin medicación"
    if df_medicacion is not None and not df_medicacion.empty and "droga" in df_medicacion.columns:
        m = df_medicacion.copy()
        m["fecha_cambio"] = pd.to_datetime(m.get("fecha_cambio"), errors="coerce")
        m = m.sort_values("fecha_cambio")
        ultima = m.iloc[-1]
        estado = str(ultima.get("estado", "")).strip().lower()
        nombre = str(ultima.get("droga", "") or "").strip()
        if nombre and estado in ("activa", "modificada"):
            droga = nombre[:1].upper() + nombre[1:]

    return {"sexo": sexo, "edad": edad, "imc_inicio": imc_inicio, "imc_actual": imc_actual, "mediciones": mediciones,
            "droga": droga, "con_eval": df_eval is not None and not df_eval.empty}


def _hoja_resumen(workbook, filas):
    ws = workbook.create_sheet("Resumen", 0)
    df = pd.DataFrame(filas, columns=["sexo", "edad", "imc_inicio", "imc_actual", "mediciones", "droga", "con_eval"])
    total = len(df)

    titulo = Font(bold=True, size=15, color="0F7C7E")
    seccion = Font(bold=True, size=12, color="17302F")
    cab_font = Font(bold=True, color="FFFFFF")
    cab_fill = PatternFill("solid", fgColor="0F7C7E")
    borde = Border(bottom=Side(style="thin", color="DBE5E3"))
    fila = [1]

    def escribir(valores, font=None, fill=None, formatos=None):
        r = fila[0]
        for c, v in enumerate(valores, start=1):
            celda = ws.cell(row=r, column=c, value=v)
            if font:
                celda.font = font
            if fill:
                celda.fill = fill
            celda.border = borde
            if formatos and c - 1 < len(formatos) and formatos[c - 1]:
                celda.number_format = formatos[c - 1]
        fila[0] += 1
        return r

    def tabla(titulo_seccion, encabezado, renglones, formatos=None, nota=None):
        fila[0] += 1
        ws.cell(row=fila[0], column=1, value=titulo_seccion).font = seccion
        fila[0] += 1
        if nota:
            ws.cell(row=fila[0], column=1, value=nota).font = Font(italic=True, color="5A6F6D")
            fila[0] += 1
        r_cab = escribir(encabezado, cab_font, cab_fill)
        for ren in renglones:
            escribir(ren, formatos=formatos)
        return r_cab, fila[0] - 1

    def pct(n, d):
        return (n / d) if d else 0

    ws.cell(row=1, column=1, value="Resumen estadístico · Método Dra. Petratti").font = titulo
    ws.cell(row=2, column=1, value=f"Generado el {ahora_usuario():%d/%m/%Y %H:%M} · {total} pacientes").font = Font(color="5A6F6D")
    fila[0] = 3

    con_med = int((df["droga"] != "Sin medicación").sum())
    tabla("Pacientes", ["Concepto", "Pacientes", "%"], [
        ["Total", total, 1 if total else 0],
        ["Con evaluación funcional", int(df["con_eval"].sum()), pct(int(df["con_eval"].sum()), total)],
        ["Con registro de peso", int((df["mediciones"] > 0).sum()), pct(int((df["mediciones"] > 0).sum()), total)],
        ["Con medicación activa", con_med, pct(con_med, total)],
        ["Sin medicación activa", total - con_med, pct(total - con_med, total)],
    ], formatos=[None, "0", "0.0%"])

    edades = pd.to_numeric(df["edad"], errors="coerce").dropna()
    tabla("Edad (años)", ["Medida", "Valor"], [
        ["Pacientes con dato", int(len(edades))],
        ["Promedio", float(edades.mean()) if len(edades) else None],
        ["Desvío estándar", float(edades.std()) if len(edades) > 1 else None],
        ["Mediana", float(edades.median()) if len(edades) else None],
        ["Mínimo", float(edades.min()) if len(edades) else None],
        ["Máximo", float(edades.max()) if len(edades) else None],
    ], formatos=[None, "0.0"])
    ren_edad = [[g, int(((edades >= a) & (edades <= b)).sum()), pct(int(((edades >= a) & (edades <= b)).sum()), len(edades))]
                for g, a, b in GRUPOS_EDAD]
    edad_ini, edad_fin = tabla("Grupos de edad", ["Grupo", "Pacientes", "%"], ren_edad, formatos=[None, "0", "0.0%"])

    sexos = [s for s in ["Mujer", "Hombre", "Sin dato"] if (df["sexo"] == s).any()]
    sexo_ini, sexo_fin = tabla("Sexo", ["Sexo", "Pacientes", "%"],
                               [[s, int((df["sexo"] == s).sum()), pct(int((df["sexo"] == s).sum()), total)] for s in sexos],
                               formatos=[None, "0", "0.0%"])

    con_imc = df.dropna(subset=["imc_actual"]).copy()
    con_imc["clase"] = con_imc["imc_actual"].apply(lambda v: clasificar_imc(float(v))[0])
    tabla("IMC actual (último registro de cada paciente)", ["Medida", "Valor"], [
        ["Pacientes con dato", int(len(con_imc))],
        ["Promedio", float(con_imc["imc_actual"].mean()) if len(con_imc) else None],
        ["Desvío estándar", float(con_imc["imc_actual"].std()) if len(con_imc) > 1 else None],
    ], formatos=[None, "0.00"])
    sexos_imc = [s for s in ["Mujer", "Hombre"] if (con_imc["sexo"] == s).any()]
    ren_imc = []
    for clase in ORDEN_IMC:
        por_sexo = [int(((con_imc["clase"] == clase) & (con_imc["sexo"] == s)).sum()) for s in sexos_imc]
        n = int((con_imc["clase"] == clase).sum())
        ren_imc.append([clase] + por_sexo + [n, pct(n, len(con_imc))])
    imc_ini, imc_fin = tabla("Clasificación por IMC", ["Clasificación"] + sexos_imc + ["Total", "%"], ren_imc,
                             formatos=[None] + ["0"] * (len(sexos_imc) + 1) + ["0.0%"])

    grupos_med = []
    for droga, g in df.groupby("droga"):
        g_imc = g.dropna(subset=["imc_actual"])
        g_dos = g[(g["mediciones"] >= 2)]
        grupos_med.append([
            droga, int(len(g)),
            float(g_imc["imc_actual"].mean()) if len(g_imc) else None,
            float(g_dos["imc_inicio"].mean()) if len(g_dos) else None,
            float((g_dos["imc_actual"] - g_dos["imc_inicio"]).mean()) if len(g_dos) else None,
            int(len(g_dos)),
        ])
    grupos_med.sort(key=lambda r: (r[0] == "Sin medicación", -r[1]))
    nota_med = None
    if len(grupos_med) < 2:
        nota_med = "Hay un solo grupo de medicación: no hay contra qué comparar, por eso no va el gráfico."
    med_ini, med_fin = tabla(
        "IMC según medicación activa",
        ["Medicación", "Pacientes", "IMC actual (promedio)", "IMC al inicio (promedio)", "Variación de IMC (puntos)",
         "Pacientes con 2 o más mediciones"],
        grupos_med, formatos=[None, "0", "0.00", "0.00", "+0.00;-0.00;0.00", "0"], nota=nota_med)
    fila[0] += 1
    ws.cell(row=fila[0], column=1, value=(
        "Medicación activa = último registro de medicación del paciente en estado Activa o Modificada. "
        "La variación compara la primera y la última medición de peso de cada paciente con 2 o más mediciones."
    )).font = Font(italic=True, color="5A6F6D")

    ws.column_dimensions["A"].width = 34
    for col in "BCDEF":
        ws.column_dimensions[col].width = 18

    # Gráficos (nativos de Excel: se editan y se copian a Word o PowerPoint)
    colores = ["0F7C7E", "8DB52A", "D0DD96", "5A6F6D"]

    def anclar(graf, celda, ancho=16, alto=7.5):
        graf.width, graf.height = ancho, alto
        if isinstance(graf, BarChart):
            graf.x_axis.delete = False   # sin esto, Excel nuevo esconde los ejes
            graf.y_axis.delete = False
            for i, serie in enumerate(graf.series):
                serie.graphicalProperties.solidFill = colores[i % len(colores)]
                serie.graphicalProperties.line.solidFill = colores[i % len(colores)]
        ws.add_chart(graf, celda)

    if sexo_fin > sexo_ini:
        torta = PieChart()
        torta.title = "Pacientes por sexo"
        torta.add_data(Reference(ws, min_col=2, min_row=sexo_ini, max_row=sexo_fin), titles_from_data=True)
        torta.set_categories(Reference(ws, min_col=1, min_row=sexo_ini + 1, max_row=sexo_fin))
        torta.dataLabels = DataLabelList()
        torta.dataLabels.showPercent = True
        for attr in ("showVal", "showCatName", "showSerName", "showLegendKey"):
            setattr(torta.dataLabels, attr, False)
        from openpyxl.chart.series import DataPoint
        for i in range(sexo_fin - sexo_ini):
            punto = DataPoint(idx=i)
            punto.graphicalProperties.solidFill = colores[i % len(colores)]
            torta.series[0].dPt.append(punto)
        anclar(torta, "H3", 12, 7)

    barras_edad = BarChart()
    barras_edad.title = "Pacientes por grupo de edad"
    barras_edad.add_data(Reference(ws, min_col=2, min_row=edad_ini, max_row=edad_fin), titles_from_data=True)
    barras_edad.set_categories(Reference(ws, min_col=1, min_row=edad_ini + 1, max_row=edad_fin))
    barras_edad.legend = None
    barras_edad.y_axis.title = "Pacientes"
    barras_edad.y_axis.scaling.min = 0
    anclar(barras_edad, "H18")

    barras_imc = BarChart()
    barras_imc.title = "Clasificación por IMC según sexo"
    barras_imc.add_data(Reference(ws, min_col=2, max_col=1 + len(sexos_imc), min_row=imc_ini, max_row=imc_fin),
                        titles_from_data=True)
    barras_imc.set_categories(Reference(ws, min_col=1, min_row=imc_ini + 1, max_row=imc_fin))
    barras_imc.y_axis.title = "Pacientes"
    barras_imc.y_axis.scaling.min = 0
    anclar(barras_imc, "H34")

    if len(grupos_med) >= 2:
        barras_med = BarChart()
        barras_med.title = "IMC al inicio y actual según medicación"
        barras_med.add_data(Reference(ws, min_col=3, max_col=4, min_row=med_ini, max_row=med_fin), titles_from_data=True)
        barras_med.set_categories(Reference(ws, min_col=1, min_row=med_ini + 1, max_row=med_fin))
        barras_med.y_axis.title = "IMC promedio"
        barras_med.y_axis.scaling.min = 0
        anclar(barras_med, "H50")

        barras_var = BarChart()
        barras_var.title = "Variación de IMC desde el inicio según medicación"
        barras_var.add_data(Reference(ws, min_col=5, min_row=med_ini, max_row=med_fin), titles_from_data=True)
        barras_var.set_categories(Reference(ws, min_col=1, min_row=med_ini + 1, max_row=med_fin))
        barras_var.legend = None
        barras_var.y_axis.title = "Puntos de IMC"
        barras_var.x_axis.tickLblPos = "low"   # los nombres abajo aunque las barras sean negativas
        anclar(barras_var, "H66")

    ws.sheet_view.showGridLines = False
    workbook.active = 0


def generar_excel_general(pacientes):
    output = BytesIO()
    tablas = []
    filas_resumen = []

    for p in pacientes:
        ficha_local = {
            "id": p.get("id"),
            "nombre": p.get("nombre"),
            "sexo": p.get("sexo"),
            "fecha_nacimiento": p.get("fecha_nacimiento"),
            "talla_m": p.get("talla_m")
        }

        paciente_id = p.get("id")

        df_peso_p = obtener_historial_peso(paciente_id)
        df_inbody_p = obtener_historial_inbody(paciente_id)
        df_eval_p = obtener_historial_paciente(paciente_id)
        df_medicacion_p = obtener_historial_medicacion(paciente_id)

        tabla_p = generar_tabla_estadistica(
            ficha=ficha_local,
            df_peso=df_peso_p,
            df_inbody=df_inbody_p,
            df_eval=df_eval_p,
            df_medicacion=df_medicacion_p
        )

        if tabla_p is not None and not tabla_p.empty:
            tablas.append(tabla_p)

        filas_resumen.append(_fila_resumen_paciente(p, df_peso_p, df_eval_p, df_medicacion_p))

    if tablas:
        df_estadistico = pd.concat(tablas, ignore_index=True)
        df_estadistico["Fecha"] = pd.to_datetime(df_estadistico["Fecha"], errors="coerce")
        df_estadistico = df_estadistico.sort_values(["Paciente", "Fecha"]).reset_index(drop=True)
    else:
        df_estadistico = pd.DataFrame(columns=[
            "Paciente",
            "PacienteID_Ficha",
            "Sexo",
            "FechaNacimiento",
            "Edad",
            "Fecha",
            "Peso_kg",
            "IMC",
            "Cintura_cm",
            "Cadera_cm",
            "ICC",
            "ICA",
            "Riesgo_ICC",
            "Riesgo_ICA",
            "Clasificacion_Abdominal",
            "Grasa_pct",
            "Musculo_kg",
            "Agua_pct",
            "Grasa_Visceral",
            "Prension_kg",
            "Prension_percentil",
            "SitToStand_rep",
            "SitToStand_percentil",
            "Caminata6m_m",
            "Caminata6m_percentil",
            "Droga",
            "Dosis",
            "Unidad",
            "Frecuencia",
            "Via",
            "Estado"
        ])

    df_estadistico_limpio = preparar_df_estadistico(preparar_df_exportacion(df_estadistico))
    df_longitudinal = preparar_dataset_longitudinal(df_estadistico_limpio)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_estadistico_limpio.to_excel(
            writer,
            sheet_name="Datos_Estadisticos",
            index=False
        )

        df_longitudinal.to_excel(
            writer,
            sheet_name="Dataset_Longitudinal",
            index=False
        )

        workbook = writer.book
        _formatear_hoja_excel(workbook["Datos_Estadisticos"])
        _formatear_hoja_excel(workbook["Dataset_Longitudinal"])
        _hoja_resumen(workbook, filas_resumen)

    output.seek(0)
    return output


def _texto_seguro(valor):
    if pd.isna(valor):
        return "-"
    valor = str(valor).strip()
    return valor if valor else "-"


def _df_para_pdf(df):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    for col in out.columns:
        if "fecha" in col.lower() or "created" in col.lower():
            out[col] = pd.to_datetime(out[col], errors="coerce").dt.strftime("%Y-%m-%d")

    return out.fillna("-")


def _valor_numerico_o_none(valor):
    if valor in [None, "", "-"]:
        return None
    try:
        if pd.isna(valor):
            return None
    except Exception:
        pass
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _formatear_numero_pdf(valor, decimales=2):
    numero = _valor_numerico_o_none(valor)
    if numero is None:
        return "-"
    return f"{numero:.{decimales}f}"


def _tabla_pdf_desde_df(df, columnas, titulos, anchos_cm, styles):
    if df is None or df.empty:
        return Paragraph("Sin datos.", styles["Normal"])

    df = df.copy()
    columnas_validas = [c for c in columnas if c in df.columns]
    titulos_validos = [titulos[i] for i, c in enumerate(columnas) if c in df.columns]
    anchos_validos = [anchos_cm[i] * cm for i, c in enumerate(columnas) if c in df.columns]

    data = [[Paragraph(f"<b>{t}</b>", styles["TablaHeader"]) for t in titulos_validos]]

    for _, row in df.iterrows():
        fila = []
        for c in columnas_validas:
            txt = _texto_seguro(row.get(c))
            fila.append(Paragraph(txt, styles["TablaBody"]))
        data.append(fila)

    tabla = Table(data, colWidths=anchos_validos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 7.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C9D2DF")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.HexColor("#F7FAFC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return tabla


def header_pdf(canvas, doc):
    logo_path = APP_DIR / "LogoPetratti.jpeg"

    if not logo_path.exists():
        return

    canvas.saveState()
    try:
        canvas.drawImage(
            str(logo_path),
            doc.pagesize[0] - 7 * cm,
            doc.pagesize[1] - 3.2 * cm,
            width=6 * cm,
            height=2.4 * cm,
            preserveAspectRatio=True,
            anchor="c",
            mask="auto"
        )
    finally:
        canvas.restoreState()


def generar_pdf_paciente(ficha, df_peso, df_inbody, df_eval, df_medicacion):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=1.2 * cm,
        leftMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TituloMain", parent=styles["Heading1"], fontSize=18, leading=22, spaceAfter=10))
    styles.add(ParagraphStyle(name="SubTitulo", parent=styles["Heading2"], fontSize=12, leading=15, spaceBefore=8, spaceAfter=6))
    styles.add(ParagraphStyle(name="TablaHeader", parent=styles["Normal"], fontSize=8, textColor=colors.white))
    styles.add(ParagraphStyle(name="TablaBody", parent=styles["Normal"], fontSize=7.5, leading=9))
    styles.add(ParagraphStyle(name="Caja", parent=styles["Normal"], fontSize=9, leading=12))
    styles.add(ParagraphStyle(name="Firma", parent=styles["Normal"], fontSize=9.5, leading=12, spaceAfter=2))

    story = []

    story.append(Paragraph("Método Dra. Petratti", styles["TituloMain"]))
    story.append(Paragraph(f"<b>Paciente:</b> {_texto_seguro(ficha.get('nombre'))}", styles["Caja"]))
    story.append(Paragraph(f"<b>Sexo:</b> {_texto_seguro(ficha.get('sexo'))}", styles["Caja"]))
    story.append(Paragraph(f"<b>Talla:</b> {_texto_seguro(ficha.get('talla_m'))} m", styles["Caja"]))
    story.append(Paragraph(f"<b>Fecha del reporte:</b> {ahora_usuario().strftime('%Y-%m-%d %H:%M')}", styles["Caja"]))
    story.append(Spacer(1, 0.25 * cm))

    df_peso_pdf = _df_para_pdf(df_peso)
    df_inbody_pdf = _df_para_pdf(df_inbody)
    df_eval_pdf = _df_para_pdf(df_eval)
    df_medicacion_pdf = _df_para_pdf(df_medicacion)

    df_analisis_pdf = generar_df_analisis_cientifico(
        ficha=ficha,
        df_peso=df_peso,
        df_inbody=df_inbody,
        df_eval=df_eval,
        df_medicacion=df_medicacion
    )
    df_analisis_pdf = _df_para_pdf(df_analisis_pdf)

    if df_inbody_pdf is not None and not df_inbody_pdf.empty:
        df_inbody_pdf = enriquecer_historial_corporal(
            df_inbody_pdf,
            str(ficha.get("sexo", "")).strip().lower(),
            ficha.get("talla_m")
        )
        df_inbody_pdf = _df_para_pdf(df_inbody_pdf)

    if df_inbody_pdf is not None and not df_inbody_pdf.empty:
        ultimo_corporal = df_inbody_pdf.copy()
        if "fecha" in ultimo_corporal.columns:
            ultimo_corporal["fecha_orden"] = pd.to_datetime(ultimo_corporal["fecha"], errors="coerce")
            ultimo_corporal = ultimo_corporal.sort_values("fecha_orden", ascending=False)
        ult = ultimo_corporal.iloc[0]

        story.append(Paragraph("Diagnóstico corporal actual", styles["SubTitulo"]))
        story.append(Paragraph(f"<b>Diagnóstico:</b> {_texto_seguro(ult.get('diagnostico_corporal'))}", styles["Caja"]))
        story.append(Paragraph(f"<b>Sugerencia:</b> {_texto_seguro(ult.get('sugerencia_corporal'))}", styles["Caja"]))
        story.append(Paragraph(f"<b>Motivos:</b> {_texto_seguro(ult.get('motivos_corporal'))}", styles["Caja"]))
        story.append(Spacer(1, 0.25 * cm))

    story.append(Paragraph("Historial de peso e IMC", styles["SubTitulo"]))
    story.append(_tabla_pdf_desde_df(
        df_peso_pdf,
        columnas=["fecha", "peso_kg", "imc", "cintura_cm", "cadera_cm", "icc", "ica"],
        titulos=["Fecha", "Peso (kg)", "IMC", "Cintura", "Cadera", "ICC", "ICA"],
        anchos_cm=[2.4, 2.1, 1.6, 2.0, 2.0, 1.5, 1.5],
        styles=styles
    ))
    story.append(Spacer(1, 0.2 * cm))

    ultimo_peso_pdf = obtener_ultimo_registro(df_peso_pdf, "fecha")
    if ultimo_peso_pdf is not None:
        icc_pdf = _valor_numerico_o_none(ultimo_peso_pdf.get("icc"))
        ica_pdf = _valor_numerico_o_none(ultimo_peso_pdf.get("ica"))

        clasif_icc_pdf = clasificacion_icc(ficha.get("sexo"), icc_pdf)
        clasif_ica_pdf = clasificacion_ica(ica_pdf)
        clasif_abdominal_pdf = clasificacion_obesidad_abdominal(ficha.get("sexo"), icc_pdf, ica_pdf)

        story.append(Paragraph("Clasificación abdominal automática", styles["SubTitulo"]))
        story.append(Paragraph(
            f"<b>ICC:</b> {_formatear_numero_pdf(icc_pdf, 2)} — {_texto_seguro(clasif_icc_pdf)}",
            styles["Caja"]
        ))
        story.append(Paragraph(
            f"<b>ICA:</b> {_formatear_numero_pdf(ica_pdf, 2)} — {_texto_seguro(clasif_ica_pdf)}",
            styles["Caja"]
        ))
        story.append(Paragraph(
            f"<b>Conclusión abdominal:</b> {_texto_seguro(clasif_abdominal_pdf)}",
            styles["Caja"]
        ))
        story.append(Spacer(1, 0.25 * cm))
    else:
        story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("Historial de composición corporal", styles["SubTitulo"]))
    story.append(_tabla_pdf_desde_df(
        df_inbody_pdf,
        columnas=[
            "fecha",
            "peso_kg",
            "imc",
            "grasa_corporal_pct",
            "masa_muscular_kg",
            "agua_corporal_pct",
            "grasa_visceral",
            "diagnostico_corporal"
        ],
        titulos=[
            "Fecha",
            "Peso",
            "IMC",
            "% Grasa",
            "Músculo kg",
            "% Agua",
            "Visceral",
            "Diagnóstico"
        ],
        anchos_cm=[2.8, 2.1, 1.7, 2.2, 2.4, 2.1, 1.8, 4.1],
        styles=styles
    ))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("Evaluaciones funcionales", styles["SubTitulo"]))
    story.append(_tabla_pdf_desde_df(
        df_eval_pdf,
        columnas=["fecha", "prueba", "valor_medido", "percentil", "clasificacion"],
        titulos=["Fecha", "Prueba", "Valor", "Percentil", "Clasificación"],
        anchos_cm=[2.8, 5.7, 2.2, 2.0, 3.5],
        styles=styles
    ))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("Historial de medicación", styles["SubTitulo"]))
    story.append(_tabla_pdf_desde_df(
        df_medicacion_pdf,
        columnas=["fecha_cambio", "droga", "dosis", "unidad", "frecuencia", "via_administracion", "estado", "observaciones"],
        titulos=["Fecha", "Droga", "Dosis", "Unidad", "Frecuencia", "Vía", "Estado", "Observaciones"],
        anchos_cm=[2.2, 3.3, 1.6, 1.5, 2.3, 2.1, 1.8, 3.2],
        styles=styles
    ))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("Análisis integrado", styles["SubTitulo"]))
    story.append(_tabla_pdf_desde_df(
        df_analisis_pdf,
        columnas=["Fecha", "Evento", "Resultado", "Percentil", "Diagnostico", "Tratamiento"],
        titulos=["Fecha", "Evento", "Resultado", "Percentil", "Diagnóstico", "Tratamiento"],
        anchos_cm=[2.0, 3.4, 4.2, 1.5, 2.8, 3.6],
        styles=styles
    ))

    informe_pdf = generar_informe_integrado_paciente(
        ficha=ficha,
        df_peso=df_peso,
        df_inbody=df_inbody,
        df_eval=df_eval,
        df_medicacion=df_medicacion
    )
    percentiles_pdf = informe_pdf.get("percentiles_funcionales", {})
    p_caminata_pdf = percentiles_pdf.get("Caminata 6 minutos")
    p_prension_pdf = percentiles_pdf.get("Prensión manual")
    p_silla_pdf = percentiles_pdf.get("Levantarse de la silla")

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Resumen funcional integrado", styles["SubTitulo"]))
    story.append(Paragraph(
        f"<b>Caminata 6 minutos:</b> {('P' + str(p_caminata_pdf)) if p_caminata_pdf is not None else '-'}",
        styles["Caja"]
    ))
    story.append(Paragraph(
        f"<b>Prensión manual:</b> {('P' + str(p_prension_pdf)) if p_prension_pdf is not None else '-'}",
        styles["Caja"]
    ))
    story.append(Paragraph(
        f"<b>Levantarse de la silla:</b> {('P' + str(p_silla_pdf)) if p_silla_pdf is not None else '-'}",
        styles["Caja"]
    ))
    story.append(Paragraph(
        f"<b>Comentario clínico unificado:</b> {informe_pdf.get('comentario_unificado', '-')}",
        styles["Caja"]
    ))
    story.append(Paragraph(
        f"<b>Recomendación unificada:</b> {informe_pdf.get('recomendacion_final', '-')}",
        styles["Caja"]
    ))

    story.append(Spacer(1, 0.55 * cm))
    story.append(Paragraph("<font color='#B0B7C3'>______________________________________________</font>", styles["Caja"]))
    story.append(Spacer(1, 0.12 * cm))
    story.append(Paragraph("<b>Dra. Cristina B. Petratti</b>", styles["Firma"]))
    story.append(Paragraph("Médico de Familia – Especialista en Obesidad y Nutrición", styles["Firma"]))
    story.append(Paragraph("Nº Colegiada: 032880978", styles["Firma"]))
    story.append(Paragraph("Método Dra. Petratti", styles["Firma"]))
    story.append(Paragraph("www.cristinapetratti.com", styles["Firma"]))
    story.append(Paragraph("Instagram: @crispetratti", styles["Firma"]))

    doc.build(
    story,
    onFirstPage=header_pdf,
    onLaterPages=header_pdf
    )
    buffer.seek(0)
    return buffer


def obtener_ultimo_registro(df, columna_fecha="fecha"):
    if df is None or df.empty:
        return None

    df_tmp = df.copy()

    if columna_fecha in df_tmp.columns:
        df_tmp[columna_fecha] = pd.to_datetime(df_tmp[columna_fecha], errors="coerce")

    columnas_sort = []
    ascending_sort = []

    if columna_fecha in df_tmp.columns:
        columnas_sort.append(columna_fecha)
        ascending_sort.append(False)

    if "created_at" in df_tmp.columns:
        df_tmp["created_at"] = pd.to_datetime(df_tmp["created_at"], errors="coerce")
        columnas_sort.append("created_at")
        ascending_sort.append(False)

    if "id" in df_tmp.columns:
        columnas_sort.append("id")
        ascending_sort.append(False)

    if columnas_sort:
        df_tmp = df_tmp.sort_values(columnas_sort, ascending=ascending_sort)

    if df_tmp.empty:
        return None

    return df_tmp.iloc[0]


def color_estado_global_informe(estado):
    mapa = {
        "Perfil conservado": ("#2e7d32", "#ffffff"),
        "Riesgo funcional leve": ("#f9a825", "#1f1f1f"),
        "Riesgo funcional moderado": ("#ef6c00", "#ffffff"),
        "Riesgo funcional alto": ("#c62828", "#ffffff"),
        "Riesgo cardiometabólico": ("#ad1457", "#ffffff"),
        "Riesgo combinado": ("#6a1b9a", "#ffffff"),
        "Sin datos suficientes": ("#757575", "#ffffff")
    }
    return mapa.get(estado, ("#757575", "#ffffff"))


def generar_informe_integrado_paciente(ficha, df_peso, df_inbody, df_eval, df_medicacion):
    filas_resumen = []

    nombre = ficha.get("nombre", "-")
    sexo = str(ficha.get("sexo", "")).strip().lower()
    talla_m = ficha.get("talla_m")

    ultimo_peso = obtener_ultimo_registro(df_peso, "fecha")
    ultimo_inbody = None
    if df_inbody is not None and not df_inbody.empty and talla_m is not None:
        df_inbody_enriquecido = enriquecer_historial_corporal(df_inbody, sexo, talla_m)
        ultimo_inbody = obtener_ultimo_registro(df_inbody_enriquecido, "fecha")
    else:
        df_inbody_enriquecido = pd.DataFrame()

    df_eval_tmp = df_eval.copy() if df_eval is not None else pd.DataFrame()
    if not df_eval_tmp.empty and "fecha" in df_eval_tmp.columns:
        df_eval_tmp["fecha"] = pd.to_datetime(df_eval_tmp["fecha"], errors="coerce")
        df_eval_tmp = df_eval_tmp.sort_values(["prueba", "fecha"], ascending=[True, False])

    ultimos_funcionales = {}
    if not df_eval_tmp.empty:
        for prueba in ["Caminata 6 minutos", "Prensión manual", "Levantarse de la silla"]:
            df_prueba = df_eval_tmp[df_eval_tmp["prueba"].astype(str).str.strip() == prueba].copy()
            if not df_prueba.empty:
                ultimos_funcionales[prueba] = df_prueba.iloc[0]

    clasif_abdominal = "Sin clasificar"

    if ultimo_peso is not None:
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "IMC",
            "Valor": round(float(ultimo_peso.get("imc")), 2) if pd.notna(ultimo_peso.get("imc")) else "-",
            "Percentil": "-",
            "Clasificación": clasificar_imc(float(ultimo_peso.get("imc")))[0] if pd.notna(ultimo_peso.get("imc")) else "-"
        })
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Índice cintura-cadera",
            "Valor": round(float(ultimo_peso.get("icc")), 2) if pd.notna(ultimo_peso.get("icc")) else "-",
            "Percentil": "-",
            "Clasificación": clasificacion_icc(sexo, ultimo_peso.get("icc")) if pd.notna(ultimo_peso.get("icc")) else "-"
        })
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Índice cintura-altura",
            "Valor": round(float(ultimo_peso.get("ica")), 2) if pd.notna(ultimo_peso.get("ica")) else "-",
            "Percentil": "-",
            "Clasificación": clasificacion_ica(ultimo_peso.get("ica")) if pd.notna(ultimo_peso.get("ica")) else "-"
        })
        clasif_abdominal = clasificacion_obesidad_abdominal(sexo, ultimo_peso.get("icc"), ultimo_peso.get("ica"))
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Obesidad abdominal",
            "Valor": "ICC + ICA",
            "Percentil": "-",
            "Clasificación": clasif_abdominal
        })

    if ultimo_inbody is not None:
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Grasa corporal",
            "Valor": f"{round(float(ultimo_inbody.get('grasa_corporal_pct')), 1)} %" if pd.notna(ultimo_inbody.get("grasa_corporal_pct")) else "-",
            "Percentil": "-",
            "Clasificación": str(ultimo_inbody.get("clasif_grasa", "-"))
        })
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Músculo relativo",
            "Valor": f"{round(float(ultimo_inbody.get('musculo_rel_pct')), 1)} %" if pd.notna(ultimo_inbody.get("musculo_rel_pct")) else "-",
            "Percentil": "-",
            "Clasificación": str(ultimo_inbody.get("clasif_musculo", "-"))
        })
        filas_resumen.append({
            "Área": "Corporal",
            "Variable": "Grasa visceral",
            "Valor": round(float(ultimo_inbody.get("grasa_visceral")), 1) if pd.notna(ultimo_inbody.get("grasa_visceral")) else "-",
            "Percentil": "-",
            "Clasificación": str(ultimo_inbody.get("clasif_visceral", "-"))
        })

    for prueba, etiqueta_valor in {
        "Caminata 6 minutos": "m",
        "Prensión manual": "kg",
        "Levantarse de la silla": "rep"
    }.items():
        row = ultimos_funcionales.get(prueba)
        if row is not None:
            valor = row.get("valor_medido")
            percentil = row.get("percentil")
            clasificacion = row.get("clasificacion", "-")

            valor_fmt = "-"
            if pd.notna(valor):
                if etiqueta_valor == "rep":
                    valor_fmt = f"{int(round(float(valor)))} {etiqueta_valor}"
                else:
                    valor_fmt = f"{round(float(valor), 1)} {etiqueta_valor}"

            filas_resumen.append({
                "Área": "Funcional",
                "Variable": prueba,
                "Valor": valor_fmt,
                "Percentil": f"P{round(float(percentil), 1)}" if pd.notna(percentil) else "-",
                "Clasificación": str(clasificacion)
            })

    df_resumen = pd.DataFrame(filas_resumen)

    # Normalizar columnas mixtas para evitar errores de PyArrow/Streamlit
    # cuando una misma columna contiene números y textos (por ejemplo "ICC + ICA").
    if not df_resumen.empty:
        for col in ["Área", "Variable", "Valor", "Percentil", "Clasificación"]:
            if col in df_resumen.columns:
                df_resumen[col] = df_resumen[col].astype(str)

    percentiles_validos = []
    clasificaciones_funcionales = []
    percentiles_funcionales = {
        "Caminata 6 minutos": None,
        "Prensión manual": None,
        "Levantarse de la silla": None
    }

    for prueba, row in ultimos_funcionales.items():
        if pd.notna(row.get("percentil")):
            percentil_valor = float(row.get("percentil"))
            percentiles_validos.append(percentil_valor)
            percentiles_funcionales[prueba] = round(percentil_valor, 1)
        if pd.notna(row.get("clasificacion")):
            clasificaciones_funcionales.append(str(row.get("clasificacion")))

    peor_percentil = min(percentiles_validos) if percentiles_validos else None
    promedio_percentil = round(sum(percentiles_validos) / len(percentiles_validos), 1) if percentiles_validos else None

    cant_muy_bajo = sum(1 for x in percentiles_validos if x < 10)
    cant_bajo = sum(1 for x in percentiles_validos if 10 <= x < 25)

    estado_corporal = str(ultimo_inbody.get("diagnostico_corporal")) if ultimo_inbody is not None and pd.notna(ultimo_inbody.get("diagnostico_corporal")) else "Sin datos"
    recomendacion_corporal = str(ultimo_inbody.get("sugerencia_corporal")) if ultimo_inbody is not None and pd.notna(ultimo_inbody.get("sugerencia_corporal")) else ""

    if not filas_resumen:
        estado_global = "Sin datos suficientes"
    elif clasif_abdominal in ["Obesidad abdominal / riesgo alto", "Obesidad abdominal / riesgo aumentado"] and (cant_muy_bajo >= 1 or cant_bajo >= 2):
        estado_global = "Riesgo combinado"
    elif estado_corporal in ["Riesgo cardiometabólico", "Riesgo cardiometabólico moderado"] and (cant_muy_bajo >= 1 or cant_bajo >= 2):
        estado_global = "Riesgo combinado"
    elif clasif_abdominal in ["Obesidad abdominal / riesgo alto", "Obesidad abdominal / riesgo aumentado", "Riesgo abdominal aumentado"]:
        estado_global = "Riesgo cardiometabólico"
    elif estado_corporal in ["Riesgo cardiometabólico", "Riesgo cardiometabólico moderado", "Obesidad"]:
        estado_global = "Riesgo cardiometabólico"
    elif cant_muy_bajo >= 2 or (cant_muy_bajo >= 1 and cant_bajo >= 1):
        estado_global = "Riesgo funcional alto"
    elif cant_muy_bajo >= 1 or cant_bajo >= 2:
        estado_global = "Riesgo funcional moderado"
    elif cant_bajo == 1 or estado_corporal in ["Sobrepeso", "Riesgo sarcopénico", "Bajo peso"]:
        estado_global = "Riesgo funcional leve"
    else:
        estado_global = "Perfil conservado"

    partes_comentario = [f"Paciente {nombre}."]

    resumen_funcional = []
    if percentiles_funcionales.get("Caminata 6 minutos") is not None:
        resumen_funcional.append(f"Caminata 6 minutos: P{percentiles_funcionales['Caminata 6 minutos']}")
    if percentiles_funcionales.get("Prensión manual") is not None:
        resumen_funcional.append(f"Prensión manual: P{percentiles_funcionales['Prensión manual']}")
    if percentiles_funcionales.get("Levantarse de la silla") is not None:
        resumen_funcional.append(f"Levantarse de la silla: P{percentiles_funcionales['Levantarse de la silla']}")

    if resumen_funcional:
        partes_comentario.append("Percentiles funcionales recientes: " + "; ".join(resumen_funcional) + ".")

    if estado_corporal != "Sin datos":
        partes_comentario.append(f"Estado corporal actual: {estado_corporal}.")
    if clasif_abdominal != "Sin clasificar":
        partes_comentario.append(f"Clasificación abdominal: {clasif_abdominal}.")
    if cant_muy_bajo >= 1:
        partes_comentario.append("Hay al menos una prueba funcional en rango muy bajo.")
    elif cant_bajo >= 1:
        partes_comentario.append("Hay pruebas funcionales por debajo del rango esperado.")
    else:
        if percentiles_validos:
            partes_comentario.append("Las pruebas funcionales recientes no muestran descensos relevantes.")
    comentario_unificado = " ".join(partes_comentario).strip()

    recomendaciones = []
    if estado_global in ["Riesgo funcional alto", "Riesgo funcional moderado", "Riesgo combinado"]:
        recomendaciones.append("Priorizar entrenamiento de fuerza y capacidad funcional.")
    if estado_global in ["Riesgo cardiometabólico", "Riesgo combinado"] or estado_corporal in ["Obesidad", "Sobrepeso", "Riesgo cardiometabólico", "Riesgo cardiometabólico moderado"] or clasif_abdominal in ["Obesidad abdominal / riesgo alto", "Obesidad abdominal / riesgo aumentado", "Riesgo abdominal aumentado"]:
        recomendaciones.append("Controlar adiposidad abdominal y riesgo cardiometabólico.")
    if peor_percentil is not None:
        if peor_percentil < 10:
            recomendaciones.append("Repetir evaluación funcional en 30 días.")
        elif peor_percentil < 25:
            recomendaciones.append("Repetir evaluación funcional en 45-60 días.")
    if recomendacion_corporal:
        recomendaciones.append(recomendacion_corporal)

    recomendaciones = list(dict.fromkeys([r for r in recomendaciones if r]))
    recomendacion_final = " ".join(recomendaciones) if recomendaciones else "Mantener seguimiento periódico y repetir controles según evolución."

    return {
        "estado_global": estado_global,
        "estado_corporal": estado_corporal,
        "peor_percentil": peor_percentil,
        "promedio_percentil": promedio_percentil,
        "percentiles_funcionales": percentiles_funcionales,
        "comentario_unificado": comentario_unificado,
        "recomendacion_final": recomendacion_final,
        "tabla_resumen": df_resumen
    }
