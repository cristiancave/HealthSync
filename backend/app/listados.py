"""Consultas acotadas de listados; cada página solo expone sus campos necesarios."""

from .aprobaciones import documento_completo
from .consultas import serializar
from .db import consultar


def sql_directorio(q, despues=None, limite=21):
    sql = (
        "SELECT id,nombre,rol FROM cuentas WHERE rol='profesional' AND estado='activo'"
    )
    parametros = []
    if q:
        sql += " AND nombre LIKE %s"
        parametros.append(f"%{q}%")
    if despues:
        sql += " AND (nombre>%s OR (nombre=%s AND id>%s))"
        parametros += [despues[0], despues[0], despues[1]]
    return sql + " ORDER BY nombre ASC,id ASC LIMIT %s", (*parametros, limite)


def directorio(pagina, q):
    filas = consultar(*sql_directorio(q, pagina.despues, pagina.limite + 1))
    return pagina.respuesta(filas, lambda fila: (fila["nombre"], fila["id"]))


def sql_solicitudes(estado, q, despues=None, limite=21):
    sql = (
        "SELECT c.id,c.nombre,c.email,c.nacimiento,c.estado,c.creado_en,d.ruta_privada,d.tipo,"
        "d.tamano,d.estado_revision,d.motivo,d.revisado_en FROM cuentas c "
        "LEFT JOIN documentos_profesional d ON d.cuenta_id=c.id "
        "WHERE c.rol='profesional' AND c.estado=%s"
    )
    parametros = [estado]
    if q:
        sql += " AND (c.nombre LIKE %s OR c.email LIKE %s)"
        parametros += [f"%{q}%", f"%{q}%"]
    if despues:
        sql += " AND c.id>%s"
        parametros.append(despues[0])
    return sql + " ORDER BY c.id ASC LIMIT %s", (*parametros, limite)


def solicitudes(pagina, estado, q):
    filas = consultar(*sql_solicitudes(estado, q, pagina.despues, pagina.limite + 1))
    resultado = pagina.respuesta(filas, lambda fila: (fila["id"],))
    for fila in resultado["items"]:
        fila["completa"] = documento_completo(
            fila, fila if fila["ruta_privada"] else None
        )
        fila["tiene_documento"] = bool(fila.pop("ruta_privada"))
        fila["nacimiento"] = (
            fila["nacimiento"].isoformat() if fila["nacimiento"] else None
        )
    return resultado


def sql_consultas(usuario, estado=None, despues=None, limite=21):
    sql = (
        "SELECT c.id,c.paciente_id,c.costo,c.estado,d.profesional_id,d.inicio,d.fin,"
        "p.nombre AS paciente_nombre,r.nombre AS profesional_nombre FROM consultas c "
        "JOIN disponibilidades d ON d.id=c.disponibilidad_id "
        "JOIN cuentas p ON p.id=c.paciente_id JOIN cuentas r ON r.id=d.profesional_id "
    )
    sql += (
        "WHERE c.paciente_id=%s"
        if usuario["rol"] == "paciente"
        else "WHERE d.profesional_id=%s"
    )
    parametros = [usuario["id"]]
    if estado:
        sql += " AND c.estado=%s"
        parametros.append(estado)
    if despues:
        sql += " AND (d.inicio<%s OR (d.inicio=%s AND c.id<%s))"
        parametros += [despues[0], despues[0], despues[1]]
    return sql + " ORDER BY d.inicio DESC,c.id DESC LIMIT %s", (*parametros, limite)


def consultas_propias(pagina, usuario, estado):
    filas = consultar(
        *sql_consultas(usuario, estado, pagina.despues, pagina.limite + 1)
    )
    resultado = pagina.respuesta(filas, lambda fila: (fila["inicio"], fila["id"]))
    serializar(resultado["items"])
    return resultado


def sql_disponibilidades(profesional_id=None, despues=None, limite=21):
    indice = (
        " USE INDEX (ix_disponibilidad_prof_inicio_id)"
        if profesional_id is not None
        else ""
    )
    sql = (
        "SELECT d.id,d.profesional_id,d.inicio,d.fin,d.costo,p.nombre AS profesional_nombre "
        f"FROM disponibilidades d{indice} JOIN cuentas p ON p.id=d.profesional_id "
        "WHERE p.estado='activo' AND d.inicio>UTC_TIMESTAMP() "
        "AND NOT EXISTS (SELECT 1 FROM consultas c WHERE c.disponibilidad_id=d.id)"
    )
    parametros = []
    if profesional_id is not None:
        sql += " AND d.profesional_id=%s"
        parametros.append(profesional_id)
    if despues:
        sql += " AND (d.inicio>%s OR (d.inicio=%s AND d.id>%s))"
        parametros += [despues[0], despues[0], despues[1]]
    return sql + " ORDER BY d.inicio ASC,d.id ASC LIMIT %s", (*parametros, limite)


def disponibilidades(pagina, profesional_id):
    filas = consultar(
        *sql_disponibilidades(profesional_id, pagina.despues, pagina.limite + 1)
    )
    resultado = pagina.respuesta(filas, lambda fila: (fila["inicio"], fila["id"]))
    serializar(resultado["items"])
    return resultado
