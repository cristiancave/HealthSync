"""Reglas puras compartidas: importes exactos, vigencias e idempotencia."""

import hashlib
import json
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation


def importe_creditos(valor):
    if isinstance(valor, bool):
        raise ValueError(
            "El importe debe ser un número positivo con máximo dos decimales."
        )
    try:
        importe = Decimal(str(valor))
        if not importe.is_finite() or importe <= 0 or importe > Decimal("1000000000"):
            raise ValueError()
        if importe != importe.quantize(Decimal("0.01")):
            raise ValueError()
        return importe.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError(
            "El importe debe ser positivo, con máximo dos decimales y menor a mil millones."
        ) from None


def clave_operacion(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", valor):
        raise ValueError(
            "Se requiere una clave de operación de 8 a 80 letras, números, guiones o guiones bajos."
        )
    return valor


def huella(datos):
    return hashlib.sha256(
        json.dumps(datos, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def extender_premium(vencimiento, ahora, dias):
    return max(vencimiento or ahora, ahora) + timedelta(days=dias)
