"""Registro, verificación de correo, inicio y cierre de sesión."""

import re
import secrets
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import mysql.connector
from flask import Blueprint, abort, current_app, jsonify, make_response, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from . import correo
from .db import conexion, confirmar, consultar, ejecutar
from .documentos import guardar_documento
from .negocio import inicializar_cuenta, acreditar_referido
from .seguridad import login_requerido, usuario_actual

bp = Blueprint("auth", __name__, url_prefix="/api/auth")
DUMMY_HASH = generate_password_hash("credencial-inexistente-no-utilizable")

MAX_FALLOS_INGRESO = 5
MAX_REGISTROS_VENTANA = 5
VENTANA_REGISTRO_SEGUNDOS = 600


def _datos():
    datos = request.get_json(silent=True) if request.is_json else request.form.to_dict()
    if not isinstance(datos, dict):
        abort(400, description="Formulario inválido.")
    return datos


def _ip_cliente() -> str:
    return (request.remote_addr or "desconocida")[:64]


def _verificar_bloqueo(claves: list[str]):
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    for clave in claves:
        fila = consultar(
            "SELECT bloqueado_hasta FROM intentos_ingreso WHERE clave = %s",
            (clave,),
            uno=True,
        )
        if fila and fila["bloqueado_hasta"] and fila["bloqueado_hasta"] > ahora:
            restante = max(1, int((fila["bloqueado_hasta"] - ahora).total_seconds()))
            resp = make_response(
                jsonify(
                    error="Demasiados intentos fallidos. Intente nuevamente más tarde."
                ),
                429,
            )
            resp.headers["Retry-After"] = str(restante)
            return resp
    return None


def _registrar_fallo(claves: list[str]):
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    for clave in claves:
        fila = consultar(
            "SELECT fallos FROM intentos_ingreso WHERE clave = %s FOR UPDATE",
            (clave,),
            uno=True,
        )
        fallos = (fila["fallos"] if fila else 0) + 1
        bloqueo = None
        if fallos >= MAX_FALLOS_INGRESO:
            segundos = min(60 * (2 ** (fallos - MAX_FALLOS_INGRESO)), 900)
            bloqueo = ahora + timedelta(seconds=segundos)
        ejecutar(
            "INSERT INTO intentos_ingreso (clave, fallos, bloqueado_hasta) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE fallos = VALUES(fallos), bloqueado_hasta = VALUES(bloqueado_hasta)",
            (clave, fallos, bloqueo),
        )
    confirmar()


def _limpiar_fallos(claves: list[str]):
    for clave in claves:
        ejecutar("DELETE FROM intentos_ingreso WHERE clave = %s", (clave,))
    confirmar()


def _verificar_limite_registro(ip: str):
    clave = f"reg:{ip}"
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    fila = consultar(
        "SELECT fallos, actualizado_en, bloqueado_hasta FROM intentos_ingreso WHERE clave = %s FOR UPDATE",
        (clave,),
        uno=True,
    )
    if fila and fila["bloqueado_hasta"] and fila["bloqueado_hasta"] > ahora:
        restante = max(1, int((fila["bloqueado_hasta"] - ahora).total_seconds()))
        conexion().rollback()
        resp = make_response(
            jsonify(error="Límite temporal de registros alcanzado. Intente más tarde."),
            429,
        )
        resp.headers["Retry-After"] = str(restante)
        return resp
    conteo = 1
    if fila and fila["actualizado_en"]:
        if (ahora - fila["actualizado_en"]).total_seconds() < VENTANA_REGISTRO_SEGUNDOS:
            conteo = fila["fallos"] + 1
    bloqueo = (
        ahora + timedelta(seconds=VENTANA_REGISTRO_SEGUNDOS)
        if conteo > MAX_REGISTROS_VENTANA
        else None
    )
    ejecutar(
        "INSERT INTO intentos_ingreso (clave, fallos, bloqueado_hasta) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE fallos = VALUES(fallos), bloqueado_hasta = VALUES(bloqueado_hasta)",
        (clave, conteo, bloqueo),
    )
    confirmar()
    if bloqueo:
        resp = make_response(
            jsonify(error="Límite temporal de registros alcanzado. Intente más tarde."),
            429,
        )
        resp.headers["Retry-After"] = str(VENTANA_REGISTRO_SEGUNDOS)
        return resp
    return None


@bp.get("/csrf")
def csrf():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify(csrf_token=session["csrf_token"])


@bp.post("/registro")
def registro():
    limite = _verificar_limite_registro(_ip_cliente())
    if limite is not None:
        return limite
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

    codigo_ref = datos.get("codigo_referido")
    if codigo_ref is not None and codigo_ref != "":
        if not isinstance(codigo_ref, str) or len(codigo_ref.strip()) > 32:
            abort(400, description="Código de referido inválido.")
        codigo_ref = codigo_ref.strip().upper()
    else:
        codigo_ref = None

    documento = (
        guardar_documento(request.files.get("documento"))
        if rol == "profesional"
        else None
    )
    token_verif = secrets.token_urlsafe(32)
    expira = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=24)
    try:
        cuenta_id = ejecutar(
            "INSERT INTO cuentas (nombre,email,password_hash,rol,estado,nacimiento,"
            "verificado_correo,token_verificacion,token_expira_en,codigo_referido_pendiente) "
            "VALUES (%s,%s,%s,%s,'pendiente',%s,FALSE,%s,%s,%s)",
            (
                nombre,
                email,
                generate_password_hash(password),
                rol,
                nacimiento,
                token_verif,
                expira,
                codigo_ref,
            ),
        )
        if documento:
            ejecutar(
                "INSERT INTO documentos_profesional (cuenta_id,ruta_privada,tipo,tamano) VALUES (%s,%s,%s,%s)",
                (cuenta_id, *documento),
            )
        inicializar_cuenta(cuenta_id)
        confirmar()
    except Exception as error:
        conexion().rollback()
        if documento:
            Path(documento[0]).unlink(missing_ok=True)
        if isinstance(error, mysql.connector.IntegrityError):
            return jsonify(error="El correo ya está registrado."), 409
        raise

    texto = (
        "Su cuenta fue creada. Verifique su correo con el código enviado; además quedará pendiente de aprobación administrativa."
        if rol == "profesional"
        else "Su cuenta fue creada. Revise su correo y confirme el código de verificación antes de iniciar sesión."
    )
    try:
        correo.enviar(
            email,
            "Verifique su correo en HealthSync",
            f"Hola {nombre}. {texto}\n\nToken de verificación: {token_verif}\n",
        )
    except Exception:
        current_app.logger.warning(
            "Registro creado; no fue posible enviar su correo de verificación."
        )
    return jsonify(mensaje=texto), 201


@bp.post("/verificar-correo")
def verificar_correo():
    datos = _datos()
    token = datos.get("token", "")
    if not isinstance(token, str) or len(token.strip()) < 16:
        abort(400, description="Token de verificación inválido.")
    token = token.strip()
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    conn = conexion()
    try:
        cuenta = consultar(
            "SELECT id, rol, estado, verificado_correo, token_expira_en, codigo_referido_pendiente "
            "FROM cuentas WHERE token_verificacion = %s FOR UPDATE",
            (token,),
            uno=True,
        )
        if not cuenta:
            conn.rollback()
            abort(400, description="Token de verificación inválido o ya utilizado.")
        if cuenta["token_expira_en"] and cuenta["token_expira_en"] < ahora:
            conn.rollback()
            abort(400, description="El token de verificación ha expirado.")
        nuevo_estado = "activo" if cuenta["rol"] == "paciente" else cuenta["estado"]
        ejecutar(
            "UPDATE cuentas SET verificado_correo = TRUE, estado = %s, "
            "token_verificacion = NULL, token_expira_en = NULL, codigo_referido_pendiente = NULL "
            "WHERE id = %s",
            (nuevo_estado, cuenta["id"]),
        )
        if cuenta["codigo_referido_pendiente"]:
            acreditar_referido(cuenta["id"], cuenta["codigo_referido_pendiente"])
        confirmar()
    except Exception:
        conn.rollback()
        raise
    return jsonify(mensaje="Correo verificado correctamente.", estado=nuevo_estado)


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
    claves_intento = [f"email:{email}", f"ip:{_ip_cliente()}"]
    bloqueado = _verificar_bloqueo(claves_intento)
    if bloqueado is not None:
        return bloqueado

    cuenta = consultar("SELECT * FROM cuentas WHERE email = %s", (email,), uno=True)
    almacenado = cuenta["password_hash"] if cuenta else DUMMY_HASH
    correcto = check_password_hash(almacenado, password)
    if (
        not cuenta
        or not correcto
        or cuenta["estado"] != "activo"
        or not cuenta.get("verificado_correo", True)
    ):
        _registrar_fallo(claves_intento)
        current_app.logger.warning("Intento de ingreso fallido para %s desde %s", email, _ip_cliente())
        return (
            jsonify(
                error="Correo, contraseña o estado de cuenta no permiten el ingreso."
            ),
            401,
        )
    _limpiar_fallos(claves_intento)
    session.clear()
    session.permanent = True
    session["id_cuenta"] = cuenta["id"]
    session["sesion_version"] = cuenta["sesion_version"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    return jsonify(usuario=usuario_actual(), csrf_token=session["csrf_token"])


@bp.post("/salir")
def salir():
    if session.get("id_cuenta"):
        ejecutar(
            "UPDATE cuentas SET sesion_version = sesion_version + 1 WHERE id = %s",
            (session["id_cuenta"],),
        )
        confirmar()
    session.clear()
    return jsonify(mensaje="Sesión cerrada.")


@bp.get("/yo")
@login_requerido
def yo():
    return jsonify(usuario=usuario_actual())
