"""Gestión administrativa de solicitudes profesionales."""

from flask import Blueprint, abort, jsonify, request

from .aprobaciones import decidir
from . import listados
from .paginacion import Pagina, busqueda, filtro_estado
from .seguridad import rol_requerido, usuario_actual

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.get("/solicitudes")
@rol_requerido("admin")
def solicitudes():
    estado = filtro_estado(
        ("pendiente", "activo", "rechazado", "suspendido"), "pendiente"
    )
    termino = busqueda()
    pagina = Pagina(
        "solicitudes",
        {"estado": estado, "q": termino},
        "id:asc",
        ("id",),
        usuario_actual(),
    )
    return jsonify(listados.solicitudes(pagina, estado, termino))


@bp.post("/solicitudes/<int:cuenta_id>/aprobar")
@rol_requerido("admin")
def aprobar(cuenta_id):
    cambio = decidir(cuenta_id, usuario_actual()["id"], "manual")
    return jsonify(
        cambio=cambio,
        mensaje="Cuenta aprobada." if cambio else "La solicitud ya fue decidida.",
    )


@bp.post("/solicitudes/<int:cuenta_id>/rechazar")
@rol_requerido("admin")
def rechazar(cuenta_id):
    datos = request.get_json(silent=True) or {}
    motivo = datos.get("motivo")
    if not isinstance(motivo, str) or not 5 <= len(motivo.strip()) <= 1000:
        abort(400, description="El motivo debe tener entre 5 y 1000 caracteres.")
    cambio = decidir(cuenta_id, usuario_actual()["id"], "manual", motivo.strip())
    return jsonify(
        cambio=cambio,
        mensaje="Solicitud rechazada." if cambio else "La solicitud ya fue decidida.",
    )
