"""Pruebas de los controles al cargar (validaciones.py): qué frena el guardado (errores) y qué pide confirmar (avisos).

Corre: python pruebas/prueba_validaciones.py. Termina con «OK: N controles» o con el primer error.
"""
import pathlib
import sys
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import validaciones as v  # noqa: E402

HOY = date(2026, 12, 9)
CONTROLES = 0


def resultado(r, errores, avisos, que):
    global CONTROLES
    CONTROLES += 1
    e, a = r
    if (len(e), len(a)) != (errores, avisos):
        raise AssertionError(f"{que}: dio errores={e} avisos={a}; se esperaban {errores} errores y {avisos} avisos")


# Paciente
resultado(v.validar_paciente("Ana", date(1960, 3, 1), 1.62, HOY), 0, 0, "paciente normal")
resultado(v.validar_paciente(" ", date(1960, 3, 1), 1.62, HOY), 1, 0, "paciente sin nombre")
resultado(v.validar_paciente("Ana", date(2027, 1, 1), 1.62, HOY), 1, 0, "nacimiento en el futuro")
resultado(v.validar_paciente("Ana", date(1960, 3, 1), 0, HOY), 1, 0, "talla 0")
resultado(v.validar_paciente("Ana", date(1960, 3, 1), 2.50, HOY), 0, 1, "talla 2,50 m")
resultado(v.validar_paciente("Ana", date(2015, 3, 1), 1.40, HOY), 0, 1, "menor de edad")

# Peso
resultado(v.validar_peso(HOY, 70, 1.70, 85, 100, hoy=HOY), 0, 0, "peso normal")
resultado(v.validar_peso(date(2026, 12, 10), 70, 1.70, hoy=HOY), 1, 0, "peso con fecha futura")
resultado(v.validar_peso(HOY, 0, 1.70, hoy=HOY), 1, 0, "peso 0")
resultado(v.validar_peso(HOY, 700, 1.70, hoy=HOY), 0, 1, "peso 700 (tipeo)")
resultado(v.validar_peso(HOY, 70, 1.70, 100, 85, hoy=HOY), 0, 0, "cintura/cadera 1,18 todavía posible")
resultado(v.validar_peso(HOY, 70, 1.70, 60, 120, hoy=HOY), 0, 1, "cintura/cadera 0,5")
resultado(v.validar_peso(HOY, 70, 1.70, 850, 100, hoy=HOY), 0, 2, "cintura 850 (tipeo)")
resultado(v.validar_peso(HOY, 70, 1.70, peso_anterior=(date(2026, 12, 1), 80), hoy=HOY), 0, 1, "bajó 10 kg en 8 días")
resultado(v.validar_peso(HOY, 78, 1.70, peso_anterior=(date(2026, 12, 1), 80), hoy=HOY), 0, 0, "bajó 2 kg")
resultado(v.validar_peso(HOY, 70, 1.70, peso_anterior=(date(2026, 6, 1), 80), hoy=HOY), 0, 0, "bajó 10 kg en 6 meses")
resultado(v.validar_peso(HOY, 70, 1.10, hoy=HOY), 0, 1, "IMC 58 por talla mal cargada")

# Pruebas funcionales
resultado(v.validar_prueba("Caminata 6 minutos", 450, HOY, HOY), 0, 0, "caminata 450 m")
resultado(v.validar_prueba("Caminata 6 minutos", 4500, HOY, HOY), 0, 1, "caminata 4500 m")
resultado(v.validar_prueba("Prensión manual", 0, HOY, HOY), 1, 0, "prensión 0")
resultado(v.validar_prueba("Prensión manual", 95, HOY, HOY), 0, 1, "prensión 95 kg")
resultado(v.validar_prueba("Levantarse de la silla", 12, date(2027, 1, 1), HOY), 1, 0, "silla con fecha futura")

# Composición corporal
resultado(v.validar_inbody(HOY, 70, 30, 28, 50, 8, 1400, HOY), 0, 0, "estudio normal")
resultado(v.validar_inbody(HOY, 70, 30, 75, 50, 8, 1400, HOY), 1, 0, "músculo mayor que el peso")
resultado(v.validar_inbody(HOY, 70, 60, 28, 50, 8, 1400, HOY), 1, 0, "grasa + agua > 100")
resultado(v.validar_inbody(HOY, 0, 30, 0, 50, 8, 1400, HOY), 1, 0, "sin peso")
resultado(v.validar_inbody(HOY, 70, 0, 0, 0, 0, 0, HOY), 0, 1, "solo el peso")
resultado(v.validar_inbody(HOY, 70, 30, 28, 50, 25, 9000, HOY), 0, 2, "visceral 25 y metabolismo 9000")

# Medicación
resultado(v.validar_medicacion(HOY, "Metformina", 850, "mg", HOY), 0, 0, "medicación normal")
resultado(v.validar_medicacion(HOY, "", 850, "mg", HOY), 1, 0, "sin droga")
resultado(v.validar_medicacion(HOY, "Metformina", 850, "", HOY), 0, 1, "sin unidad")
resultado(v.validar_medicacion(HOY, "Metformina", 0, "mg", HOY), 0, 1, "dosis 0")

print(f"OK: {CONTROLES} controles")
