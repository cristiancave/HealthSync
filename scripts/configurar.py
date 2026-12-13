#!/usr/bin/env python3
"""Crea una configuración local con secretos aleatorios sin sobrescribir .env."""
import os
from pathlib import Path
import secrets
import sys

RAIZ = Path(__file__).resolve().parent.parent
CLAVES_SECRETAS = {
    "SECRET_KEY",
    "MYSQL_ROOT_PASSWORD",
    "DB_APP_PASSWORD",
    "ADMIN_PASSWORD",
    "SEED_PASSWORD",
    "WORKER_TOKEN",
}


def configurar(raiz: Path) -> bool:
    destino = raiz / ".env"
    plantilla = (raiz / ".env.example").read_text(encoding="utf-8")
    lineas = []
    encontradas = set()
    for linea in plantilla.splitlines():
        clave, separador, _valor = linea.partition("=")
        if separador and clave in CLAVES_SECRETAS:
            linea = f"{clave}={secrets.token_hex(32)}"
            encontradas.add(clave)
        lineas.append(linea)
    if encontradas != CLAVES_SECRETAS:
        raise ValueError(
            "La plantilla no contiene todas las variables de seguridad requeridas."
        )
    try:
        descriptor = os.open(destino, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas) + "\n")
    return True


def main() -> int:
    try:
        creado = configurar(RAIZ)
    except (OSError, ValueError):
        print(
            "No se pudo crear .env. Revise los permisos y .env.example.",
            file=sys.stderr,
        )
        return 1
    print(
        "Configuración .env creada. Consulte sus credenciales localmente."
        if creado
        else "Se conservó el archivo .env existente; no se modificaron sus valores."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
