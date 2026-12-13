"""Migraciones incrementales conservando los datos existentes."""

from pathlib import Path
import re


def aplicar(conn):
    cursor = conn.cursor()
    try:
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS migraciones (nombre VARCHAR(255) PRIMARY KEY, aplicado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
        raiz = Path(__file__).resolve().parents[2] / "database" / "init"
        for archivo in sorted(raiz.glob("*.sql")):
            if archivo.name.startswith("01"):
                continue
            cursor.execute(
                "SELECT nombre FROM migraciones WHERE nombre = %s", (archivo.name,)
            )
            if cursor.fetchone():
                continue
            # MySQL ejecuta init también en instalaciones nuevas; detectar su columna evita repetir ALTER.
            for sentencia in archivo.read_text().split(";"):
                sentencia = "\n".join(
                    linea
                    for linea in sentencia.splitlines()
                    if not linea.lstrip().startswith("--")
                ).strip()
                if not sentencia:
                    continue
                col_match = re.match(
                    r"ALTER\s+TABLE\s+CUENTAS\s+ADD\s+COLUMN\s+([a-z_][a-z0-9_]*)",
                    sentencia,
                    re.IGNORECASE,
                )
                if col_match:
                    cursor.execute("SHOW COLUMNS FROM cuentas LIKE %s", (col_match.group(1),))
                    if cursor.fetchone():
                        continue
                indice = re.fullmatch(
                    r"CREATE INDEX ([a-z_][a-z0-9_]*) ON ([a-z_][a-z0-9_]*) \([a-z0-9_, ]+\)",
                    sentencia,
                    re.IGNORECASE,
                )
                if indice:
                    nombre_indice, tabla = indice.groups()
                    cursor.execute(
                        f"SHOW INDEX FROM `{tabla}` WHERE Key_name=%s", (nombre_indice,)
                    )
                    if cursor.fetchall():
                        continue
                cursor.execute(sentencia)
            cursor.execute(
                "INSERT INTO migraciones (nombre) VALUES (%s)", (archivo.name,)
            )
            conn.commit()
    finally:
        cursor.close()
