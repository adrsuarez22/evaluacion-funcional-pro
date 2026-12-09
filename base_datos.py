"""Lecturas y escrituras en Supabase (con caché por usuario), datos de la demo y registro de accesos (auditado)."""
import streamlit as st
import pandas as pd
from functools import wraps
import inspect
from demo_data import (
    DEMO_PACIENTES,
    DEMO_PESO,
    DEMO_EVALUACIONES,
    DEMO_INBODY,
    DEMO_MEDICACION,
)
from calculos import (
    calcular_edad_desde_fecha,
    calcular_icc,
    calcular_ica,
    obtener_altura_referencia_caminata,
    calcular_resultado,
)
from comun import (
    INGRESO_USUARIOS,
    bloquear_en_demo,
    cliente,
    es_modo_demo,
    hoy_usuario,
    usuario_actual_id,
)


@st.cache_data(ttl=300)
def _obtener_pacientes_real(usuario_id=None):
    resp = (
        cliente()
        .table("pacientes")
        .select("id,nombre,sexo,fecha_nacimiento,talla_m")
        .order("nombre")
        .execute()
    )
    return resp.data if resp.data else []


def _obtener_paciente_por_nombre_real(nombre, usuario_id=None):
    try:
        nombre_limpio = str(nombre).strip()

        if not nombre_limpio:
            return None

        resp = (
            cliente()
            .table("pacientes")
            .select("id,nombre,sexo,fecha_nacimiento,talla_m")
            .ilike("nombre", nombre_limpio)
            .order("id", desc=True)
            .limit(1)
            .execute()
        )

        if resp.data:
            return resp.data[0]

        return None
    except Exception:
        return None


@st.cache_data(ttl=300)
def _obtener_evaluaciones_real(paciente_id, usuario_id=None):
    resp = (
        cliente()
        .table("evaluaciones")
        .select("*")
        .eq("paciente_id", paciente_id)
        .order("fecha")
        .execute()
    )
    return resp.data if resp.data else []


@st.cache_data(ttl=300)
def _obtener_historial_paciente_real(paciente_id, usuario_id=None):
    respuesta = (
        cliente().table("evaluaciones")
        .select("*")
        .eq("paciente_id", int(paciente_id))
        .order("fecha")
        .execute()
    )
    if respuesta.data:
        return pd.DataFrame(respuesta.data)
    return pd.DataFrame()


@st.cache_data(ttl=300)
def _obtener_historial_peso_real(paciente_id, usuario_id=None):
    respuesta = (
        cliente().table("seguimiento_peso")
        .select("id,paciente_id,fecha,peso_kg,imc,cintura_cm,cadera_cm,icc,ica,created_at")
        .eq("paciente_id", int(paciente_id))
        .order("fecha")
        .execute()
    )

    if respuesta.data:
        return pd.DataFrame(respuesta.data)

    return pd.DataFrame(columns=["fecha", "peso_kg", "imc", "cintura_cm", "cadera_cm", "icc", "ica"])


@st.cache_data(ttl=300)
def _obtener_historial_medicacion_real(paciente_id, usuario_id=None):
    respuesta = (
        cliente().table("medicacion_evolucion")
        .select("*")
        .eq("paciente_id", int(paciente_id))
        .order("fecha_cambio", desc=True)
        .execute()
    )

    if respuesta.data:
        return pd.DataFrame(respuesta.data)

    return pd.DataFrame(columns=[
        "fecha_cambio",
        "droga",
        "dosis",
        "unidad",
        "frecuencia",
        "via_administracion",
        "estado",
        "observaciones"
    ])


@st.cache_data(ttl=300)
def _obtener_historial_inbody_real(paciente_id, usuario_id=None):
    respuesta = (
        cliente().table("inbody_registros")
        .select("*")
        .eq("paciente_id", int(paciente_id))
        .order("fecha", desc=True)
        .execute()
    )

    if respuesta.data:
        return pd.DataFrame(respuesta.data)

    return pd.DataFrame()


def _demo_ficha(paciente_id):
    for p in DEMO_PACIENTES:
        if int(p["id"]) == int(paciente_id):
            return p
    return None


def _demo_id_fila(paciente_id, indice):
    return int(paciente_id) * 100 + indice


def demo_pacientes():
    return [dict(p) for p in DEMO_PACIENTES]


def demo_paciente_por_nombre(nombre):
    objetivo = str(nombre).strip().lower()

    for p in DEMO_PACIENTES:
        if str(p["nombre"]).strip().lower() == objetivo:
            return dict(p)

    return None


def demo_evaluaciones(paciente_id):
    ficha = _demo_ficha(paciente_id)

    if ficha is None:
        return []

    sexo_tabla = "Mujer" if str(ficha["sexo"]).strip().lower() == "mujer" else "Hombre"
    edad = calcular_edad_desde_fecha(ficha["fecha_nacimiento"])
    altura_ref = obtener_altura_referencia_caminata(ficha["talla_m"])

    filas = []

    for i, r in enumerate(DEMO_EVALUACIONES.get(int(paciente_id), []), start=1):
        percentil, clasificacion, _, _, _ = calcular_resultado(
            r["prueba"],
            sexo_tabla,
            edad,
            altura_ref,
            r["valor_medido"]
        )

        filas.append({
            "id": _demo_id_fila(paciente_id, i),
            "paciente_id": int(paciente_id),
            "paciente": ficha["nombre"],
            "sexo": str(ficha["sexo"]).strip().lower(),
            "edad": int(edad),
            "fecha": r["fecha"],
            "prueba": r["prueba"],
            "valor_medido": float(r["valor_medido"]),
            "percentil": round(float(percentil), 1) if percentil is not None else None,
            "clasificacion": clasificacion
        })

    return filas


def demo_historial_paciente(paciente_id):
    filas = demo_evaluaciones(paciente_id)

    if not filas:
        return pd.DataFrame()

    return pd.DataFrame(filas)


def demo_historial_peso(paciente_id):
    columnas = [
        "id", "paciente_id", "fecha", "peso_kg", "imc",
        "cintura_cm", "cadera_cm", "icc", "ica", "created_at"
    ]
    ficha = _demo_ficha(paciente_id)

    if ficha is None:
        return pd.DataFrame(columns=columnas)

    talla_m = float(ficha["talla_m"])
    filas = []

    for i, r in enumerate(DEMO_PESO.get(int(paciente_id), []), start=1):
        peso_kg = float(r["peso_kg"])

        filas.append({
            "id": _demo_id_fila(paciente_id, i),
            "paciente_id": int(paciente_id),
            "fecha": r["fecha"],
            "peso_kg": peso_kg,
            "imc": round(peso_kg / (talla_m ** 2), 2),
            "cintura_cm": float(r["cintura_cm"]),
            "cadera_cm": float(r["cadera_cm"]),
            "icc": calcular_icc(r["cintura_cm"], r["cadera_cm"]),
            "ica": calcular_ica(r["cintura_cm"], talla_m),
            "created_at": f"{r['fecha']}T09:00:00"
        })

    return pd.DataFrame(filas, columns=columnas)


def demo_historial_inbody(paciente_id):
    columnas = [
        "id", "paciente_id", "fecha", "peso_kg", "imc", "grasa_corporal_pct",
        "masa_muscular_kg", "agua_corporal_pct", "grasa_visceral",
        "metabolismo_basal", "observaciones"
    ]
    ficha = _demo_ficha(paciente_id)

    if ficha is None:
        return pd.DataFrame(columns=columnas)

    talla_m = float(ficha["talla_m"])
    filas = []

    for i, r in enumerate(DEMO_INBODY.get(int(paciente_id), []), start=1):
        fila = dict(r)
        peso_kg = float(r["peso_kg"])
        fila["id"] = _demo_id_fila(paciente_id, i)
        fila["paciente_id"] = int(paciente_id)
        fila["imc"] = round(peso_kg / (talla_m ** 2), 2)
        filas.append(fila)

    df = pd.DataFrame(filas, columns=columnas)

    if df.empty:
        return df

    return df.sort_values("fecha", ascending=False).reset_index(drop=True)


def demo_historial_medicacion(paciente_id):
    columnas = [
        "id", "paciente_id", "fecha_cambio", "droga", "dosis", "unidad",
        "frecuencia", "via_administracion", "estado", "observaciones"
    ]
    filas = []

    for i, r in enumerate(DEMO_MEDICACION.get(int(paciente_id), []), start=1):
        fila = dict(r)
        fila["id"] = _demo_id_fila(paciente_id, i)
        fila["paciente_id"] = int(paciente_id)
        filas.append(fila)

    df = pd.DataFrame(filas, columns=columnas)

    if df.empty:
        return df

    return df.sort_values("fecha_cambio", ascending=False).reset_index(drop=True)


def _leer(funcion, texto_error, vacio, *args):
    """Lee con caché; un error no se guarda en la caché (se reintenta en la vuelta siguiente)."""
    try:
        return funcion(*args, usuario_id=usuario_actual_id())
    except Exception as e:
        if texto_error:
            st.error(f"{texto_error}: {e}")
        return vacio()


def obtener_pacientes():
    if es_modo_demo():
        return demo_pacientes()
    return _leer(_obtener_pacientes_real, "Error al leer pacientes", list)


def obtener_paciente_por_nombre(nombre):
    if es_modo_demo():
        return demo_paciente_por_nombre(nombre)
    return _obtener_paciente_por_nombre_real(nombre, usuario_id=usuario_actual_id())


def obtener_evaluaciones(paciente_id):
    if es_modo_demo():
        return demo_evaluaciones(paciente_id)
    return _leer(_obtener_evaluaciones_real, None, list, paciente_id)


def obtener_historial_paciente(paciente_id):
    if es_modo_demo():
        return demo_historial_paciente(paciente_id)
    return _leer(_obtener_historial_paciente_real, "Error al leer historial", pd.DataFrame, paciente_id)


def obtener_historial_peso(paciente_id):
    if es_modo_demo():
        return demo_historial_peso(paciente_id)
    return _leer(_obtener_historial_peso_real, "Error al leer historial de peso",
                 lambda: pd.DataFrame(columns=["fecha", "peso_kg", "imc", "cintura_cm", "cadera_cm", "icc", "ica"]), paciente_id)


def obtener_historial_medicacion(paciente_id):
    if es_modo_demo():
        return demo_historial_medicacion(paciente_id)
    return _leer(_obtener_historial_medicacion_real, "Error al leer historial de medicación",
                 lambda: pd.DataFrame(columns=["fecha_cambio", "droga", "dosis", "unidad", "frecuencia", "via_administracion", "estado", "observaciones"]), paciente_id)


def obtener_historial_inbody(paciente_id):
    if es_modo_demo():
        return demo_historial_inbody(paciente_id)
    return _leer(_obtener_historial_inbody_real, "Error al leer historial de composición corporal", pd.DataFrame, paciente_id)


def limpiar_cache():
    st.cache_data.clear()


def registrar(accion, paciente_id=None, detalle=None):
    """Deja en registro_accesos quién hizo qué (solo con ingreso por usuario y datos reales). Nunca frena la app."""
    if es_modo_demo() or not INGRESO_USUARIOS:
        return
    try:
        fila = {"accion": accion[:120]}
        if paciente_id is not None:
            fila["paciente_id"] = int(paciente_id)
        if detalle:
            fila["detalle"] = str(detalle)[:300]
        cliente().table("registro_accesos").insert(fila).execute()
    except Exception:
        pass


def auditado(accion, al_corregir=None):
    """Después de guardar o borrar bien, lo anota en el registro con el paciente (si la función lo recibe). Si se
    llamó con registro_id (corrección de un registro existente), anota al_corregir."""
    def envolver(func):
        parametros = list(inspect.signature(func).parameters)

        @wraps(func)
        def wrapper(*args, **kwargs):
            resultado = func(*args, **kwargs)
            pid = kwargs.get("paciente_id")
            if pid is None and parametros and parametros[0] == "paciente_id" and args:
                pid = args[0]
            detalle = None
            if al_corregir and kwargs.get("registro_id"):
                registrar(al_corregir, pid, f"registro {kwargs['registro_id']}")
                return resultado
            if pid is None:
                detalle = kwargs.get("nombre") or kwargs.get("id_registro") or (args[0] if args else None)
                detalle = f"registro {detalle}" if parametros and parametros[0] == "id_registro" else detalle
            registrar(accion, pid, detalle)
            return resultado
        return wrapper
    return envolver


@bloquear_en_demo
@auditado("Guardó una evaluación funcional", al_corregir="Corrigió una evaluación funcional")
def guardar_evaluacion(paciente_id, paciente_nombre, sexo, edad, prueba, valor_medido, percentil, clasificacion,
                       fecha=None, registro_id=None):
    if paciente_id is None:
        raise ValueError("No se encontró el id del paciente.")

    payload = {
        "fecha": str(fecha or hoy_usuario()),
        "paciente": str(paciente_nombre).strip(),
        "sexo": str(sexo).strip().lower(),
        "edad": int(edad),
        "prueba": str(prueba).strip(),
        "valor_medido": float(valor_medido),
        "percentil": round(float(percentil), 1) if percentil is not None else None,
        "clasificacion": str(clasificacion).strip(),
        "paciente_id": int(paciente_id)
    }
    if registro_id:
        resp = cliente().table("evaluaciones").update(payload).eq("id", int(registro_id)).execute()
    else:
        resp = cliente().table("evaluaciones").insert(payload).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Dio de alta un paciente")
def guardar_paciente(nombre, sexo, fecha_nacimiento, talla_m):
    nombre_limpio = str(nombre).strip()
    sexo_limpio = str(sexo).strip().lower()

    if not nombre_limpio:
        raise ValueError("El nombre del paciente está vacío.")

    if talla_m is None or float(talla_m) <= 0:
        raise ValueError("La talla debe ser mayor a 0.")

    respuesta = cliente().table("pacientes").select("id,nombre").execute()
    existentes = respuesta.data if respuesta.data else []

    for p in existentes:
        if str(p["nombre"]).strip().lower() == nombre_limpio.lower():
            raise ValueError("Ese paciente ya existe.")

    payload = {
        "nombre": nombre_limpio,
        "sexo": sexo_limpio,
        "fecha_nacimiento": str(fecha_nacimiento),
        "talla_m": round(float(talla_m), 2)
    }

    resp = cliente().table("pacientes").insert(payload).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Editó la ficha")
def actualizar_paciente(paciente_id, nombre, sexo, fecha_nacimiento, talla_m):
    nombre_limpio = str(nombre).strip()
    sexo_limpio = str(sexo).strip().lower()

    if not nombre_limpio:
        raise ValueError("El nombre del paciente está vacío.")

    if talla_m is None or float(talla_m) <= 0:
        raise ValueError("La talla debe ser mayor a 0.")

    respuesta = cliente().table("pacientes").select("id,nombre").execute()
    existentes = respuesta.data if respuesta.data else []

    for p in existentes:
        if int(p["id"]) != int(paciente_id) and str(p["nombre"]).strip().lower() == nombre_limpio.lower():
            raise ValueError("Ya existe otro paciente con ese nombre.")

    payload = {
        "nombre": nombre_limpio,
        "sexo": sexo_limpio,
        "fecha_nacimiento": str(fecha_nacimiento),
        "talla_m": round(float(talla_m), 2)
    }

    resp = (
        cliente()
        .table("pacientes")
        .update(payload)
        .eq("id", int(paciente_id))
        .execute()
    )
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Eliminó un paciente")
def eliminar_paciente(paciente_id):
    resp_del = cliente().table("pacientes").delete().eq("id", paciente_id).execute()
    limpiar_cache()
    return resp_del


@bloquear_en_demo
@auditado("Guardó peso", al_corregir="Corrigió un registro de peso")
def guardar_peso(paciente_id, fecha_medicion, peso_kg, talla_m, cintura_cm=None, cadera_cm=None, registro_id=None):
    if paciente_id is None:
        raise ValueError("No se encontró el id del paciente.")

    if talla_m is None or float(talla_m) <= 0:
        raise ValueError("El paciente no tiene una talla válida cargada.")

    if peso_kg is None or float(peso_kg) <= 0:
        raise ValueError("El peso debe ser mayor a 0.")

    if cintura_cm is not None and float(cintura_cm) < 0:
        raise ValueError("La cintura no puede ser negativa.")

    if cadera_cm is not None and float(cadera_cm) < 0:
        raise ValueError("La cadera no puede ser negativa.")

    imc = round(float(peso_kg) / (float(talla_m) ** 2), 2)
    icc = calcular_icc(cintura_cm, cadera_cm)
    ica = calcular_ica(cintura_cm, talla_m)
    fecha_txt = str(fecha_medicion)

    existente = (
        cliente().table("seguimiento_peso")
        .select("id")
        .eq("paciente_id", int(paciente_id))
        .eq("fecha", fecha_txt)
        .execute()
    )

    payload = {
        "paciente_id": int(paciente_id),
        "fecha": fecha_txt,
        "peso_kg": float(peso_kg),
        "imc": imc,
        "cintura_cm": float(cintura_cm) if cintura_cm is not None and float(cintura_cm) > 0 else None,
        "cadera_cm": float(cadera_cm) if cadera_cm is not None and float(cadera_cm) > 0 else None,
        "icc": float(icc) if icc is not None else None,
        "ica": float(ica) if ica is not None else None
    }

    if registro_id:
        if any(int(r["id"]) != int(registro_id) for r in existente.data or []):
            raise ValueError(f"Ya hay otro registro de peso el {fecha_medicion:%d/%m/%Y}: corregí ese o borralo.")
        resp = cliente().table("seguimiento_peso").update(payload).eq("id", int(registro_id)).execute()
    elif existente.data:
        id_existente = existente.data[0]["id"]
        resp = (
            cliente().table("seguimiento_peso")
            .update(payload)
            .eq("id", id_existente)
            .execute()
        )
    else:
        resp = cliente().table("seguimiento_peso").insert(payload).execute()

    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Guardó medicación", al_corregir="Corrigió un registro de medicación")
def guardar_medicacion(
    paciente_id,
    fecha_cambio,
    droga,
    dosis,
    unidad,
    frecuencia,
    via_administracion,
    estado,
    observaciones,
    registro_id=None
):
    if paciente_id is None:
        raise ValueError("No se encontró el id del paciente.")

    if not str(droga).strip():
        raise ValueError("La droga es obligatoria.")

    payload = {
        "paciente_id": int(paciente_id),
        "fecha_cambio": str(fecha_cambio),
        "droga": str(droga).strip(),
        "dosis": float(dosis) if dosis is not None else None,
        "unidad": str(unidad).strip() if unidad else None,
        "frecuencia": str(frecuencia).strip() if frecuencia else None,
        "via_administracion": str(via_administracion).strip() if via_administracion else None,
        "estado": str(estado).strip() if estado else "Activa",
        "observaciones": str(observaciones).strip() if observaciones else None
    }

    if registro_id:
        resp = cliente().table("medicacion_evolucion").update(payload).eq("id", int(registro_id)).execute()
    else:
        resp = cliente().table("medicacion_evolucion").insert(payload).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Guardó composición corporal", al_corregir="Corrigió un registro de composición corporal")
def guardar_inbody(
    paciente_id,
    fecha_estudio,
    peso_kg,
    talla_m,
    grasa_corporal_pct,
    masa_muscular_kg,
    agua_corporal_pct,
    grasa_visceral,
    metabolismo_basal,
    observaciones,
    registro_id=None
):
    if paciente_id is None:
        raise ValueError("No se encontró el id del paciente.")

    imc_calculado = round(float(peso_kg) / (float(talla_m) ** 2), 2) if peso_kg and talla_m else None

    payload = {
        "paciente_id": int(paciente_id),
        "fecha": str(fecha_estudio),
        "peso_kg": float(peso_kg) if peso_kg is not None else None,
        "imc": float(imc_calculado) if imc_calculado is not None else None,
        "grasa_corporal_pct": float(grasa_corporal_pct) if grasa_corporal_pct is not None else None,
        "masa_muscular_kg": float(masa_muscular_kg) if masa_muscular_kg is not None else None,
        "agua_corporal_pct": float(agua_corporal_pct) if agua_corporal_pct is not None else None,
        "grasa_visceral": float(grasa_visceral) if grasa_visceral is not None else None,
        "metabolismo_basal": float(metabolismo_basal) if metabolismo_basal is not None else None,
        "observaciones": str(observaciones).strip() if observaciones else None
    }

    if registro_id:
        resp = cliente().table("inbody_registros").update(payload).eq("id", int(registro_id)).execute()
    else:
        resp = cliente().table("inbody_registros").insert(payload).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Borró una evaluación funcional")
def eliminar_evaluacion(id_registro):
    resp = cliente().table("evaluaciones").delete().eq("id", id_registro).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Borró un registro de peso")
def eliminar_registro_peso(id_registro):
    resp = cliente().table("seguimiento_peso").delete().eq("id", id_registro).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Borró un registro de composición corporal")
def eliminar_registro_corporal(id_registro):
    resp = cliente().table("inbody_registros").delete().eq("id", id_registro).execute()
    limpiar_cache()
    return resp


@bloquear_en_demo
@auditado("Borró un registro de medicación")
def eliminar_medicacion(id_registro):
    resp = cliente().table("medicacion_evolucion").delete().eq("id", id_registro).execute()
    limpiar_cache()
    return resp
