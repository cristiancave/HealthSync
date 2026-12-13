"""Vinculación e importación de métricas ficticias de cada paciente."""

from datetime import datetime, timezone
import requests
from flask import abort
from . import api_externa
from .db import conexion, consultar, ejecutar
from .metricas_dominio import ESQUEMAS, normalizar


def estado(paciente_id):
    dispositivo = consultar(
        "SELECT id,identificador,creado_en FROM dispositivos WHERE paciente_id=%s",
        (paciente_id,),
        uno=True,
    )
    return {"dispositivo": dispositivo, "metricas": historial(paciente_id)}


def historial(paciente_id):
    filas = consultar(
        "SELECT m.id,m.tipo,m.valor,m.unidad,m.tomada_en FROM metricas m JOIN dispositivos d ON d.id=m.dispositivo_id "
        "WHERE d.paciente_id=%s ORDER BY m.tomada_en DESC,m.id DESC LIMIT 500",
        (paciente_id,),
    )
    for fila in filas:
        fila["tomada_en"] = fila["tomada_en"].isoformat() + "Z"
    return filas


def vincular(paciente_id, identificador):
    if (
        not isinstance(identificador, str)
        or not 2 <= len(identificador.strip()) <= 80
        or any(ord(c) < 32 for c in identificador)
    ):
        abort(
            400,
            description="Asigna un nombre de 2 a 80 caracteres al dispositivo simulado.",
        )
    conn = conexion()
    try:
        consultar(
            "SELECT id FROM cuentas WHERE id=%s FOR UPDATE", (paciente_id,), uno=True
        )
        actual = consultar(
            "SELECT id FROM dispositivos WHERE paciente_id=%s FOR UPDATE",
            (paciente_id,),
            uno=True,
        )
        if actual:
            abort(
                409,
                description="Ya tienes un dispositivo vinculado. Solo se permite uno en esta versión.",
            )
        ejecutar(
            "INSERT INTO dispositivos (paciente_id,identificador) VALUES (%s,%s)",
            (paciente_id, identificador.strip()),
        )
        conn.commit()
        return estado(paciente_id)
    except Exception:
        conn.rollback()
        raise


def importar(paciente_id, dias):
    if isinstance(dias, bool) or not isinstance(dias, int) or not 1 <= dias <= 30:
        abort(400, description="El período debe ser un entero entre 1 y 30 días.")
    dispositivo = consultar(
        "SELECT id FROM dispositivos WHERE paciente_id=%s", (paciente_id,), uno=True
    )
    if not dispositivo:
        abort(409, description="Primero vincula un dispositivo simulado.")
    conexion().rollback()
    lecturas = []
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        for tipo in ESQUEMAS:
            respuesta = api_externa.get(
                api_externa.url("dataPoints"),
                params={"schema": tipo, "usuario": paciente_id, "dias": dias},
            )
            respuesta.raise_for_status()
            puntos = respuesta.json()
            if not isinstance(puntos, list) or not puntos or len(puntos) > 720:
                raise ValueError()
            lecturas.extend(normalizar(punto, tipo, ahora) for punto in puntos)
    except (
        api_externa.ErrorApiExterna,
        requests.RequestException,
        ValueError,
        TypeError,
    ):
        abort(
            502,
            description="No se pudieron importar lecturas válidas del simulador. No se guardaron cambios.",
        )
    conn = conexion()
    try:
        consultar(
            "SELECT id FROM dispositivos WHERE id=%s FOR UPDATE",
            (dispositivo["id"],),
            uno=True,
        )
        nuevas = 0
        for lectura in lecturas:
            existe = consultar(
                "SELECT id FROM metricas WHERE dispositivo_id=%s AND tipo=%s AND tomada_en=%s",
                (dispositivo["id"], lectura[1], lectura[4]),
                uno=True,
            )
            if existe:
                continue
            ejecutar(
                "INSERT INTO metricas (dispositivo_id,id_fuente,tipo,valor,unidad,tomada_en) VALUES (%s,%s,%s,%s,%s,%s)",
                (dispositivo["id"], *lectura),
            )
            nuevas += 1
        conn.commit()
        return {
            "importadas": nuevas,
            "recibidas": len(lecturas),
            "omitidas": len(lecturas) - nuevas,
        }
    except Exception:
        conn.rollback()
        raise
