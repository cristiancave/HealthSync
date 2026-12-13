"""Outbox durable con leases y reintentos ante errores SMTP."""

import hashlib
from uuid import uuid4

from .correo import enviar
from .alertas import aviso_autorizado
from .db import conexion, consultar, ejecutar


def despachar(limite=25):
    enviados = 0
    for _ in range(limite):
        conn = conexion()
        try:
            ejecutar(
                "UPDATE notificaciones SET estado='agotado',lease_token=NULL "
                "WHERE estado IN ('pendiente','procesando') AND intentos>=10 "
                "AND disponible_en<=UTC_TIMESTAMP()"
            )
            conn.commit()
            fila = consultar(
                "SELECT * FROM notificaciones WHERE estado IN ('pendiente','procesando') "
                "AND intentos<10 AND disponible_en<=UTC_TIMESTAMP() ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED",
                uno=True,
            )
            if not fila:
                conn.rollback()
                break
            token = str(uuid4())
            ejecutar(
                "UPDATE notificaciones SET estado='procesando', intentos=intentos+1,lease_token=%s, "
                "disponible_en=DATE_ADD(UTC_TIMESTAMP(),INTERVAL 2 MINUTE) WHERE id=%s",
                (token, fila["id"]),
            )
            conn.commit()
            if not aviso_autorizado(fila["id"]):
                ejecutar(
                    "UPDATE notificaciones SET estado='cancelada',lease_token=NULL WHERE id=%s AND lease_token=%s",
                    (fila["id"], token),
                )
                conn.commit()
                continue
            conn.commit()
            identificador = hashlib.sha256(fila["clave"].encode()).hexdigest()
            exito = enviar(
                fila["destinatario"],
                fila["asunto"],
                fila["cuerpo"],
                mensaje_id=f"<{identificador}@healthsync.test>",
            )
            if exito:
                ejecutar(
                    "UPDATE notificaciones SET estado='enviado', enviado_en=UTC_TIMESTAMP(),lease_token=NULL "
                    "WHERE id=%s AND lease_token=%s",
                    (fila["id"], token),
                )
                enviados += 1
            else:
                ejecutar(
                    "UPDATE notificaciones SET estado=IF(intentos>=10,'agotado','pendiente'),lease_token=NULL, "
                    "disponible_en=DATE_ADD(UTC_TIMESTAMP(),INTERVAL 1 MINUTE) WHERE id=%s AND lease_token=%s",
                    (fila["id"], token),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return enviados
