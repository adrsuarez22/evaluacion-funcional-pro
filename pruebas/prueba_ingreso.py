"""Prueba del ingreso por usuario con un Supabase simulado (sin red, sin datos reales).

Corre: python pruebas/prueba_ingreso.py  (con streamlit y supabase instalados). Recorre clave equivocada, alta del
código del celular, código equivocado, ingreso, ficha, registro de accesos, segunda entrada, demo y renovación del token.
"""
import base64, json, os, sys, time, types
os.environ.update(SUPABASE_URL="https://ejemplo.supabase.co", SUPABASE_KEY="clave-publica", INGRESO_USUARIOS="1",
                  APP_PASSWORD="no-se-usa", DEMO_PASSWORD="demo123", CODIGO_CELULAR="1")
import pathlib
import supabase as sb
APP = pathlib.Path(__file__).resolve().parent.parent / "app.py"
from streamlit.testing.v1 import AppTest

def jwt(exp, aal="aal2"):
    f = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f({"alg": "none"}) + "." + f({"exp": exp, "aal": aal, "sub": "u1"}) + ".x"

ESTADO = {"factor_verificado": False, "insertados": [], "auth_tokens": [], "refrescos": 0}
O = lambda **k: types.SimpleNamespace(**k)
PACIENTES = [{"id": 1, "nombre": "Paciente Prueba", "sexo": "mujer", "fecha_nacimiento": "1970-05-01", "talla_m": 1.6}]

class Consulta:
    def __init__(s, tabla): s.tabla, s.op, s.fila = tabla, "select", None
    def select(s, *a, **k): return s
    def eq(s, *a, **k): return s
    def order(s, *a, **k): return s
    def ilike(s, *a, **k): return s
    def limit(s, *a, **k): return s
    def insert(s, fila): s.op, s.fila = "insert", fila; return s
    def delete(s): s.op = "delete"; return s
    def execute(s):
        if s.op == "insert":
            ESTADO["insertados"].append((s.tabla, s.fila)); return O(data=[dict(s.fila, id=99)])
        return O(data=PACIENTES if s.tabla == "pacientes" else [])

class MFA:
    def list_factors(s):
        f = O(id="f1", factor_type="totp", status="verified")
        return O(totp=[f] if ESTADO["factor_verificado"] else [], all=[f] if ESTADO["factor_verificado"] else [])
    def enroll(s, p): return O(id="f1", totp=O(qr_code="data:image/svg+xml;utf-8,<svg xmlns='http://www.w3.org/2000/svg'/>", secret="SECRETO"))
    def unenroll(s, p): pass
    def challenge_and_verify(s, p):
        if p["code"] != "123456": raise Exception("código inválido")
        ESTADO["factor_verificado"] = True

class Auth:
    def __init__(s): s.mfa = MFA(); s.logueado = False
    def sign_in_with_password(s, c):
        if c["password"] == "clave-rota": raise Exception("Invalid API key")
        if c["password"] != "clave-buena": raise Exception("Invalid login credentials")
        s.logueado = True
    def get_session(s): return O(access_token=jwt(int(time.time()) + 3600), refresh_token="r1", user=O(id="u1", email="profesional@ejemplo.com"))
    def refresh_session(s, r): ESTADO["refrescos"] += 1; return O(session=s.get_session())
    def sign_out(s, *a): pass
    def update_user(s, d):
        if not s.logueado: raise Exception("sin sesión")
        ESTADO["clave_nueva"] = d["password"]

class Postgrest:
    def auth(s, token): ESTADO["auth_tokens"].append(token)

class Cliente:
    def __init__(s, *a, **k): s.auth, s.postgrest = Auth(), Postgrest()
    def table(s, t): return Consulta(t)

sb.create_client = lambda *a, **k: Cliente()

at = AppTest.from_file(str(APP), default_timeout=90).run()
assert not at.exception, at.exception
ti = {t.label: t for t in at.text_input}
ti["Correo"].input("profesional@ejemplo.com"); ti["Contraseña"].input("clave-mala")
[b for b in at.button if b.label == "Ingresar"][0].click(); at.run()
print("clave mala →", [e.value for e in at.error])
ti = {t.label: t for t in at.text_input}
ti["Contraseña"].input("clave-buena"); [b for b in at.button if b.label == "Ingresar"][0].click(); at.run()
print("paso alta (QR):", any("Activá el código" in m.value for m in at.markdown))
cod = [t for t in at.text_input if t.label.startswith("Código")][0]
cod.input("000000"); [b for b in at.button if b.label == "Confirmar"][0].click(); at.run()
print("código malo →", [e.value for e in at.error])
cod = [t for t in at.text_input if t.label.startswith("Código")][0]
cod.input("123 456"); [b for b in at.button if b.label == "Confirmar"][0].click(); at.run()
assert not at.exception, at.exception
print("adentro, ficha:", any("Paciente Prueba" in m.value for m in at.markdown))
print("token puesto en las consultas:", bool(ESTADO["auth_tokens"]))
print("registro:", [f["accion"] for t, f in ESTADO["insertados"] if t == "registro_accesos"])
print("sesión:", {k: (v[:12] + "…" if isinstance(v, str) and len(v) > 12 else v) for k, v in at.session_state["auth"].items()})

# segunda vez: ya tiene el código → pide solo el código
ESTADO["insertados"].clear()
at2 = AppTest.from_file(str(APP), default_timeout=90).run()
ti = {t.label: t for t in at2.text_input}
ti["Correo"].input("profesional@ejemplo.com"); ti["Contraseña"].input("clave-buena")
[b for b in at2.button if b.label == "Ingresar"][0].click(); at2.run()
print("segunda vez pide código sin QR:", not any("Activá el código" in m.value for m in at2.markdown),
      any("Código del celular" in m.value for m in at2.markdown))
cod = [t for t in at2.text_input if t.label.startswith("Código")][0]; cod.input("123456")
[b for b in at2.button if b.label == "Confirmar"][0].click(); at2.run()
print("adentro 2:", any("Paciente Prueba" in m.value for m in at2.markdown), "excepciones:", len(at2.exception))
# demo desde el ingreso
at3 = AppTest.from_file(str(APP), default_timeout=90).run()
d = [t for t in at3.text_input if t.label == "Contraseña de la demo"][0]; d.input("demo123")
[b for b in at3.button if b.label == "Entrar a la demo"][0].click(); at3.run()
print("demo:", any("Modo demo" in w.value for w in at3.warning), "excepciones:", len(at3.exception))
# token vencido → se renueva solo y sigue adentro
at2.session_state["auth"] = dict(at2.session_state["auth"], access=jwt(int(time.time()) - 10))
antes = ESTADO["refrescos"]; at2.run()
print("renovó el token:", ESTADO["refrescos"] == antes + 1, "sigue adentro:", any("Paciente Prueba" in m.value for m in at2.markdown))

# sin código del celular (como entra Cristina): correo y contraseña y adentro
os.environ["CODIGO_CELULAR"] = "0"; ESTADO["factor_verificado"] = False; ESTADO["insertados"].clear()
at4 = AppTest.from_file(str(APP), default_timeout=90).run()
ti = {t.label: t for t in at4.text_input}
ti["Correo"].input("profesional@ejemplo.com"); ti["Contraseña"].input("clave-buena")
[b for b in at4.button if b.label == "Ingresar"][0].click(); at4.run()
print("sin código: adentro directo:", any("Paciente Prueba" in m.value for m in at4.markdown),
      "sin QR:", not any("Activá el código" in m.value for m in at4.markdown), "excepciones:", len(at4.exception),
      "registro:", [f["accion"] for t, f in ESTADO["insertados"] if t == "registro_accesos"])

# error que no es la contraseña: muestra la causa y no descuenta intentos
os.environ["CODIGO_CELULAR"] = "0"
at5 = AppTest.from_file(str(APP), default_timeout=90).run()
ti = {t.label: t for t in at5.text_input}
ti["Correo"].input("otro@ejemplo.com"); ti["Contraseña"].input("clave-rota")
[b for b in at5.button if b.label == "Ingresar"][0].click(); at5.run()
print("clave de Supabase mal →", [e.value for e in at5.error])

# cambiar contraseña (menú «Más»): actual equivocada, no coinciden, y bien
def cambiar(at, actual, nueva, repetida):
    ti = {t.label: t for t in at.text_input}
    ti["Contraseña actual"].input(actual); ti["Nueva (mínimo 10 caracteres)"].input(nueva); ti["Repetir la nueva"].input(repetida)
    [b for b in at.button if b.label == "Cambiar contraseña"][0].click(); at.run()
    return [e.value for e in at.error], [x.value for x in at.success]
print("cambiar, actual mal →", cambiar(at4, "otra-cosa", "nueva-clave-123", "nueva-clave-123"))
print("cambiar, no coinciden →", cambiar(at4, "clave-buena", "nueva-clave-123", "nueva-clave-124"))
ESTADO["insertados"].clear()
print("cambiar, bien →", cambiar(at4, "clave-buena", "nueva-clave-123", "nueva-clave-123"),
      "quedó:", ESTADO.get("clave_nueva") == "nueva-clave-123", "excepciones:", len(at4.exception),
      "registro:", [f["accion"] for t, f in ESTADO["insertados"] if t == "registro_accesos"])
