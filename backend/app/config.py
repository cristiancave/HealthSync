"""Carga de configuración desde variables de entorno."""

import json
import os
from datetime import timedelta
from pathlib import Path

RAIZ_CASOS = Path(__file__).resolve().parents[2] / "casos"


def cargar_caso() -> dict:
    """Lee casos/<caso>/caso.json: roles, cuentas de prueba y API externa."""
    caso = os.environ.get("CASO", "healthsync").lower()
    with open(RAIZ_CASOS / caso / "caso.json", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    datos["clave"] = caso
    return datos


def parametros_db() -> dict:
    password = os.environ.get("DB_PASSWORD") or os.environ.get("MYSQL_ROOT_PASSWORD")
    if not password:
        raise RuntimeError(
            "Configure DB_PASSWORD o MYSQL_ROOT_PASSWORD en las variables de entorno."
        )
    user = os.environ.get("DB_USER", "").strip()
    if not user:
        raise RuntimeError("Configure DB_USER en las variables de entorno.")
    return {
        "host": os.environ.get("DB_HOST", "db"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "user": user,
        "password": password,
        "database": os.environ.get("MYSQL_DATABASE", "app"),
        "connection_timeout": 5,
    }


def cargar_configuracion() -> dict:
    caso = cargar_caso()
    secret_key = os.environ.get("SECRET_KEY", "")
    if len(secret_key) < 32:
        raise RuntimeError(
            "Configure SECRET_KEY con al menos 32 caracteres aleatorios."
        )
    worker_token = os.environ.get("WORKER_TOKEN", "")
    if len(worker_token) < 16:
        raise RuntimeError(
            "Configure WORKER_TOKEN con al menos 16 caracteres aleatorios."
        )
    url_externa = (
        os.environ.get("EXTERNAL_API_BASE_URL", "").strip()
        or caso["api_externa"]["url_simulador"]
    )
    return {
        "SECRET_KEY": secret_key,
        "SESSION_COOKIE_NAME": "sesion",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.environ.get("COOKIE_SECURE", "false").lower()
        == "true",
        "MAX_CONTENT_LENGTH": 6 * 1024 * 1024,
        "DOCUMENTOS_DIR": os.environ.get(
            "DOCUMENTOS_DIR", "/app/datos_privados/documentos"
        ),
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=8),
        "CASO": caso,
        "PUNTOS_REFERIDO": 10,
        "COSTO_PREMIUM_PUNTOS": 100,
        "DIAS_PREMIUM": 30,
        "CONSULTA_MINUTOS": int(os.environ.get("CONSULTA_MINUTOS", "30")),
        "CONSULTA_COSTO": os.environ.get("CONSULTA_COSTO", "10.00"),
        "DB": parametros_db(),
        "WORKER_TOKEN": worker_token,
        "SMTP_HOST": os.environ.get("SMTP_HOST", "mailpit"),
        "SMTP_PORT": int(os.environ.get("SMTP_PORT", "1025")),
        "MAIL_FROM": os.environ.get("MAIL_FROM", f"no-responder@{caso['clave']}.test"),
        "EXTERNAL_API_BASE_URL": url_externa.rstrip("/"),
        "EXTERNAL_API_KEY": os.environ.get("EXTERNAL_API_KEY", ""),
    }
