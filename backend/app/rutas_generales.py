"""Rutas de soporte y ejemplos: salud, configuración, directorio, perfil y API externa."""

from flask import Blueprint, abort, current_app, jsonify, request, send_file

from . import api_externa, listados
from .paginacion import Pagina, busqueda
from .db import confirmar, consultar, ejecutar
from .seguridad import CAMPOS_USUARIO, login_requerido, usuario_actual

bp = Blueprint("general", __name__, url_prefix="/api")


@bp.get("/salud")
def salud():
    consultar("SELECT 1 AS ok", uno=True)
    return jsonify(estado="ok")


@bp.get("/config")
def config_publica():
    caso = current_app.config["CASO"]
    return jsonify(
        caso=caso["clave"],
        nombre=caso["nombre"],
        roles=caso["roles"],
    )


# ----------------------------------------------------------------- Directorio
@bp.get("/directorio")
def directorio():
    """Directorio público de profesionales activos."""
    termino = busqueda()
    pagina = Pagina("directorio", {"q": termino}, "nombre:asc,id:asc", ("nombre", "id"))
    return jsonify(listados.directorio(pagina, termino))


# --------------------------------------------------------------------- Perfil
def _propietario(id_cuenta):
    if usuario_actual()["id"] != id_cuenta:
        abort(403, description="Solo puede acceder a su propio perfil.")


@bp.get("/cuentas/<int:id_cuenta>")
@login_requerido
def ver_cuenta(id_cuenta):
    _propietario(id_cuenta)
    return jsonify(cuenta=usuario_actual())


@bp.put("/cuentas/<int:id_cuenta>")
@login_requerido
def actualizar_cuenta(id_cuenta):
    _propietario(id_cuenta)
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict) or set(datos) != {"nombre"}:
        abort(400, description="Solo se permite actualizar el nombre.")
    nombre = datos["nombre"]
    if (
        not isinstance(nombre, str)
        or not 2 <= len(nombre.strip()) <= 120
        or any(ord(c) < 32 for c in nombre)
    ):
        abort(400, description="Nombre inválido.")
    ejecutar(
        "UPDATE cuentas SET nombre = %s WHERE id = %s", (nombre.strip(), id_cuenta)
    )
    confirmar()
    return jsonify(
        cuenta=consultar(
            f"SELECT {CAMPOS_USUARIO} FROM cuentas WHERE id = %s",
            (id_cuenta,),
            uno=True,
        )
    )


@bp.get("/documentos-profesional/<int:id_cuenta>")
@login_requerido
def documento_profesional(id_cuenta):
    from pathlib import Path

    usuario = usuario_actual()
    if usuario["id"] != id_cuenta and usuario["rol"] != "admin":
        abort(403, description="No tiene permiso para consultar este documento.")
    documento = consultar(
        "SELECT ruta_privada, tipo FROM documentos_profesional WHERE cuenta_id = %s",
        (id_cuenta,),
        uno=True,
    )
    if not documento:
        abort(404, description="Documento no encontrado.")
    ruta = Path(documento["ruta_privada"]).resolve()
    raiz = Path(current_app.config["DOCUMENTOS_DIR"]).resolve()
    if not ruta.is_relative_to(raiz) or not ruta.is_file():
        abort(404, description="Documento no encontrado.")
    return send_file(
        ruta,
        mimetype=documento["tipo"],
        as_attachment=True,
        download_name=f"tarjeta-profesional-{id_cuenta}{ruta.suffix}",
    )


# ---------------------------------------------------------------- API externa
@bp.get("/ejemplo/api-externa")
@login_requerido
def ejemplo_api_externa():
    """Consulta únicamente el servicio simulado configurado."""
    caso = current_app.config["CASO"]["clave"]
    if "url" in request.args:
        abort(400, description="No se admiten destinos personalizados.")
    try:
        if caso == "healthsync":
            respuesta = api_externa.get(
                api_externa.url("dataPoints"),
                params={
                    "schema": "heart-rate",
                    "usuario": usuario_actual()["id"],
                    "dias": 1,
                },
            )
            return jsonify(
                fuente="Open mHealth (simulada)", muestras=respuesta.json()[:5]
            )
        respuesta = api_externa.post(
            api_externa.url("chat/completions"),
            {
                "model": "simulado/eco-1",
                "messages": [{"role": "user", "content": "Hola desde la plantilla"}],
            },
        )
        return jsonify(
            fuente="OpenRouter (simulada)",
            respuesta=respuesta.json()["choices"][0]["message"]["content"],
        )
    except api_externa.ErrorApiExterna:
        return jsonify(error="El servicio simulado no respondió."), 502
