"""Controles al cargar datos (sin Streamlit ni base). Cada función devuelve (errores, avisos):
- errores: datos imposibles; la app no guarda.
- avisos: datos posibles pero poco habituales (probable error de tipeo); la app pide confirmar tocando Guardar de nuevo.
Se prueban con pruebas/prueba_validaciones.py."""
from datetime import date

from calculos import calcular_edad_desde_fecha


def _n(v):
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _fecha_futura(fecha, hoy):
    return fecha is not None and fecha > hoy


def _f1(v):
    return f"{v:.1f}".replace(".", ",")


def validar_paciente(nombre, fecha_nacimiento, talla_m, hoy=None):
    hoy = hoy or date.today()
    errores, avisos = [], []
    talla = _n(talla_m)
    if not str(nombre or "").strip():
        errores.append("Falta el nombre.")
    if fecha_nacimiento is None:
        errores.append("Falta la fecha de nacimiento.")
    elif _fecha_futura(fecha_nacimiento, hoy):
        errores.append("La fecha de nacimiento es posterior a hoy.")
    else:
        edad = calcular_edad_desde_fecha(fecha_nacimiento, al=hoy)
        if edad < 18:
            avisos.append(f"Edad {edad} años: las tablas de referencia son para adultos.")
        elif edad > 105:
            avisos.append(f"Edad {edad} años: revisá la fecha de nacimiento.")
    if talla is None or talla <= 0:
        errores.append("La talla tiene que ser mayor a 0.")
    elif talla < 1.30 or talla > 2.05:
        avisos.append(f"Talla {talla:.2f} m: poco habitual (se carga en metros, por ejemplo 1,65).".replace(".", ",", 1))
    return errores, avisos


def validar_peso(fecha, peso_kg, talla_m, cintura_cm=None, cadera_cm=None, peso_anterior=None, hoy=None):
    """peso_anterior: (fecha, kg) del registro más cercano anterior, para avisar saltos grandes."""
    hoy = hoy or date.today()
    errores, avisos = [], []
    peso, talla, cintura, cadera = _n(peso_kg), _n(talla_m), _n(cintura_cm) or 0, _n(cadera_cm) or 0
    if _fecha_futura(fecha, hoy):
        errores.append("La fecha es posterior a hoy.")
    if talla is None or talla <= 0:
        errores.append("El paciente no tiene una talla válida cargada.")
    if peso is None or peso <= 0:
        errores.append("Falta el peso.")
    elif peso < 30 or peso > 200:
        avisos.append(f"Peso {_f1(peso)} kg: poco habitual.")
    if peso and talla:
        imc = peso / talla ** 2
        if (imc < 15 or imc > 50) and 30 <= peso <= 200:
            avisos.append(f"Da un IMC de {_f1(imc)}: revisá el peso y la talla del paciente.")
    if cintura and (cintura < 50 or cintura > 170):
        avisos.append(f"Cintura {_f1(cintura)} cm: poco habitual.")
    if cadera and (cadera < 60 or cadera > 180):
        avisos.append(f"Cadera {_f1(cadera)} cm: poco habitual.")
    if cintura and cadera and not (0.6 <= cintura / cadera <= 1.3):
        avisos.append(f"Cintura/cadera da {cintura / cadera:.2f}: ¿quedaron invertidas?".replace(".", ","))
    if peso and peso_anterior and peso_anterior[1]:
        f_ant, kg_ant = peso_anterior
        dias = max((fecha - f_ant).days, 1) if fecha and f_ant else 30
        cambio = abs(peso - float(kg_ant)) / float(kg_ant)
        if dias <= 31 and cambio > 0.10:
            avisos.append(f"Cambió {_f1(abs(peso - float(kg_ant)))} kg en {dias} días respecto del "
                          f"{f_ant:%d/%m/%Y} ({_f1(float(kg_ant))} kg).")
    return errores, avisos


# Rango habitual de cada prueba (fuera de esto, probable error de tipeo)
RANGO_PRUEBA = {
    "Caminata 6 minutos": (100, 900, "m"),
    "Prensión manual": (4, 70, "kg"),
    "Levantarse de la silla": (1, 40, "repeticiones"),
}


def validar_prueba(prueba, valor_medido, fecha=None, hoy=None):
    hoy = hoy or date.today()
    errores, avisos = [], []
    valor = _n(valor_medido)
    if _fecha_futura(fecha, hoy):
        errores.append("La fecha es posterior a hoy.")
    if valor is None or valor <= 0:
        errores.append("Ingresá un valor logrado mayor a 0.")
    elif prueba in RANGO_PRUEBA:
        minimo, maximo, unidad = RANGO_PRUEBA[prueba]
        if valor < minimo or valor > maximo:
            avisos.append(f"{prueba}: {_f1(valor).replace(',0', '')} {unidad} es poco habitual "
                          f"(lo esperable va de {minimo} a {maximo}).")
    return errores, avisos


def validar_inbody(fecha, peso_kg, grasa_pct, masa_muscular_kg, agua_pct, grasa_visceral, metabolismo, hoy=None):
    hoy = hoy or date.today()
    errores, avisos = [], []
    peso, grasa, musculo = _n(peso_kg), _n(grasa_pct) or 0, _n(masa_muscular_kg) or 0
    agua, visceral, metab = _n(agua_pct) or 0, _n(grasa_visceral) or 0, _n(metabolismo) or 0
    if _fecha_futura(fecha, hoy):
        errores.append("La fecha es posterior a hoy.")
    if peso is None or peso <= 0:
        errores.append("Falta el peso del estudio.")
    else:
        if musculo >= peso:
            errores.append("La masa muscular no puede ser igual o mayor que el peso.")
        elif musculo and not (0.15 <= musculo / peso <= 0.65):
            avisos.append(f"Masa muscular {_f1(musculo)} kg sobre {_f1(peso)} kg de peso: poco habitual.")
        if peso < 30 or peso > 200:
            avisos.append(f"Peso {_f1(peso)} kg: poco habitual.")
    if grasa and (grasa < 3 or grasa > 60):
        avisos.append(f"Grasa corporal {_f1(grasa)} %: poco habitual.")
    if agua and (agua < 30 or agua > 75):
        avisos.append(f"Agua corporal {_f1(agua)} %: poco habitual.")
    if grasa and agua and grasa + agua > 100:
        errores.append("% de grasa más % de agua suma más de 100.")
    if visceral > 20:
        avisos.append(f"Grasa visceral {_f1(visceral)}: poco habitual (la escala habitual llega a 20).")
    if metab and (metab < 800 or metab > 3500):
        avisos.append(f"Metabolismo basal {metab:.0f} kcal: poco habitual.")
    if not any([grasa, musculo, agua, visceral, metab]):
        avisos.append("Solo cargaste el peso: el diagnóstico corporal va a quedar incompleto.")
    return errores, avisos


def validar_medicacion(fecha, droga, dosis, unidad, hoy=None):
    hoy = hoy or date.today()
    errores, avisos = [], []
    if not str(droga or "").strip():
        errores.append("Falta la droga.")
    if _fecha_futura(fecha, hoy):
        avisos.append("La fecha de cambio es posterior a hoy.")
    d = _n(dosis)
    if not d:
        avisos.append("La dosis quedó en 0.")
    elif not str(unidad or "").strip():
        avisos.append("Falta la unidad de la dosis (mg, ml, comprimidos…).")
    return errores, avisos
