"""HTTP de métricas privadas; otros módulos de salud se registran aquí."""

from flask import Blueprint, jsonify, current_app
from . import wearables, listados
from .paginacion import Pagina, filtro_estado, filtro_profesional
from .rutas_negocio import datos_json
from .seguridad import rol_requerido, usuario_actual

bp = Blueprint("salud", __name__, url_prefix="/api")


@bp.get("/wearables")
@rol_requerido("paciente")
def ver_wearables():
    return jsonify(wearables.estado(usuario_actual()["id"]))


@bp.post("/wearables")
@rol_requerido("paciente")
def vincular():
    return (
        jsonify(
            wearables.vincular(
                usuario_actual()["id"], datos_json().get("identificador")
            )
        ),
        201,
    )


@bp.post("/wearables/importar")
@rol_requerido("paciente")
def importar():
    return jsonify(
        wearables.importar(usuario_actual()["id"], datos_json().get("dias", 1))
    )


from . import consultas
from .rutas_negocio import validar_clave


@bp.get("/disponibilidades")
@rol_requerido("paciente", "profesional")
def disponibilidades():
    profesional_id = filtro_profesional()
    pagina = Pagina(
        "disponibilidades",
        {"profesional_id": profesional_id},
        "inicio:asc,id:asc",
        ("fecha", "id"),
        usuario_actual(),
    )
    resultado = listados.disponibilidades(pagina, profesional_id)
    resultado.update(
        duracion_minutos=current_app.config["CONSULTA_MINUTOS"],
        costo=current_app.config["CONSULTA_COSTO"],
    )
    return jsonify(resultado)


@bp.post("/disponibilidades")
@rol_requerido("profesional")
def publicar_disponibilidad():
    return (
        jsonify(consultas.publicar(usuario_actual()["id"], datos_json().get("inicio"))),
        201,
    )


@bp.get("/consultas")
@rol_requerido("paciente", "profesional")
def mis_consultas():
    usuario = usuario_actual()
    estado = filtro_estado(("confirmada", "en_curso", "finalizada"))
    pagina = Pagina(
        "consultas", {"estado": estado}, "inicio:desc,id:desc", ("fecha", "id"), usuario
    )
    return jsonify(listados.consultas_propias(pagina, usuario, estado))


@bp.post("/consultas")
@rol_requerido("paciente")
def reservar_consulta():
    datos = datos_json()
    return jsonify(
        consultas.reservar(
            usuario_actual()["id"], datos.get("disponibilidad_id"), validar_clave(datos)
        )
    )


@bp.get("/consultas/<int:cita_id>")
@rol_requerido("paciente", "profesional")
def detalle_consulta(cita_id):
    return jsonify(consulta=consultas.detalle(cita_id, usuario_actual()))


@bp.post("/consultas/<int:cita_id>/<accion>")
@rol_requerido("paciente", "profesional")
def accion_consulta(cita_id, accion):
    from flask import abort

    if accion not in ("iniciar", "consentimiento", "cerrar"):
        abort(404)
    return jsonify(consultas.actuar(cita_id, usuario_actual(), accion, datos_json()))


@bp.post("/consultas/<int:cita_id>/mensajes")
@rol_requerido("paciente", "profesional")
def enviar_mensaje(cita_id):
    datos = datos_json()
    return jsonify(
        consultas.mensaje(
            cita_id, usuario_actual(), datos.get("texto"), validar_clave(datos)
        )
    )


@bp.get("/consultas/<int:cita_id>/metricas")
@rol_requerido("profesional")
def metricas_consulta(cita_id):
    return jsonify(metricas=consultas.metricas_consulta(cita_id, usuario_actual()))


from . import alertas


@bp.get("/alertas")
@rol_requerido("paciente")
def mis_alertas():
    return jsonify(alertas.propias(usuario_actual()["id"]))


@bp.post("/alertas")
@rol_requerido("paciente")
def nueva_alerta():
    return jsonify(alertas.configurar(usuario_actual()["id"], datos_json())), 201


@bp.put("/alertas/<int:alerta_id>")
@rol_requerido("paciente")
def modificar_alerta(alerta_id):
    return jsonify(alertas.configurar(usuario_actual()["id"], datos_json(), alerta_id))
