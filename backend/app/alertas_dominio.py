"""Decisiones puras de umbrales y episodios."""

from decimal import Decimal, InvalidOperation
from .metricas_dominio import ESQUEMAS


def validar_umbral(tipo, operador, valor):
    try:
        if (
            tipo not in ESQUEMAS
            or operador not in ("mayor", "menor")
            or isinstance(valor, bool)
        ):
            raise ValueError()
        umbral = Decimal(str(valor))
        _, _, minimo, maximo = ESQUEMAS[tipo]
        if (
            not umbral.is_finite()
            or not minimo <= umbral <= maximo
            or umbral != umbral.quantize(Decimal("0.001"))
        ):
            raise ValueError()
        return umbral
    except (TypeError, ValueError, InvalidOperation):
        raise ValueError(
            "Selecciona métrica, operador y umbral numérico válido (máximo tres decimales)."
        ) from None


def evaluar(operador, umbral, valor, disparada):
    cumple = valor > umbral if operador == "mayor" else valor < umbral
    return cumple, cumple and not disparada
