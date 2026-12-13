"""Procesamiento del robot, autenticado independientemente de sesiones web."""

import hmac

from flask import Blueprint, Response, abort, current_app, request

from .aprobaciones import aprobar_pendientes
from .notificaciones import despachar

bp = Blueprint("interno", __name__, url_prefix="/api/internal")


@bp.before_request
def verificar_token():
    esperado = current_app.config["WORKER_TOKEN"]
    recibido = request.headers.get("X-Internal-Token", "")
    if not esperado or not hmac.compare_digest(recibido.encode(), esperado.encode()):
        abort(401)


@bp.post("/ciclo")
def ciclo():
    aprobados = aprobar_pendientes()
    enviados = despachar()
    return Response(
        f"aprobados={aprobados};correos={enviados}\n", mimetype="text/plain"
    )


@bp.post("/monitoreo")
def monitoreo():
    from .alertas import monitorear

    eventos = monitorear()
    enviados = despachar()
    return Response(f"eventos={eventos};correos={enviados}\n", mimetype="text/plain")
