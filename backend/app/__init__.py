"""Fábrica de la aplicación Flask."""

import logging
import hmac

from flask import Flask, abort, jsonify, request, session
from werkzeug.exceptions import HTTPException

from . import db, rutas_auth, rutas_generales, rutas_internas
from .config import cargar_configuracion


def create_app() -> Flask:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    app = Flask(__name__)
    app.config.update(cargar_configuracion())

    app.register_blueprint(rutas_generales.bp)
    app.register_blueprint(rutas_auth.bp)
    app.register_blueprint(rutas_internas.bp)
    from . import rutas_admin

    app.register_blueprint(rutas_admin.bp)
    from . import rutas_negocio

    app.register_blueprint(rutas_negocio.bp)
    from . import rutas_salud

    app.register_blueprint(rutas_salud.bp)
    app.teardown_appcontext(db.cerrar)

    @app.before_request
    def validar_csrf():
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.blueprint != "interno"
        ):
            esperado = session.get("csrf_token")
            recibido = request.headers.get("X-CSRF-Token", "")
            if not esperado or not hmac.compare_digest(
                esperado.encode("utf-8"), recibido.encode("utf-8")
            ):
                abort(
                    403, description="Token de formulario inválido. Recargue la página."
                )

    @app.after_request
    def proteger_respuesta(respuesta):
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Cache-Control"] = "no-store"
        respuesta.headers["X-Frame-Options"] = "DENY"
        return respuesta

    @app.errorhandler(HTTPException)
    def error_http(error):
        return jsonify(error=error.description or error.name), error.code

    @app.errorhandler(Exception)
    def error_inesperado(error):
        app.logger.exception("Error no controlado")
        return jsonify(error="No fue posible completar la operación."), 500

    return app
