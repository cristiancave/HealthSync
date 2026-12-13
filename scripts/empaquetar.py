#!/usr/bin/env python3
"""Genera el ZIP de entrega del proyecto y su huella SHA-256.

Uso (desde la raíz del proyecto):
    python scripts/empaquetar.py --grupo grupo03

Crea entregas/<grupo>-<fecha>.zip con el código fuente y excluye lo que no
debe entregarse: .env, dependencias instaladas, compilados y repositorio git.
Imprime la huella SHA-256 que debe registrarse en la plataforma junto al ZIP.
Solo usa la biblioteca estándar de Python 3.
"""
import argparse
import fnmatch
import hashlib
import posixpath
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Directorios que nunca se incluyen (en cualquier nivel).
DIRECTORIOS_EXCLUIDOS = {
    ".git",
    "node_modules",
    "dist",
    "__pycache__",
    ".venv",
    "venv",
    ".idea",
    ".vscode",
    "entregas",
    "datos_privados",
    ".pytest_cache",
    ".mypy_cache",
    "__MACOSX",
}
# Archivos que nunca se incluyen.
ARCHIVOS_EXCLUIDOS = [
    ".env",
    ".env.*",
    "*.pyc",
    "*.o",
    ".DS_Store",
    "Thumbs.db",
    "*.zip",
    "*.log",
    "worker/robot",
]
# Excepción: la plantilla de variables sí se entrega.
PERMITIDOS = {".env.example"}

RENDIMIENTO_EXCLUIDO = (
    "tests/*.k6.js",
    "scripts/ejecutar_stress_masivo.py",
    "scripts/medir_listados_sql.py",
    "scripts/preparar_entorno_volumen.py",
    "scripts/preparar_volumen_sql.py",
    "scripts/verificar_volumen_sql.py",
    "docker-compose.volumen.yml",
    "docs/PRUEBA_*.md",
    "docs/RENDIMIENTO_*.md",
    "docs/REVISION_RENDIMIENTO.md",
    "docs/REVALIDACION_GETS.md",
    "docs/RESULTADOS_*",
    "docs/PLANES_PAGINACION_SQL.json",
    "docs/OBSERVABILIDAD.md",
    "docs/MYSQL_CONSULTAS_LENTAS.md",
)

MAX_MB = 50


def es_archivo_de_entrega(ruta: Path) -> bool:
    texto = ruta.as_posix()
    if texto in {
        "README.md", "ENTREGA.md", "docker-compose.yml", ".env.example",
        ".dockerignore", ".gitignore", "scripts/configurar.py", "scripts/empaquetar.py",
    }:
        return True
    if ruta.parts[0] in {"backend", "database", "worker", "mock-api"}:
        return True
    if texto.startswith("casos/healthsync/"):
        return True
    if texto.startswith(("frontend/src/", "frontend/public/")):
        return True
    return texto in {
        "frontend/Dockerfile", "frontend/package.json", "frontend/package-lock.json",
        "frontend/index.html", "frontend/nginx.conf", "frontend/vite.config.js",
        "frontend/.dockerignore",
    }


def excluido(ruta_relativa: Path) -> bool:
    if any(parte in DIRECTORIOS_EXCLUIDOS for parte in ruta_relativa.parts[:-1]):
        return True
    nombre = ruta_relativa.name
    if nombre in PERMITIDOS:
        return False
    texto = ruta_relativa.as_posix()
    return any(
        fnmatch.fnmatch(nombre, patron) or fnmatch.fnmatch(texto, patron)
        for patron in ARCHIVOS_EXCLUIDOS
    )


def es_rendimiento(ruta_relativa: Path) -> bool:
    return any(
        fnmatch.fnmatch(ruta_relativa.as_posix(), patron)
        for patron in RENDIMIENTO_EXCLUIDO
    )


def documento_sin_enlaces_excluidos(texto: str, ruta: Path) -> str:
    def fuera(destino):
        destino = destino.strip("<>").split("#", 1)[0]
        if not destino or re.match(r"^[a-zA-Z]+:", destino):
            return False
        relativa = Path(posixpath.normpath((ruta.parent / destino).as_posix()))
        return es_rendimiento(relativa)

    lineas = []
    patron = r"\[([^\]]+)\]\(([^)]+)\)"
    for linea in texto.splitlines(keepends=True):
        enlace = re.fullmatch(r"\s*-\s+\[[^\]]+\]\(([^)]+)\)\.?\s*", linea)
        if enlace and fuera(enlace[1]):
            continue
        lineas.append(
            re.sub(patron, lambda m: m[1] if fuera(m[2]) else m[0], linea)
        )
    return "".join(lineas)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--grupo", required=True, help="identificador del grupo, por ejemplo grupo03"
    )
    parser.add_argument(
        "--sin-rendimiento",
        action="store_true",
        help="excluir ensayos, herramientas e informes de rendimiento sin borrarlos del proyecto",
    )
    parser.add_argument(
        "--solo-entrega",
        action="store_true",
        help="incluir solo la aplicación HealthSync, configuración, instrucciones y ficha",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", args.grupo):
        print(
            "El identificador del grupo solo admite letras, números, guion y guion bajo.",
            file=sys.stderr,
        )
        return 1

    if not (RAIZ / "ENTREGA.md").exists():
        print("Falta ENTREGA.md en la raíz del proyecto.", file=sys.stderr)
        return 1

    salida_dir = RAIZ / "entregas"
    salida_dir.mkdir(exist_ok=True)
    salida = salida_dir / f"{args.grupo}-{datetime.now():%Y%m%d-%H%M}.zip"

    archivos = sorted(
        p
        for p in RAIZ.rglob("*")
        if p.is_file()
        and not p.is_symlink()
        and not excluido(p.relative_to(RAIZ))
        and not (args.sin_rendimiento and es_rendimiento(p.relative_to(RAIZ)))
        and not (args.solo_entrega and not es_archivo_de_entrega(p.relative_to(RAIZ)))
    )
    with zipfile.ZipFile(salida, "w", compression=zipfile.ZIP_DEFLATED) as zip_salida:
        for archivo in archivos:
            relativa = archivo.relative_to(RAIZ)
            destino = Path(args.grupo) / relativa
            if args.sin_rendimiento and archivo.suffix == ".md":
                zip_salida.writestr(
                    destino.as_posix(),
                    documento_sin_enlaces_excluidos(archivo.read_text(), relativa),
                )
            else:
                zip_salida.write(archivo, destino)

    tamano_mb = salida.stat().st_size / (1024 * 1024)
    huella = hashlib.sha256(salida.read_bytes()).hexdigest()
    (salida.parent / (salida.name + ".sha256")).write_text(
        f"{huella}  {salida.name}\n", encoding="utf-8"
    )

    print(
        f"Archivo:  {salida.relative_to(RAIZ)}  ({len(archivos)} archivos, {tamano_mb:.1f} MB)"
    )
    print(f"SHA-256:  {huella}")
    if tamano_mb > MAX_MB:
        print(
            f"Advertencia: supera {MAX_MB} MB. Revise si incluyó archivos que no son código.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
