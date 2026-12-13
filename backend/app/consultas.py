"""Disponibilidad, agenda cobrada y atención escrita privada."""

from datetime import datetime, timedelta, timezone
from flask import abort, current_app
from .db import conexion, consultar, ejecutar
from .reglas_negocio import importe_creditos, huella
from . import wearables


def fecha_utc(valor):
    try:
        fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        if fecha.tzinfo is None:
            raise ValueError()
        return fecha.astimezone(timezone.utc).replace(tzinfo=None, microsecond=0)
    except (AttributeError, ValueError, TypeError):
        abort(400, description="Envía una fecha ISO con zona horaria.")


def serializar(filas):
    for fila in filas:
        for clave, valor in list(fila.items()):
            if isinstance(valor, datetime):
                fila[clave] = valor.isoformat() + "Z"
    return filas


def publicar(profesional_id, inicio):
    inicio = fecha_utc(inicio)
    minutos = current_app.config["CONSULTA_MINUTOS"]
    if not 1 <= minutos <= 240:
        abort(503, description="La duración configurada no es válida.")
    fin = inicio + timedelta(minutes=minutos)
    costo = importe_creditos(current_app.config["CONSULTA_COSTO"])
    conn = conexion()
    try:
        consultar(
            "SELECT id FROM cuentas WHERE id=%s FOR UPDATE", (profesional_id,), uno=True
        )
        ahora = consultar("SELECT UTC_TIMESTAMP() AS ahora", uno=True)["ahora"]
        if not ahora < inicio < ahora + timedelta(days=180):
            abort(
                400,
                description="Publica una franja futura dentro de los próximos 180 días.",
            )
        conflicto = consultar(
            "SELECT id FROM disponibilidades WHERE profesional_id=%s AND inicio<%s AND fin>%s LIMIT 1 FOR UPDATE",
            (profesional_id, fin, inicio),
            uno=True,
        )
        if conflicto:
            abort(409, description="La franja se superpone con otra disponibilidad.")
        id_franja = ejecutar(
            "INSERT INTO disponibilidades (profesional_id,inicio,fin,costo) VALUES (%s,%s,%s,%s)",
            (profesional_id, inicio, fin, costo),
        )
        conn.commit()
        return {
            "id": id_franja,
            "inicio": inicio.isoformat() + "Z",
            "fin": fin.isoformat() + "Z",
            "costo": str(costo),
        }
    except Exception:
        conn.rollback()
        raise


def reservar(paciente_id, disponibilidad_id, clave):
    if isinstance(disponibilidad_id, bool) or not isinstance(disponibilidad_id, int):
        abort(400, description="Selecciona una franja válida.")
    conn = conexion()
    try:
        preliminar = consultar(
            "SELECT profesional_id FROM disponibilidades WHERE id=%s",
            (disponibilidad_id,),
            uno=True,
        )
        if not preliminar:
            abort(404, description="Franja no encontrada.")
        ids = sorted([paciente_id, preliminar["profesional_id"]])
        cuentas = consultar(
            "SELECT id,rol,estado FROM cuentas WHERE id IN (%s,%s) ORDER BY id FOR UPDATE",
            tuple(ids),
        )
        if len(cuentas) != 2 or any(c["estado"] != "activo" for c in cuentas):
            abort(409, description="Los participantes deben estar activos.")
        franja = consultar(
            "SELECT * FROM disponibilidades WHERE id=%s FOR UPDATE",
            (disponibilidad_id,),
            uno=True,
        )
        firma = huella({"disponibilidad_id": disponibilidad_id})
        anterior = consultar(
            "SELECT * FROM operaciones_credito WHERE actor_id=%s AND tipo='consulta' AND clave_idempotencia=%s FOR UPDATE",
            (paciente_id, clave),
            uno=True,
        )
        if anterior:
            if anterior["huella"] != firma:
                abort(409, description="La clave ya fue utilizada con otra solicitud.")
            cita = consultar(
                "SELECT id,costo,estado FROM consultas WHERE operacion_id=%s FOR UPDATE",
                (anterior["id"],),
                uno=True,
            )
            conn.rollback()
            return cita
        ahora = consultar("SELECT UTC_TIMESTAMP() AS ahora", uno=True)["ahora"]
        if franja["inicio"] <= ahora:
            abort(409, description="La franja ya comenzó.")
        if consultar(
            "SELECT id FROM consultas WHERE disponibilidad_id=%s FOR UPDATE",
            (disponibilidad_id,),
            uno=True,
        ):
            abort(409, description="La franja ya fue reservada.")
        conflicto = consultar(
            "SELECT c.id FROM consultas c JOIN disponibilidades d ON d.id=c.disponibilidad_id "
            "WHERE c.paciente_id=%s AND d.inicio<%s AND d.fin>%s LIMIT 1 FOR UPDATE",
            (paciente_id, franja["fin"], franja["inicio"]),
            uno=True,
        )
        if conflicto:
            abort(409, description="Ya tienes otra consulta en ese horario.")
        billetera = consultar(
            "SELECT saldo FROM billeteras WHERE cuenta_id=%s FOR UPDATE",
            (paciente_id,),
            uno=True,
        )
        if billetera["saldo"] < franja["costo"]:
            abort(409, description="Saldo insuficiente para confirmar la consulta.")
        saldo = billetera["saldo"] - franja["costo"]
        operacion_id = ejecutar(
            "INSERT INTO operaciones_credito (actor_id,tipo,clave_idempotencia,huella,importe) VALUES (%s,'consulta',%s,%s,%s)",
            (paciente_id, clave, firma, franja["costo"]),
        )
        ejecutar(
            "UPDATE billeteras SET saldo=%s WHERE cuenta_id=%s", (saldo, paciente_id)
        )
        ejecutar(
            "INSERT INTO asientos_credito (operacion_id,cuenta_id,importe,saldo_resultante) VALUES (%s,%s,%s,%s)",
            (operacion_id, paciente_id, -franja["costo"], saldo),
        )
        cita_id = ejecutar(
            "INSERT INTO consultas (disponibilidad_id,paciente_id,operacion_id,costo) VALUES (%s,%s,%s,%s)",
            (disponibilidad_id, paciente_id, operacion_id, franja["costo"]),
        )
        conn.commit()
        return {"id": cita_id, "costo": str(franja["costo"]), "estado": "confirmada"}
    except Exception:
        conn.rollback()
        raise


def participante(cita_id, usuario, bloquear=False):
    if bloquear:
        previa = consultar(
            "SELECT disponibilidad_id FROM consultas WHERE id=%s", (cita_id,), uno=True
        )
        if not previa:
            abort(404, description="Consulta no encontrada.")
        franja = consultar(
            "SELECT profesional_id,inicio,fin FROM disponibilidades WHERE id=%s FOR UPDATE",
            (previa["disponibilidad_id"],),
            uno=True,
        )
        fila = consultar(
            "SELECT * FROM consultas WHERE id=%s FOR UPDATE", (cita_id,), uno=True
        )
        if fila:
            fila.update(franja)
    else:
        fila = consultar(
            "SELECT c.*,d.profesional_id,d.inicio,d.fin FROM consultas c JOIN disponibilidades d ON d.id=c.disponibilidad_id "
            "WHERE c.id=%s",
            (cita_id,),
            uno=True,
        )
    if not fila:
        abort(404, description="Consulta no encontrada.")
    if usuario["id"] not in (fila["paciente_id"], fila["profesional_id"]):
        abort(403, description="Solo los participantes pueden acceder a esta consulta.")
    return fila


def detalle(cita_id, usuario):
    fila = participante(cita_id, usuario)
    fila["mensajes"] = serializar(
        consultar(
            "SELECT m.id,m.autor_id,a.nombre AS autor,m.texto,m.creado_en FROM mensajes_consulta m "
            "JOIN cuentas a ON a.id=m.autor_id WHERE m.consulta_id=%s ORDER BY m.id LIMIT 1000",
            (cita_id,),
        )
    )
    return serializar([fila])[0]


def actuar(cita_id, usuario, accion, datos):
    conn = conexion()
    try:
        fila = participante(cita_id, usuario, True)
        profesional = usuario["id"] == fila["profesional_id"]
        if accion == "iniciar":
            if not profesional:
                abort(
                    403, description="Solo el profesional asignado inicia la consulta."
                )
            if fila["estado"] == "en_curso":
                conn.rollback()
                return {"estado": "en_curso"}
            ahora = consultar("SELECT UTC_TIMESTAMP() AS ahora", uno=True)["ahora"]
            if (
                fila["estado"] != "confirmada"
                or not fila["inicio"] <= ahora < fila["fin"]
            ):
                abort(
                    409,
                    description="La consulta solo puede iniciar dentro del horario reservado.",
                )
            ejecutar(
                "UPDATE consultas SET estado='en_curso',iniciada_en=UTC_TIMESTAMP() WHERE id=%s",
                (cita_id,),
            )
        elif accion == "consentimiento":
            if profesional:
                abort(403, description="Solo el paciente administra el consentimiento.")
            if fila["estado"] != "en_curso":
                abort(
                    409,
                    description="El consentimiento se modifica durante la atención.",
                )
            otorgado = datos.get("otorgado")
            if not isinstance(otorgado, bool):
                abort(400, description="Indica si otorgas o revocas el consentimiento.")
            if bool(fila["consentimiento"]) != otorgado:
                ejecutar(
                    "UPDATE consultas SET consentimiento=%s WHERE id=%s",
                    (otorgado, cita_id),
                )
                ejecutar(
                    "INSERT INTO historial_consentimientos (consulta_id,otorgado) VALUES (%s,%s)",
                    (cita_id, otorgado),
                )
        elif accion == "cerrar":
            if not profesional:
                abort(
                    403, description="Solo el profesional asignado cierra la consulta."
                )
            if fila["estado"] == "finalizada":
                conn.rollback()
                return {"estado": "finalizada"}
            if fila["estado"] != "en_curso":
                abort(409, description="La consulta no está en curso.")
            diagnostico, notas = datos.get("diagnostico"), datos.get("notas")
            if (
                not isinstance(diagnostico, str)
                or not 5 <= len(diagnostico.strip()) <= 2000
                or not isinstance(notas, str)
                or not 5 <= len(notas.strip()) <= 10000
            ):
                abort(
                    400,
                    description="Registra diagnóstico (5 a 2000 caracteres) y notas (5 a 10000).",
                )
            ejecutar(
                "UPDATE consultas SET estado='finalizada',consentimiento=FALSE,diagnostico=%s,notas=%s,finalizada_en=UTC_TIMESTAMP() WHERE id=%s",
                (diagnostico.strip(), notas.strip(), cita_id),
            )
        conn.commit()
        return {"mensaje": "Operación confirmada."}
    except Exception:
        conn.rollback()
        raise


def mensaje(cita_id, usuario, texto, clave):
    if not isinstance(texto, str) or not 1 <= len(texto.strip()) <= 4000:
        abort(400, description="El mensaje debe tener entre 1 y 4000 caracteres.")
    conn = conexion()
    try:
        fila = participante(cita_id, usuario, True)
        previo = consultar(
            "SELECT id,texto FROM mensajes_consulta WHERE consulta_id=%s AND autor_id=%s AND clave_idempotencia=%s FOR UPDATE",
            (cita_id, usuario["id"], clave),
            uno=True,
        )
        if previo:
            if previo["texto"] != texto.strip():
                abort(409, description="La clave ya corresponde a otro mensaje.")
            conn.rollback()
            return {"id": previo["id"]}
        if fila["estado"] != "en_curso":
            abort(409, description="Solo se envían mensajes durante la atención.")
        mensaje_id = ejecutar(
            "INSERT INTO mensajes_consulta (consulta_id,autor_id,clave_idempotencia,texto) VALUES (%s,%s,%s,%s)",
            (cita_id, usuario["id"], clave, texto.strip()),
        )
        conn.commit()
        return {"id": mensaje_id}
    except Exception:
        conn.rollback()
        raise


def metricas_consulta(cita_id, usuario):
    fila = participante(cita_id, usuario, True)
    if (
        usuario["id"] != fila["profesional_id"]
        or fila["estado"] != "en_curso"
        or not fila["consentimiento"]
    ):
        abort(
            403,
            description="El acceso requiere profesional asignado, consulta en curso y consentimiento vigente.",
        )
    metricas = wearables.historial(fila["paciente_id"])
    conexion().rollback()
    return metricas
