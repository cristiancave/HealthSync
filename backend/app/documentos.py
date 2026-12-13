"""Validación y almacenamiento privado de tarjetas profesionales ficticias."""

import io
import uuid
import warnings
from pathlib import Path
from flask import abort, current_app
from PIL import Image, UnidentifiedImageError

MAX_ARCHIVO = 5 * 1024 * 1024


def guardar_documento(archivo):
    if archivo is None or not archivo.filename:
        abort(400, description="Adjunte una tarjeta profesional ficticia PNG o JPEG.")
    contenido = archivo.read(MAX_ARCHIVO + 1)
    if not contenido or len(contenido) > MAX_ARCHIVO:
        abort(400, description="La imagen debe ocupar como máximo 5 MB.")
    es_png = contenido.startswith(b"\x89PNG\r\n\x1a\n")
    es_jpeg = contenido.startswith(b"\xff\xd8\xff")
    if not (es_png or es_jpeg):
        abort(
            400,
            description="El documento debe ser una imagen PNG o JPEG válida de hasta 16 megapíxeles.",
        )
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contenido), formats=["PNG", "JPEG"]) as imagen:
                formato = imagen.format
                if (
                    formato not in {"PNG", "JPEG"}
                    or imagen.width * imagen.height > 16000000
                ):
                    raise ValueError()
                imagen.verify()
            with Image.open(io.BytesIO(contenido), formats=["PNG", "JPEG"]) as imagen:
                imagen.load()
                limpio = io.BytesIO()
                imagen.convert("RGB").save(limpio, format=formato)
                contenido = limpio.getvalue()
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        abort(
            400,
            description="El documento debe ser una imagen PNG o JPEG válida de hasta 16 megapíxeles.",
        )
    if len(contenido) > MAX_ARCHIVO:
        abort(400, description="La imagen procesada excede el máximo de 5 MB.")
    directorio = Path(current_app.config["DOCUMENTOS_DIR"])
    directorio.mkdir(parents=True, exist_ok=True, mode=0o700)
    ruta = directorio / f"{uuid.uuid4().hex}.{'png' if formato == 'PNG' else 'jpg'}"
    with ruta.open("xb") as destino:
        destino.write(contenido)
    ruta.chmod(0o600)
    return str(ruta), "image/png" if formato == "PNG" else "image/jpeg", len(contenido)
