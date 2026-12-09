"""Pruebas de los cálculos clínicos (calculos.py): tablas normativas contra los CSV de las fuentes, percentiles,
grupos de edad, IMC, ICC, ICA, composición corporal y edad. Sin Streamlit ni base.

Corre: python pruebas/prueba_calculos.py  (con pandas instalado). Termina con «OK: N controles» o con el primer error.
"""
import csv
import pathlib
import sys
from datetime import date, timedelta

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import calculos as c  # noqa: E402

CONTROLES = 0


def igual(obtenido, esperado, que):
    global CONTROLES
    CONTROLES += 1
    if isinstance(esperado, float) and obtenido is not None:
        ok = abs(obtenido - esperado) < 1e-6
    else:
        ok = obtenido == esperado
    if not ok:
        raise AssertionError(f"{que}: dio {obtenido!r}, se esperaba {esperado!r}")


def filas(nombre):
    with open(RAIZ / nombre, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v):
    v = float(v)
    return int(v) if v.is_integer() else v


# --- Tablas normativas = CSV de las fuentes (controla que no haya un número mal copiado) ---
n = 0
for r in filas("caminata_6min_long.csv"):
    igual(c.TABLA_CAMINATA_6M[int(r["altura_cm"])][int(r["edad_anios"])][num(r["percentil"])], num(r["distancia_m"]),
          f"caminata {r['altura_cm']} cm {r['edad_anios']} años P{r['percentil']}")
    n += 1
igual(n, sum(len(p) for e in c.TABLA_CAMINATA_6M.values() for p in e.values()), "caminata: misma cantidad que el CSV")

n = 0
for r in filas("prension_manual_long.csv"):
    igual(c.TABLA_PRENSION[r["sexo"]][r["edad_rango"]][num(r["percentil"])], num(r["fuerza_kg"]),
          f"prensión {r['sexo']} {r['edad_rango']} P{r['percentil']}")
    n += 1
igual(n, sum(len(p) for s in c.TABLA_PRENSION.values() for p in s.values()), "prensión: misma cantidad que el CSV")

GRUPO_SILLA = {">84": "+84"}
n = 0
for r in filas("silla_long.csv"):
    grupo = GRUPO_SILLA.get(r["edad_rango"], r["edad_rango"])
    igual(c.TABLA_SILLA[r["sexo"]][grupo][num(r["percentil"])], num(r["valor_repeticiones"]),
          f"silla {r['sexo']} {r['edad_rango']} P{r['percentil']}")
    n += 1
igual(n, sum(len(p) for s in c.TABLA_SILLA.values() for p in s.values()), "silla: misma cantidad que el CSV")


def tablas_hoja():
    for e in c.TABLA_CAMINATA_6M.values():
        yield from e.items()
    for t in (c.TABLA_PRENSION, c.TABLA_SILLA):
        for s in t.values():
            yield from s.items()


# A más percentil, valor igual o mayor (si no, la interpolación da cualquier cosa)
for grupo, tabla in tablas_hoja():
    valores = [v for _, v in sorted(tabla.items())]
    igual(valores == sorted(valores), True, f"tabla {grupo} ordenada")

# --- Interpolación ---
t = {10: 100, 50: 200, 90: 300}
igual(c.interpolar_percentil(150, t), 30.0, "interpolación a mitad de camino")
igual(c.interpolar_percentil(200, t), 50.0, "interpolación justo en un punto")
igual(c.interpolar_percentil(50, t), 10.0, "por debajo de la tabla = primer percentil")
igual(c.interpolar_percentil(999, t), 90.0, "por encima de la tabla = último percentil")

# --- Caminata de 6 minutos ---
p, clas, p50, *_ = c.calcular_resultado("Caminata 6 minutos", "Mujer", 60, 160, 552)
igual((p, clas, p50), (50.0, "Normal", "552 m"), "caminata 160 cm 60 años 552 m")
p, clas, *_ = c.calcular_resultado("Caminata 6 minutos", "Mujer", 62, 158, 508)
igual((p, clas), (25.0, "Ligeramente bajo"), "caminata redondea a 160 cm y 60 años")
igual(c.calcular_resultado("Caminata 6 minutos", "Mujer", 85, 160, 400)[0], None, "caminata 85 años fuera de tabla")
igual(c.calcular_resultado("Caminata 6 minutos", "Mujer", 60, None, 400)[4],
      "Altura fuera del rango validado por la tabla", "caminata sin altura")
igual(c.calcular_resultado("Caminata 6 minutos", "Mujer", 60, 160, 0)[0], None, "caminata 0 m")
igual(c.obtener_altura_referencia_caminata(1.64), 160, "altura 164 cm → 160")
igual(c.obtener_altura_referencia_caminata(1.66), 170, "altura 166 cm → 170")
igual(c.obtener_altura_referencia_caminata(1.40), None, "altura 140 cm fuera de tabla")
igual(c.obtener_altura_referencia_caminata(None), None, "sin altura")

# --- Prensión manual ---
p, clas, p50, _, grupo = c.calcular_resultado("Prensión manual", "Hombre", 67, None, 40.1)
igual((p, clas, p50, grupo), (50.0, "Normal", "40.1 kg", "Grupo etario: 65-69"), "prensión hombre 67 años 40,1 kg")
igual(c.calcular_resultado("Prensión manual", "Mujer", 22, None, 19.7)[:2], (5.0, "Muy bajo"), "prensión mujer 22 años")
igual(c.calcular_resultado("Prensión manual", "Mujer", 19, None, 25)[0], None, "prensión 19 años fuera de tabla")
for edad, grupo in [(20, "20-24"), (24, "20-24"), (25, "25-29"), (99, "95-99"), (100, "+100"), (105, "+100")]:
    igual(c.grupo_edad_prension(edad), grupo, f"grupo de prensión {edad} años")

# --- Levantarse de la silla ---
p, clas, p50, _, grupo = c.calcular_resultado("Levantarse de la silla", "Mujer", 70, None, 14)
igual((p, clas, p50, grupo), (50.0, "Normal", "14 rep", "Grupo etario: 70-74"), "silla mujer 70 años 14 rep")
igual(c.calcular_resultado("Levantarse de la silla", "Mujer", 60, None, 14)[0], None, "silla menos de 65 años")
for edad, grupo in [(64, None), (65, "65-69"), (69, "65-69"), (84, "80-84"), (85, "+84"), (95, "+84")]:
    igual(c.grupo_edad_silla(edad), grupo, f"grupo de silla {edad} años")

# --- Clasificación del percentil ---
for pct, clas in [(None, "Sin clasificar"), (9.9, "Muy bajo"), (10, "Bajo"), (25, "Ligeramente bajo"), (50, "Normal"),
                  (75, "Bueno"), (90, "Muy bueno"), (100, "Muy bueno")]:
    igual(c.clasificar_percentil(pct), clas, f"percentil {pct}")
igual(c.rango_percentilar(2), "Menor a P3", "rango P2")
igual(c.rango_percentilar(50), "Entre P50 y P75", "rango P50")
igual(c.rango_percentilar(97), "Mayor a P97", "rango P97")

# --- IMC, ICC, ICA ---
for imc, clas in [(18.4, "Bajo peso"), (18.5, "Normal"), (24.9, "Normal"), (25, "Sobrepeso"), (30, "Obesidad")]:
    igual(c.clasificar_imc(imc)[0], clas, f"IMC {imc}")
igual(c.calcular_icc(80, 100), 0.8, "ICC 80/100")
igual(c.calcular_icc(0, 100), None, "ICC con cintura 0")
igual(c.calcular_icc(None, 100), None, "ICC sin cintura")
igual(c.calcular_ica(80, 1.6), 0.5, "ICA 80 cm / 1,60 m")
igual(c.calcular_ica(80, None), None, "ICA sin talla")
igual(c.clasificacion_icc("mujer", 0.85), "Riesgo no aumentado", "ICC mujer 0,85")
igual(c.clasificacion_icc("Mujer", 0.86), "Riesgo aumentado", "ICC mujer 0,86 (con mayúscula)")
igual(c.clasificacion_icc("hombre", 0.90), "Riesgo no aumentado", "ICC hombre 0,90")
igual(c.clasificacion_icc("hombre", 0.91), "Riesgo aumentado", "ICC hombre 0,91")
igual(c.clasificacion_ica(0.49), "Riesgo bajo", "ICA 0,49")
igual(c.clasificacion_ica(0.5), "Riesgo cardiometabólico aumentado", "ICA 0,50")
igual(c.clasificacion_ica(0.6), "Riesgo alto", "ICA 0,60")
igual(c.clasificacion_obesidad_abdominal("mujer", 0.9, 0.55), "Obesidad abdominal / riesgo aumentado", "abdominal")
igual(c.clasificacion_obesidad_abdominal("mujer", 0.8, 0.45), "Riesgo abdominal no aumentado", "abdominal sin riesgo")
igual(c.clasificacion_obesidad_abdominal("mujer", None, None), "Sin clasificar", "abdominal sin datos")

# --- Composición corporal ---
igual(c.calcular_masa_muscular_relativa_pct(60, 15), 25.0, "músculo relativo 15/60")
igual(c.calcular_masa_muscular_relativa_pct(0, 15), None, "músculo relativo con peso 0")
perfil = c.evaluar_perfil_morfofuncional("mujer", 60, 1.60, 25, 12, 50, 5)
igual((perfil["imc"], perfil["clasif_imc"], perfil["clasif_musculo"], perfil["estado"]),
      (23.44, "Normal", "Bajo", "Riesgo sarcopénico"), "perfil con músculo bajo")
igual(c.evaluar_perfil_morfofuncional("mujer", 60, 1.60, 25, 18, 50, 16)["estado"], "Riesgo cardiometabólico",
      "perfil con grasa visceral muy alta")
igual(c.evaluar_perfil_morfofuncional("hombre", 95, 1.75, 30, 35, 50, 8)["estado"], "Obesidad", "perfil con obesidad")

# --- Edad ---
hoy = date.today()
if (hoy.month, hoy.day) != (2, 29):
    igual(c.calcular_edad_desde_fecha(date(hoy.year - 40, hoy.month, hoy.day)), 40, "cumple 40 hoy")
    manana = hoy + timedelta(days=1)
    if (manana.month, manana.day) != (2, 29):
        igual(c.calcular_edad_desde_fecha(date(manana.year - 40, manana.month, manana.day)), 39, "cumple 40 mañana")
igual(c.calcular_edad_desde_fecha("1970-05-01"), hoy.year - 1970 - ((hoy.month, hoy.day) < (5, 1)), "edad desde texto")
igual(c.calcular_edad_desde_fecha(None), 0, "sin fecha de nacimiento")
igual(c.normalizar_sexo("Femenino"), "mujer", "sexo Femenino")
igual(c.normalizar_sexo("M"), "hombre", "sexo M")

print(f"OK: {CONTROLES} controles")
