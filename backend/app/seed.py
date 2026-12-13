"""Datos semilla. Se ejecuta una vez en cada arranque (servicio "seed").

Crea la cuenta de administrador (ADMIN_EMAIL / ADMIN_PASSWORD) y las cuentas
de prueba de casos/<caso>/caso.json, todas con SEED_PASSWORD. Si una cuenta ya
existe, no la modifica.

Agregue al final de main() los datos semilla de sus propios módulos
(saldos iniciales, agentes del catálogo, métricas de ejemplo...).
"""

from datetime import date
from werkzeug.security import generate_password_hash
from .migraciones import aplicar
from .negocio import sembrar_negocio
import os
import sys
import time

import mysql.connector

from .config import cargar_caso, parametros_db


def conectar(intentos: int = 30):
    for intento in range(1, intentos + 1):
        try:
            return mysql.connector.connect(**parametros_db(), autocommit=False)
        except mysql.connector.Error as error:
            print(
                f"[seed] Base de datos no disponible (intento {intento}): {error}",
                flush=True,
            )
            time.sleep(2)
    raise SystemExit("[seed] No fue posible conectarse a la base de datos.")


def crear_cuenta(cursor, nombre: str, email: str, password: str, rol: str) -> bool:
    cursor.execute("SELECT id FROM cuentas WHERE email = %s", (email.lower(),))
    if cursor.fetchone():
        return False
    cursor.execute(
        "INSERT INTO cuentas (nombre, email, password_hash, rol, estado) VALUES (%s, %s, %s, %s, 'activo')",
        (nombre, email.lower(), generate_password_hash(password), rol),
    )
    return True


def asegurar_usuario_app(cursor, database: str):
    """Crea la cuenta de aplicación con privilegios mínimos (sin DDL) para el backend (HS-06)."""
    app_user = os.environ.get("DB_APP_USER", "healthsync_app").strip()
    app_pass = os.environ.get("DB_APP_PASSWORD", "").strip()
    if not app_user or not app_pass:
        raise RuntimeError(
            "Configure DB_APP_USER y DB_APP_PASSWORD para el usuario de aplicación."
        )
    if app_user == "root":
        raise RuntimeError("DB_APP_USER no puede ser root.")
    cursor.execute(
        f"CREATE USER IF NOT EXISTS '{app_user}'@'%' IDENTIFIED BY %s",
        (app_pass,),
    )
    cursor.execute(
        f"ALTER USER '{app_user}'@'%' IDENTIFIED BY %s",
        (app_pass,),
    )
    cursor.execute(
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{database}`.* TO '{app_user}'@'%'"
    )
    cursor.execute("FLUSH PRIVILEGES")


def main() -> int:
    caso = cargar_caso()
    seed_password = os.environ.get("SEED_PASSWORD", "").strip()
    admin_password = os.environ.get("ADMIN_PASSWORD", "").strip()
    if len(seed_password) < 10 or len(admin_password) < 10:
        raise RuntimeError(
            "Configure SEED_PASSWORD y ADMIN_PASSWORD con al menos 10 caracteres."
        )

    conn = conectar()
    aplicar(conn)
    cursor = conn.cursor()
    try:
        asegurar_usuario_app(cursor, os.environ.get("MYSQL_DATABASE", "app"))
        creadas = 0
        creadas += crear_cuenta(
            cursor,
            "Administrador",
            os.environ.get("ADMIN_EMAIL", "admin@plantilla.test"),
            admin_password,
            "admin",
        )
        creadas += crear_cuenta(
            cursor,
            "Administrador Dos",
            "admin2@healthsync.test",
            admin_password,
            "admin",
        )
        for cuenta in caso.get("cuentas_prueba", []):
            creadas += crear_cuenta(
                cursor, cuenta["nombre"], cuenta["email"], seed_password, cuenta["rol"]
            )

        cursor.execute(
            "UPDATE cuentas SET nacimiento = %s WHERE nacimiento IS NULL",
            (date(1990, 1, 1),),
        )

        cuentas_semilla = [
            os.environ.get("ADMIN_EMAIL", "admin@plantilla.test"),
            "admin2@healthsync.test",
        ]
        cuentas_semilla += [
            cuenta["email"] for cuenta in caso.get("cuentas_prueba", [])
        ]
        sembrar_negocio(cursor, cuentas_semilla)
        conn.commit()
        print(
            f"[seed] Caso '{caso['clave']}': {creadas} cuenta(s) nueva(s).", flush=True
        )
        return 0
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
