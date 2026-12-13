"""Sesiones y permisos respaldados por el estado actual de la cuenta."""

from functools import wraps
from flask import abort, g, session
from .db import consultar

CAMPOS_USUARIO = "id, nombre, email, rol, estado, nacimiento"


def usuario_actual():
    if not hasattr(g, "usuario"):
        g.usuario = None
        if session.get("id_cuenta"):
            cuenta = consultar(
                f"SELECT {CAMPOS_USUARIO}, sesion_version FROM cuentas WHERE id = %s",
                (session["id_cuenta"],),
                uno=True,
            )
            sesion_version = cuenta.pop("sesion_version", None) if cuenta else None
            if (
                cuenta
                and cuenta["estado"] == "activo"
                and session.get("sesion_version") == sesion_version
            ):
                g.usuario = cuenta
            else:
                session.clear()
    return g.usuario


def login_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if usuario_actual() is None:
            abort(401, description="Inicie sesión para continuar.")
        return vista(*args, **kwargs)

    return envoltura


def rol_requerido(*roles):
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            usuario = usuario_actual()
            if usuario is None:
                abort(401, description="Inicie sesión para continuar.")
            if usuario["rol"] not in roles:
                abort(403, description="No tiene permiso para esta operación.")
            return vista(*args, **kwargs)

        return envoltura

    return decorador
