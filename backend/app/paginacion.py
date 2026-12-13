"""Cursores firmados y acotados; nunca sustituyen los permisos del endpoint."""

from datetime import datetime
import hashlib
import json
import re

from flask import abort, current_app, request
from itsdangerous import BadData, URLSafeSerializer


def parametro(nombre, predeterminado=None):
    valores = request.args.getlist(nombre)
    if len(valores) > 1:
        abort(400, description=f"El parámetro {nombre} no puede repetirse.")
    return valores[0] if valores else predeterminado


def busqueda():
    texto = parametro("q", "").strip()
    if len(texto) > 120:
        abort(400, description="La búsqueda admite como máximo 120 caracteres.")
    return texto


def filtro_estado(permitidos, predeterminado=None):
    estado = parametro("estado", predeterminado)
    if estado is not None and estado not in permitidos:
        abort(400, description="Estado inválido.")
    return estado


def filtro_profesional():
    valor = parametro("profesional_id")
    if valor is None:
        return None
    if not re.fullmatch(r"[0-9]{1,20}", valor) or not 1 <= int(valor) <= 2**64 - 1:
        abort(400, description="Profesional inválido.")
    return int(valor)


class Pagina:
    def __init__(self, endpoint, filtros, orden, tipos, usuario=None):
        limite = parametro("limit", "20")
        if not re.fullmatch(r"[0-9]{1,3}", limite) or not 1 <= int(limite) <= 100:
            abort(400, description="limit debe ser un entero entre 1 y 100.")
        self.limite = int(limite)
        self.contexto = {
            "endpoint": endpoint,
            "filtros": filtros,
            "orden": orden,
            "limit": self.limite,
            "sujeto": {"id": usuario["id"], "rol": usuario["rol"]} if usuario else None,
        }
        self.firmador = URLSafeSerializer(
            current_app.config["SECRET_KEY"],
            salt="healthsync-keyset-v1",
            signer_kwargs={"digest_method": hashlib.sha256},
        )
        self.despues = None
        cursor = parametro("cursor")
        if cursor is not None:
            try:
                if not cursor or len(cursor) > 2048:
                    raise ValueError()
                datos = self.firmador.loads(cursor)
                if (
                    not isinstance(datos, dict)
                    or set(datos) != {"v", "contexto", "posicion"}
                    or type(datos["v"]) is not int
                    or datos["v"] != 1
                    or json.dumps(datos["contexto"], sort_keys=True)
                    != json.dumps(self.contexto, sort_keys=True)
                ):
                    raise ValueError()
                posicion = datos["posicion"]
                if not isinstance(posicion, list) or len(posicion) != len(tipos):
                    raise ValueError()
                self.despues = tuple(
                    self._valor(tipo, valor) for tipo, valor in zip(tipos, posicion)
                )
            except (BadData, ValueError, TypeError, KeyError, OverflowError):
                abort(
                    400, description="Cursor inválido o incompatible con este listado."
                )

    @staticmethod
    def _valor(tipo, valor):
        if tipo == "id":
            if type(valor) is not int or not 1 <= valor <= 2**64 - 1:
                raise ValueError()
        elif tipo == "nombre":
            if not isinstance(valor, str) or not 0 <= len(valor) <= 120:
                raise ValueError()
        elif tipo == "fecha":
            if not isinstance(valor, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", valor
            ):
                raise ValueError()
            valor = datetime.fromisoformat(valor)
            if valor.year < 1000:
                raise ValueError()
        else:
            raise ValueError()
        return valor

    def respuesta(self, filas, posicion):
        items = filas[: self.limite]
        hay_mas = len(filas) > self.limite
        siguiente = None
        if hay_mas:
            valores = [
                (
                    valor.isoformat(timespec="seconds")
                    if isinstance(valor, datetime)
                    else valor
                )
                for valor in posicion(items[-1])
            ]
            siguiente = self.firmador.dumps(
                {"v": 1, "contexto": self.contexto, "posicion": valores}
            )
        return {"items": items, "next_cursor": siguiente, "has_more": hay_mas}
