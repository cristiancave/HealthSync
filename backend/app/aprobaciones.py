"""Decisiones sobre solicitudes profesionales y su auditoría transaccional."""

from pathlib import Path

from flask import abort, current_app

from .db import conexion, consultar, ejecutar


def documento_completo(cuenta, documento):
    if not cuenta.get("nacimiento") or not documento:
        return False
    if documento["estado_revision"] != "pendiente":
        return False
    raiz = Path(current_app.config["DOCUMENTOS_DIR"]).resolve()
    ruta = Path(documento["ruta_privada"]).resolve()
    return (
        ruta.is_relative_to(raiz)
        and ruta.is_file()
        and documento["tipo"] in ("image/jpeg", "image/png")
        and ruta.stat().st_size == documento["tamano"]
        and documento["tamano"] > 0
    )


def decidir(cuenta_id, actor_id=None, origen="robot", motivo=None):
    conn = conexion()
    try:
        cuenta = consultar(
            "SELECT * FROM cuentas WHERE id=%s FOR UPDATE", (cuenta_id,), uno=True
        )
        if not cuenta or cuenta["rol"] != "profesional":
            abort(404, description="Solicitud no encontrada.")
        if cuenta["estado"] != "pendiente":
            conn.rollback()
            return False
        documento = consultar(
            "SELECT * FROM documentos_profesional WHERE cuenta_id=%s FOR UPDATE",
            (cuenta_id,),
            uno=True,
        )
        rechazo = motivo is not None
        if not rechazo and not documento_completo(cuenta, documento):
            conn.rollback()
            if origen == "robot":
                return False
            abort(
                409,
                description="La solicitud no tiene nacimiento y documento válido completo.",
            )
        estado = "rechazado" if rechazo else "activo"
        decision = "rechazado" if rechazo else "aprobado"
        ejecutar("UPDATE cuentas SET estado=%s WHERE id=%s", (estado, cuenta_id))
        ejecutar(
            "UPDATE documentos_profesional SET estado_revision=%s, revisado_por=%s, motivo=%s, "
            "revisado_en=UTC_TIMESTAMP() WHERE cuenta_id=%s",
            (decision, actor_id, motivo, cuenta_id),
        )
        ejecutar(
            "INSERT INTO auditoria_aprobaciones (cuenta_id,actor_id,origen,decision,motivo) "
            "VALUES (%s,%s,%s,%s,%s)",
            (cuenta_id, actor_id, origen, decision, motivo),
        )
        if not rechazo:
            ejecutar(
                "INSERT INTO notificaciones (clave,destinatario,asunto,cuerpo) VALUES (%s,%s,%s,%s)",
                (
                    f"activacion:{cuenta_id}",
                    cuenta["email"],
                    "Tu cuenta profesional está activa",
                    "Tu solicitud profesional fue aprobada. Ya puedes ingresar a HealthSync.",
                ),
            )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise


def aprobar_pendientes(limite=100):
    aprobados = 0
    ultimo_id = 0
    while aprobados < limite:
        ids = consultar(
            "SELECT c.id FROM cuentas c JOIN documentos_profesional d ON d.cuenta_id=c.id "
            "WHERE c.rol='profesional' AND c.estado='pendiente' AND c.nacimiento IS NOT NULL "
            "AND d.estado_revision='pendiente' AND c.id>%s ORDER BY c.id LIMIT %s",
            (ultimo_id, limite),
        )
        conexion().rollback()
        if not ids:
            break
        for cuenta in ids:
            ultimo_id = cuenta["id"]
            aprobados += decidir(ultimo_id)
            if aprobados >= limite:
                break
    return aprobados
