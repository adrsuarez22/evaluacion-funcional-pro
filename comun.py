"""Piezas comunes de la app: configuración (secreto), conexión a Supabase (cliente de cada vuelta, por hilo), hora de quien usa la app, modo demo y usuario actual."""
import os
import threading
import streamlit as st
from datetime import datetime
from zoneinfo import ZoneInfo
from supabase import create_client
from supabase.lib.client_options import SyncClientOptions
from pathlib import Path
from functools import wraps


APP_DIR = Path(__file__).resolve().parent


def ahora_usuario():
    """Fecha y hora de donde está quien usa la app (zona horaria de su navegador: Cristina atiende en España y en
    Argentina). Si no se sabe, la del servidor (hora argentina, TZ del Dockerfile)."""
    try:
        zona = st.context.timezone
        if zona:
            return datetime.now(ZoneInfo(zona)).replace(tzinfo=None)
    except Exception:
        pass
    return datetime.now()


def hoy_usuario():
    return ahora_usuario().date()


def secreto(nombre):
    """Una clave de configuración: primero la variable de entorno (Azure Container Apps, secretos de la app) y, si no
    está, `.streamlit/secrets.toml` (Streamlit Community Cloud y la PC). Sin ninguna de las dos, None."""
    valor = os.environ.get(nombre)
    if valor:
        return valor
    try:
        return st.secrets.get(nombre)
    except Exception:  # sin secrets.toml, st.secrets falla al leerse
        return None


# Ingreso por usuario (09/12/2026, etapa 2 de seguridad): cada profesional entra con su correo, su contraseña y el código
# del celular (Supabase Auth, TOTP). La base solo le muestra sus pacientes (RLS, despliegue/supabase_usuarios.sql) y
# cada ficha abierta y cada cambio quedan en registro_accesos. Se prende con la variable INGRESO_USUARIOS=1; sin ella,
# la app sigue con la contraseña compartida.
SUPABASE_URL = secreto("SUPABASE_URL")


SUPABASE_KEY = secreto("SUPABASE_KEY")


INGRESO_USUARIOS = (secreto("INGRESO_USUARIOS") or "0").strip() == "1"


# Código del celular (TOTP): apagado por pedido de Adrián (09/12/2026: «Cristina que no use autenticador»). Con
# CODIGO_CELULAR=1 se pide a todos; la base igual se lo exige a quien ya lo tenga activado (regla de la Parte 2 del SQL).
def pedir_codigo_celular():
    return (secreto("CODIGO_CELULAR") or "0").strip() == "1"


# El cliente de Supabase de cada vuelta de la página (con el token de quien entró, para que la base aplique RLS). Va por
# hilo: cada vuelta de cada sesión corre en su hilo, y un módulo importado es compartido entre todas las sesiones, así
# que una variable común mezclaría los usuarios.
_hilo = threading.local()


def usar_cliente(c):
    _hilo.cliente = c


def cliente():
    return _hilo.cliente


def _nuevo_cliente():
    # Sin hilos de renovación ni sesión guardada en el cliente: la sesión vive en st.session_state de cada pestaña.
    return create_client(SUPABASE_URL, SUPABASE_KEY,
                         options=SyncClientOptions(auto_refresh_token=False, persist_session=False))


def usuario_actual_id():
    return (st.session_state.get("auth") or {}).get("usuario_id")


def es_modo_demo():
    return st.session_state.get("modo_demo", False)


class ModoDemoError(Exception):
    pass


def bloquear_en_demo(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if es_modo_demo():
            raise ModoDemoError(
                "Modo demo: la app es de solo lectura, no se guardan cambios."
            )
        return func(*args, **kwargs)
    return wrapper
