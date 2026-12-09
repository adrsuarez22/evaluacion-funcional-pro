"""Supabase simulado para las pruebas (sin red, sin datos reales): ingreso con contraseña «clave-buena», código del
celular 123456, tablas en memoria en DB. Importarlo antes de AppTest (reemplaza supabase.create_client)."""
import base64, json, time, types
import supabase as sb

def jwt(exp, aal="aal2"):
    f = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f({"alg": "none"}) + "." + f({"exp": exp, "aal": aal, "sub": "u1"}) + ".x"

ESTADO = {"factor_verificado": False, "insertados": [], "actualizados": [], "borrados": [], "auth_tokens": [], "refrescos": 0}
O = lambda **k: types.SimpleNamespace(**k)
PACIENTES = [{"id": 1, "nombre": "Paciente Prueba", "sexo": "mujer", "fecha_nacimiento": "1970-05-01", "talla_m": 1.6}]
DB = {"pacientes": PACIENTES}

class Consulta:
    """Tablas en memoria (DB) con select / insert / update / delete y filtros eq."""
    def __init__(s, tabla): s.tabla, s.op, s.fila, s.filtros = tabla, "select", None, []
    def select(s, *a, **k): return s
    def eq(s, col, val): s.filtros.append((col, val)); return s
    def order(s, *a, **k): return s
    def ilike(s, *a, **k): return s
    def limit(s, *a, **k): return s
    def insert(s, fila): s.op, s.fila = "insert", fila; return s
    def update(s, fila): s.op, s.fila = "update", fila; return s
    def delete(s): s.op = "delete"; return s
    def _coinciden(s):
        return [r for r in DB.setdefault(s.tabla, []) if all(str(r.get(c)) == str(v) for c, v in s.filtros)]
    def execute(s):
        filas = DB.setdefault(s.tabla, [])
        if s.op == "insert":
            ESTADO["insertados"].append((s.tabla, s.fila))
            nueva = dict(s.fila, id=max([r["id"] for r in filas] + [98]) + 1); filas.append(nueva)
            return O(data=[nueva])
        if s.op == "update":
            ESTADO["actualizados"].append((s.tabla, s.fila, list(s.filtros)))
            for r in s._coinciden(): r.update(s.fila)
            return O(data=s._coinciden())
        if s.op == "delete":
            borrar = s._coinciden(); ESTADO["borrados"].append((s.tabla, [r["id"] for r in borrar]))
            DB[s.tabla] = [r for r in filas if r not in borrar]
            return O(data=borrar)
        return O(data=[dict(r) for r in s._coinciden()])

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
