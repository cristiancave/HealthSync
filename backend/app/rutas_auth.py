"""Registro, inicio y cierre de sesión."""

import hashlib
import hmac
import re
import secrets
from datetime import date
from pathlib import Path
import mysql.connector
from flask import Blueprint, abort, current_app, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from . import correo
from .db import conexion, confirmar, consultar, ejecutar
from .documentos import guardar_documento
from .negocio import inicializar_cuenta, acreditar_referido
from .seguridad import login_requerido, usuario_actual

bp = Blueprint("auth", __name__, url_prefix="/api/auth")
DUMMY_HASH = generate_password_hash("credencial-inexistente-no-utilizable")


def _datos():
    datos = request.get_json(silent=True) if request.is_json else request.form.to_dict()
    if not isinstance(datos, dict):
        abort(400, description="Formulario inválido.")
    return datos


@bp.get("/csrf")
def csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify(csrf_token=session["csrf_token"])


@bp.post("/registro")
def registro():
    datos = _datos()
    for campo in ("nombre", "email", "password", "nacimiento"):
        if not isinstance(datos.get(campo), str):
            abort(400, description=f"El campo {campo} debe ser texto.")
    nombre = datos["nombre"].strip()
    email = datos["email"].strip().lower()
    password = datos["password"]
    rol = datos.get("rol", "")
    roles = current_app.config["CASO"]["roles"]
    if not isinstance(rol, str) or not roles.get(rol, {}).get("registro_publico"):
        abort(400, description="Tipo de cuenta inválido.")
    if not 2 <= len(nombre) <= 120 or any(ord(c) < 32 for c in nombre):
        abort(
            400,
            description="El nombre debe tener entre 2 y 120 caracteres sin caracteres de control.",
        )
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        abort(400, description="Ingrese un correo válido.")
    if not 10 <= len(password) <= 128:
        abort(400, description="La contraseña debe tener entre 10 y 128 caracteres.")
    try:
        nacimiento = date.fromisoformat(datos["nacimiento"])
        if nacimiento > date.today() or nacimiento.year < 1900:
            raise ValueError()
    except ValueError:
        abort(
            400, description="Ingrese una fecha de nacimiento válida, entre 1900 y hoy."
        )
    if consultar("SELECT id FROM cuentas WHERE email = %s", (email,), uno=True):
        return jsonify(error="El correo ya está registrado."), 409
    documento = (
        guardar_documento(request.files.get("documento"))
        if rol == "profesional"
        else None
    )
    estado = "pendiente" if roles[rol].get("requiere_aprobacion") else "activo"
    try:
        cuenta_id = ejecutar(
            "INSERT INTO cuentas (nombre,email,password_hash,rol,estado,nacimiento) VALUES (%s,%s,%s,%s,%s,%s)",
            (nombre, email, generate_password_hash(password), rol, estado, nacimiento),
        )
        if documento:
            ejecutar(
                "INSERT INTO documentos_profesional (cuenta_id,ruta_privada,tipo,tamano) VALUES (%s,%s,%s,%s)",
                (cuenta_id, *documento),
            )
        inicializar_cuenta(cuenta_id)
        acreditar_referido(cuenta_id, datos.get("codigo_referido"))
        confirmar()
    except Exception as error:
        conexion().rollback()
        if documento:
            Path(documento[0]).unlink(missing_ok=True)
        if isinstance(error, mysql.connector.IntegrityError):
            return jsonify(error="El correo ya está registrado."), 409
        raise
    texto = (
        "Su cuenta fue creada y quedó pendiente de aprobación."
        if estado == "pendiente"
        else "Su cuenta fue creada y ya puede iniciar sesión."
    )
    try:
        correo.enviar(email, "Registro recibido", f"Hola {nombre}. {texto}")
    except Exception:
        current_app.logger.warning(
            "Registro creado; no fue posible enviar su confirmación."
        )
    return jsonify(mensaje=texto), 201


@bp.post("/ingresar")
def ingresar():
    datos = _datos()
    email = datos.get("email", "")
    password = datos.get("password", "")
    if not isinstance(email, str) or not isinstance(password, str):
        return (
            jsonify(
                error="Correo, contraseña o estado de cuenta no permiten el ingreso."
            ),
            401,
        )
    email = email.strip().lower()
    if len(email) > 254 or len(password) > 128:
        return (
            jsonify(
                error="Correo, contraseña o estado de cuenta no permiten el ingreso."
            ),
            401,
        )
    cuenta = consultar("SELECT * FROM cuentas WHERE email = %s", (email,), uno=True)
    almacenado = cuenta["password_hash"] if cuenta else DUMMY_HASH
    legado = bool(re.fullmatch(r"[a-fA-F0-9]{32}", almacenado))
    correcto = (
        hmac.compare_digest(
            almacenado.lower(), hashlib.md5(password.encode()).hexdigest()
        )
        if legado
        else check_password_hash(almacenado, password)
    )
    if not cuenta or not correcto or cuenta["estado"] != "activo":
        return (
            jsonify(
                error="Correo, contraseña o estado de cuenta no permiten el ingreso."
            ),
            401,
        )
    if legado:
        ejecutar(
            "UPDATE cuentas SET password_hash = %s WHERE id = %s",
            (generate_password_hash(password), cuenta["id"]),
        )
        confirmar()
    session.clear()
    session.permanent = True
    session["id_cuenta"] = cuenta["id"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify(usuario=usuario_actual(), csrf_token=session["csrf_token"])


@bp.post("/salir")
def salir():
    session.clear()
    return jsonify(mensaje="Sesión cerrada.")


@bp.get("/yo")
@login_requerido
def yo():
    return jsonify(usuario=usuario_actual())
