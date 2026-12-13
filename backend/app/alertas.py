"""Configuración privada, evaluación y autorización vigente de avisos."""

from flask import abort
from .db import conexion, consultar, ejecutar, ejecutar_con_reintento
from .alertas_dominio import validar_umbral, evaluar
from .consultas import serializar


def configurar(paciente_id, datos, alerta_id=None):
    try:
        umbral = validar_umbral(
            datos.get("tipo"), datos.get("operador"), datos.get("umbral")
        )
    except ValueError as error:
        abort(400, description=str(error))
    activa = datos.get("activa", True)
    autorizar = datos.get("autorizar_profesional", False)
    profesional_id = datos.get("profesional_id")
    if not isinstance(activa, bool) or not isinstance(autorizar, bool):
        abort(400, description="Los permisos y el estado deben ser booleanos.")
    if profesional_id is not None and (
        isinstance(profesional_id, bool) or not isinstance(profesional_id, int)
    ):
        abort(400, description="Profesional inválido.")
    if autorizar and profesional_id is None:
        abort(400, description="Selecciona un profesional para autorizar sus avisos.")
    conn = conexion()
    try:
        if profesional_id is not None:
            pro = consultar(
                "SELECT id FROM cuentas WHERE id=%s AND rol='profesional' AND estado='activo'",
                (profesional_id,),
                uno=True,
            )
            if not pro:
                abort(400, description="El profesional vinculado debe estar activo.")
        campos = (
            datos["tipo"],
            datos["operador"],
            umbral,
            activa,
            profesional_id,
            autorizar,
        )
        if alerta_id is None:
            consultar(
                "SELECT id FROM cuentas WHERE id=%s FOR UPDATE",
                (paciente_id,),
                uno=True,
            )
            total = len(
                consultar(
                    "SELECT id FROM alertas WHERE paciente_id=%s FOR UPDATE",
                    (paciente_id,),
                )
            )
            if total >= 20:
                abort(409, description="Puedes configurar hasta veinte alertas.")
            alerta_id = ejecutar(
                "INSERT INTO alertas (tipo,operador,umbral,activa,profesional_id,autorizar_profesional,paciente_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (*campos, paciente_id),
            )
        else:
            actual = consultar(
                "SELECT paciente_id FROM alertas WHERE id=%s FOR UPDATE",
                (alerta_id,),
                uno=True,
            )
            if not actual:
                abort(404, description="Alerta no encontrada.")
            if actual["paciente_id"] != paciente_id:
                abort(403, description="Solo puedes cambiar tus alertas.")
            ejecutar(
                "UPDATE alertas SET tipo=%s,operador=%s,umbral=%s,activa=%s,profesional_id=%s,autorizar_profesional=%s,"
                "version=version+1,disparada=FALSE,ultimo_metrica_id=NULL WHERE id=%s",
                (*campos, alerta_id),
            )
        conn.commit()
        return {"id": alerta_id}
    except Exception:
        conn.rollback()
        raise


def propias(paciente_id):
    filas = consultar(
        "SELECT a.*,p.nombre AS profesional_nombre FROM alertas a LEFT JOIN cuentas p ON p.id=a.profesional_id "
        "WHERE a.paciente_id=%s ORDER BY a.id DESC",
        (paciente_id,),
    )
    eventos = consultar(
        "SELECT e.*,a.tipo,m.valor,m.unidad,m.tomada_en FROM eventos_alerta e JOIN alertas a ON a.id=e.alerta_id "
        "JOIN metricas m ON m.id=e.metrica_id WHERE a.paciente_id=%s ORDER BY e.id DESC LIMIT 100",
        (paciente_id,),
    )
    return {"alertas": serializar(filas), "eventos": serializar(eventos)}


def encolar(alerta, evento_id, receptor, profesional):
    notificacion_id = ejecutar(
        "INSERT INTO notificaciones (clave,destinatario,asunto,cuerpo) VALUES (%s,%s,%s,%s)",
        (
            f"alerta:{evento_id}:{receptor['id']}",
            receptor["email"],
            "HealthSync: hay un aviso de salud",
            f"Hay un aviso ficticio de salud registrado con referencia #{evento_id}. Consulta HealthSync para revisar el detalle autorizado.",
        ),
    )
    ejecutar(
        "INSERT INTO contexto_notificacion (notificacion_id,alerta_id,evento_id,receptor_id,profesional,version) VALUES (%s,%s,%s,%s,%s,%s)",
        (
            notificacion_id,
            alerta["id"],
            evento_id,
            receptor["id"],
            profesional,
            alerta["version"],
        ),
    )


def evaluar_una(alerta_id):
    conn = conexion()
    try:
        alerta = consultar(
            "SELECT a.* FROM alertas a JOIN cuentas c ON c.id=a.paciente_id "
            "WHERE a.id=%s AND a.activa=TRUE AND c.estado='activo' FOR UPDATE",
            (alerta_id,),
            uno=True,
        )
        if not alerta:
            conn.rollback()
            return 0
        cursor = (
            consultar(
                "SELECT tomada_en FROM metricas WHERE id=%s",
                (alerta["ultimo_metrica_id"],),
                uno=True,
            )
            if alerta["ultimo_metrica_id"]
            else None
        )
        base = (
            "SELECT m.* FROM metricas m JOIN dispositivos d ON d.id=m.dispositivo_id WHERE d.paciente_id=%s "
            "AND m.tipo=%s AND m.tomada_en>=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 2 DAY) "
        )
        params = (alerta["paciente_id"], alerta["tipo"])
        if cursor:
            lecturas = consultar(
                base + "AND (m.tomada_en>%s OR (m.tomada_en=%s AND m.id>%s)) "
                "ORDER BY m.tomada_en,m.id LIMIT 1000 FOR UPDATE",
                (
                    *params,
                    cursor["tomada_en"],
                    cursor["tomada_en"],
                    alerta["ultimo_metrica_id"],
                ),
            )
        else:
            lecturas = consultar(
                base + "ORDER BY m.tomada_en DESC,m.id DESC LIMIT 1 FOR UPDATE", params
            )
        disparada = bool(alerta["disparada"])
        episodio = alerta["episodio"]
        nuevos = 0
        for lectura in lecturas:
            disparada, nuevo = evaluar(
                alerta["operador"], alerta["umbral"], lectura["valor"], disparada
            )
            episodio += int(nuevo)
            ejecutar(
                "UPDATE alertas SET disparada=%s,ultimo_metrica_id=%s,episodio=%s WHERE id=%s",
                (disparada, lectura["id"], episodio, alerta_id),
            )
            if nuevo:
                evento_id = ejecutar(
                    "INSERT INTO eventos_alerta (alerta_id,version,episodio,metrica_id) VALUES (%s,%s,%s,%s)",
                    (alerta_id, alerta["version"], episodio, lectura["id"]),
                )
                paciente = consultar(
                    "SELECT id,email FROM cuentas WHERE id=%s",
                    (alerta["paciente_id"],),
                    uno=True,
                )
                encolar(alerta, evento_id, paciente, False)
                if alerta["autorizar_profesional"] and alerta["profesional_id"]:
                    profesional = consultar(
                        "SELECT id,email FROM cuentas WHERE id=%s AND rol='profesional' AND estado='activo'",
                        (alerta["profesional_id"],),
                        uno=True,
                    )
                    if profesional:
                        encolar(alerta, evento_id, profesional, True)
                nuevos += 1
        conn.commit()
        return nuevos
    except Exception:
        conn.rollback()
        raise


def monitorear():
    ids = consultar("SELECT id FROM alertas WHERE activa=TRUE ORDER BY id")
    conexion().rollback()
    return sum(
        ejecutar_con_reintento(lambda aid=fila["id"]: evaluar_una(aid))
        for fila in ids
    )


def aviso_autorizado(notificacion_id):
    contexto = consultar(
        "SELECT n.*,a.activa,a.version AS version_actual,a.autorizar_profesional,a.profesional_id,"
        "c.estado AS estado_receptor,p.estado AS estado_paciente FROM contexto_notificacion n "
        "JOIN alertas a ON a.id=n.alerta_id JOIN cuentas c ON c.id=n.receptor_id "
        "JOIN cuentas p ON p.id=a.paciente_id WHERE n.notificacion_id=%s",
        (notificacion_id,),
        uno=True,
    )
    if not contexto:
        return True
    return (
        bool(contexto["activa"])
        and contexto["version"] == contexto["version_actual"]
        and contexto["estado_paciente"] == "activo"
        and contexto["estado_receptor"] == "activo"
        and (
            not contexto["profesional"]
            or (
                contexto["autorizar_profesional"]
                and contexto["receptor_id"] == contexto["profesional_id"]
            )
        )
    )
