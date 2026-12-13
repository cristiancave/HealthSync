"""Normalización pura de cuatro esquemas simulados de Open mHealth."""

from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation

ESQUEMAS = {
    "heart-rate": ("heart_rate", "beats/min", Decimal("0"), Decimal("300")),
    "step-count": ("step_count", "steps", Decimal("0"), Decimal("200000")),
    "oxygen-saturation": ("oxygen_saturation", "%", Decimal("0"), Decimal("100")),
    "sleep-duration": ("sleep_duration", "h", Decimal("0"), Decimal("24")),
}


def normalizar(punto, tipo, ahora):
    try:
        campo, unidad, minimo, maximo = ESQUEMAS[tipo]
        fuente = punto["header"]["id"]
        if not isinstance(fuente, str) or not 1 <= len(fuente) <= 100:
            raise ValueError()
        if punto["header"]["schema_id"]["name"] != tipo:
            raise ValueError()
        dato = punto["body"][campo]
        if isinstance(dato["value"], bool) or dato["unit"] != unidad:
            raise ValueError()
        valor = Decimal(str(dato["value"]))
        if (
            not valor.is_finite()
            or not minimo <= valor <= maximo
            or valor != valor.quantize(Decimal("0.001"))
        ):
            raise ValueError()
        if tipo == "step-count" and valor != valor.to_integral_value():
            raise ValueError()
        fecha = datetime.fromisoformat(
            punto["body"]["effective_time_frame"]["date_time"].replace("Z", "+00:00")
        )
        if fecha.tzinfo is None:
            raise ValueError()
        fecha = fecha.astimezone(timezone.utc).replace(tzinfo=None)
        if fecha > ahora + timedelta(minutes=5) or fecha < ahora - timedelta(days=32):
            raise ValueError()
        return fuente, tipo, valor, unidad, fecha
    except (KeyError, TypeError, AttributeError, ValueError, InvalidOperation):
        raise ValueError("El simulador devolvió una lectura inválida.") from None
