"""Adaptadores HTTP de referidos, suscripción y billetera propia."""

from flask import Blueprint, abort, jsonify, request
from . import negocio
from .reglas_negocio import clave_operacion
from .seguridad import login_requerido, rol_requerido, usuario_actual

bp = Blueprint("negocio", __name__, url_prefix="/api")


def datos_json():
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        abort(400, description="Se requiere un objeto JSON.")
    return datos


def validar_clave(datos):
    try:
        return clave_operacion(datos.get("clave_idempotencia"))
    except ValueError as error:
        abort(400, description=str(error))


@bp.get("/referidos")
@rol_requerido("paciente", "profesional")
def referidos():
    return jsonify(negocio.perfil_referidos(usuario_actual()["id"]))


@bp.post("/referidos/canjear")
@rol_requerido("paciente", "profesional")
def canjear():
    resultado = negocio.canjear(usuario_actual()["id"], validar_clave(datos_json()))
    resultado["premium_hasta"] = resultado["premium_hasta"].isoformat() + "Z"
    return jsonify(resultado)


@bp.get("/creditos")
@login_requerido
def creditos():
    return jsonify(negocio.perfil_creditos(usuario_actual()["id"]))


@bp.post("/creditos/transferir")
@login_requerido
def transferir():
    from .reglas_negocio import importe_creditos

    datos = datos_json()
    try:
        importe = importe_creditos(datos.get("importe"))
    except ValueError as error:
        abort(400, description=str(error))
    return jsonify(
        negocio.transferir(
            usuario_actual()["id"],
            datos.get("destinatario"),
            importe,
            validar_clave(datos),
        )
    )
