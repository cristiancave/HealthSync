"""Servicios transaccionales de referidos, premium y créditos."""

import secrets
from flask import abort, current_app

from .db import conexion, consultar, ejecutar
from .reglas_negocio import extender_premium, huella


def _generar_codigo_referido() -> str:
    """Genera un código de referido criptográficamente aleatorio (no predecible)."""
    return f"HS{secrets.token_hex(5).upper()}"


def inicializar_cuenta(cuenta_id):
    ejecutar(
        "INSERT IGNORE INTO cuenta_negocio (cuenta_id,codigo_referido) VALUES (%s,%s)",
        (cuenta_id, _generar_codigo_referido()),
    )
    ejecutar(
        "INSERT IGNORE INTO billeteras (cuenta_id,saldo) VALUES (%s,0)", (cuenta_id,)
    )


def acreditar_referido(nuevo_id, codigo):
    if codigo is None or codigo == "":
        return
    if not isinstance(codigo, str) or len(codigo.strip()) > 32:
        abort(400, description="Código de referido inválido.")
    referidor = consultar(
        "SELECT c.id,c.estado,c.rol FROM cuenta_negocio n JOIN cuentas c ON c.id=n.cuenta_id "
        "WHERE n.codigo_referido=%s FOR UPDATE",
        (codigo.strip().upper(),),
        uno=True,
    )
    if (
        not referidor
        or referidor["estado"] != "activo"
        or referidor["rol"] not in ("paciente", "profesional")
        or referidor["id"] == nuevo_id
    ):
        abort(
            400,
            description="El código debe pertenecer a otro paciente o profesional activo.",
        )
    puntos = current_app.config["PUNTOS_REFERIDO"]
    ejecutar(
        "INSERT INTO referidos (nuevo_usuario_id,referidor_id,puntos) VALUES (%s,%s,%s)",
        (nuevo_id, referidor["id"], puntos),
    )
    ejecutar(
        "UPDATE cuenta_negocio SET puntos=puntos+%s WHERE cuenta_id=%s",
        (puntos, referidor["id"]),
    )
    saldo = consultar(
        "SELECT puntos FROM cuenta_negocio WHERE cuenta_id=%s",
        (referidor["id"],),
        uno=True,
    )["puntos"]
    ejecutar(
        "INSERT INTO movimientos_puntos (cuenta_id,clave,tipo,puntos,saldo_resultante) VALUES (%s,%s,%s,%s,%s)",
        (referidor["id"], f"referido:{nuevo_id}", "referido", puntos, saldo),
    )


def canjear(cuenta_id, clave):
    conn = conexion()
    try:
        cuenta = consultar(
            "SELECT * FROM cuenta_negocio WHERE cuenta_id=%s FOR UPDATE",
            (cuenta_id,),
            uno=True,
        )
        anterior = consultar(
            "SELECT * FROM canjes_premium WHERE cuenta_id=%s AND clave_idempotencia=%s FOR UPDATE",
            (cuenta_id, clave),
            uno=True,
        )
        if anterior:
            conn.rollback()
            return anterior
        costo = current_app.config["COSTO_PREMIUM_PUNTOS"]
        if cuenta["puntos"] < costo:
            abort(409, description="No tienes puntos suficientes para el canje.")
        ahora = consultar("SELECT UTC_TIMESTAMP() AS ahora", uno=True)["ahora"]
        hasta = extender_premium(
            cuenta["premium_hasta"], ahora, current_app.config["DIAS_PREMIUM"]
        )
        restantes = cuenta["puntos"] - costo
        ejecutar(
            "UPDATE cuenta_negocio SET puntos=%s,premium_hasta=%s WHERE cuenta_id=%s",
            (restantes, hasta, cuenta_id),
        )
        canje_id = ejecutar(
            "INSERT INTO canjes_premium (cuenta_id,clave_idempotencia,puntos_usados,puntos_restantes,premium_hasta) "
            "VALUES (%s,%s,%s,%s,%s)",
            (cuenta_id, clave, costo, restantes, hasta),
        )
        ejecutar(
            "INSERT INTO movimientos_puntos (cuenta_id,clave,tipo,puntos,saldo_resultante) VALUES (%s,%s,%s,%s,%s)",
            (cuenta_id, f"canje:{canje_id}", "canje_premium", -costo, restantes),
        )
        conn.commit()
        return {
            "id": canje_id,
            "puntos_usados": costo,
            "puntos_restantes": restantes,
            "premium_hasta": hasta,
        }
    except Exception:
        conn.rollback()
        raise


def perfil_referidos(cuenta_id):
    datos = consultar(
        "SELECT codigo_referido AS codigo,puntos,premium_hasta, "
        "(premium_hasta>UTC_TIMESTAMP()) AS premium_activo FROM cuenta_negocio WHERE cuenta_id=%s",
        (cuenta_id,),
        uno=True,
    )
    datos["premium_activo"] = bool(datos["premium_activo"])
    datos["premium_hasta"] = (
        datos["premium_hasta"].isoformat() + "Z" if datos["premium_hasta"] else None
    )
    datos.update(
        valor_referido=current_app.config["PUNTOS_REFERIDO"],
        costo_premium=current_app.config["COSTO_PREMIUM_PUNTOS"],
        dias_premium=current_app.config["DIAS_PREMIUM"],
    )
    datos["referidos"] = consultar(
        "SELECT id,puntos,creado_en FROM referidos WHERE referidor_id=%s ORDER BY id DESC",
        (cuenta_id,),
    )
    datos["movimientos"] = consultar(
        "SELECT tipo,puntos,saldo_resultante,creado_en FROM movimientos_puntos "
        "WHERE cuenta_id=%s ORDER BY id DESC LIMIT 100",
        (cuenta_id,),
    )
    return datos


def perfil_creditos(cuenta_id):
    datos = consultar(
        "SELECT saldo FROM billeteras WHERE cuenta_id=%s", (cuenta_id,), uno=True
    )
    datos["saldo"] = str(datos["saldo"])
    datos["movimientos"] = consultar(
        "SELECT a.id,a.importe,a.saldo_resultante,a.creado_en,o.tipo,o.id AS operacion_id "
        "FROM asientos_credito a JOIN operaciones_credito o ON o.id=a.operacion_id "
        "WHERE a.cuenta_id=%s ORDER BY a.id DESC LIMIT 100",
        (cuenta_id,),
    )
    return datos


def sembrar_negocio(cursor, cuentas_semilla):
    cursor.execute("SELECT id FROM cuentas")
    for (cuenta_id,) in cursor.fetchall():
        cursor.execute(
            "INSERT IGNORE INTO cuenta_negocio (cuenta_id,codigo_referido) VALUES (%s,%s)",
            (cuenta_id, _generar_codigo_referido()),
        )
        cursor.execute(
            "INSERT IGNORE INTO billeteras (cuenta_id,saldo) VALUES (%s,0)",
            (cuenta_id,),
        )
    for email in cuentas_semilla:
        cursor.execute("SELECT id,rol FROM cuentas WHERE email=%s", (email,))
        fila = cursor.fetchone()
        if not fila:
            continue
        cuenta_id, rol = fila
        cursor.execute(
            "SELECT id FROM operaciones_credito WHERE actor_id=%s AND tipo='saldo_inicial' AND clave_idempotencia='semilla-v1'",
            (cuenta_id,),
        )
        if not cursor.fetchone():
            cursor.execute(
                "UPDATE billeteras SET saldo=saldo+100 WHERE cuenta_id=%s", (cuenta_id,)
            )
            cursor.execute(
                "INSERT INTO operaciones_credito (actor_id,tipo,clave_idempotencia,huella,importe) VALUES (%s,'saldo_inicial','semilla-v1',%s,100)",
                (cuenta_id, huella({"semilla": "v1", "importe": "100.00"})),
            )
            operacion_id = cursor.lastrowid
            cursor.execute(
                "SELECT saldo FROM billeteras WHERE cuenta_id=%s", (cuenta_id,)
            )
            saldo = cursor.fetchone()[0]
            cursor.execute(
                "INSERT INTO asientos_credito (operacion_id,cuenta_id,importe,saldo_resultante) VALUES (%s,%s,100,%s)",
                (operacion_id, cuenta_id, saldo),
            )
        if rol in ("paciente", "profesional"):
            clave = f"semilla-puntos:{cuenta_id}"
            cursor.execute("SELECT id FROM movimientos_puntos WHERE clave=%s", (clave,))
            if not cursor.fetchone():
                cursor.execute(
                    "UPDATE cuenta_negocio SET puntos=puntos+100 WHERE cuenta_id=%s",
                    (cuenta_id,),
                )
                cursor.execute(
                    "SELECT puntos FROM cuenta_negocio WHERE cuenta_id=%s", (cuenta_id,)
                )
                puntos = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO movimientos_puntos (cuenta_id,clave,tipo,puntos,saldo_resultante) VALUES (%s,%s,'semilla_demostracion',100,%s)",
                    (cuenta_id, clave, puntos),
                )


def transferir(actor_id, destinatario, importe, clave):
    from decimal import Decimal

    if not isinstance(destinatario, str) or not 3 <= len(destinatario.strip()) <= 254:
        abort(400, description="Indica el correo del destinatario.")
    email = destinatario.strip().lower()
    firma = huella({"destinatario": email, "importe": str(importe)})
    conn = conexion()
    try:
        destino = consultar("SELECT id FROM cuentas WHERE email=%s", (email,), uno=True)
        if not destino or destino["id"] == actor_id:
            abort(400, description="El destinatario debe ser otra cuenta registrada.")
        ids = sorted([actor_id, destino["id"]])
        cuentas = consultar(
            "SELECT id,estado FROM cuentas WHERE id IN (%s,%s) ORDER BY id FOR UPDATE",
            tuple(ids),
        )
        anterior = consultar(
            "SELECT * FROM operaciones_credito WHERE actor_id=%s AND tipo='transferencia' AND clave_idempotencia=%s FOR UPDATE",
            (actor_id, clave),
            uno=True,
        )
        if anterior:
            if anterior["huella"] != firma:
                abort(409, description="La clave ya corresponde a otra transferencia.")
            asiento = consultar(
                "SELECT saldo_resultante FROM asientos_credito WHERE operacion_id=%s AND cuenta_id=%s FOR UPDATE",
                (anterior["id"], actor_id),
                uno=True,
            )
            conn.rollback()
            return {
                "operacion_id": anterior["id"],
                "importe": str(anterior["importe"]),
                "destinatario": email,
                "saldo_resultante": str(asiento["saldo_resultante"]),
            }
        if len(cuentas) != 2 or any(c["estado"] != "activo" for c in cuentas):
            abort(409, description="Ambas cuentas deben estar activas para transferir.")
        filas = consultar(
            "SELECT cuenta_id,saldo FROM billeteras WHERE cuenta_id IN (%s,%s) ORDER BY cuenta_id FOR UPDATE",
            tuple(ids),
        )
        saldos = {fila["cuenta_id"]: fila["saldo"] for fila in filas}
        if saldos[actor_id] < importe:
            abort(409, description="Saldo insuficiente para transferir.")
        if saldos[destino["id"]] + importe > Decimal("999999999999.99"):
            abort(
                409, description="La cuenta de destino alcanzó el límite de créditos."
            )
        saldos[actor_id] -= importe
        saldos[destino["id"]] += importe
        operacion_id = ejecutar(
            "INSERT INTO operaciones_credito (actor_id,tipo,clave_idempotencia,huella,destinatario_id,importe) VALUES (%s,'transferencia',%s,%s,%s,%s)",
            (actor_id, clave, firma, destino["id"], importe),
        )
        for cuenta_id in ids:
            ejecutar(
                "UPDATE billeteras SET saldo=%s WHERE cuenta_id=%s",
                (saldos[cuenta_id], cuenta_id),
            )
            ejecutar(
                "INSERT INTO asientos_credito (operacion_id,cuenta_id,importe,saldo_resultante) VALUES (%s,%s,%s,%s)",
                (
                    operacion_id,
                    cuenta_id,
                    -importe if cuenta_id == actor_id else importe,
                    saldos[cuenta_id],
                ),
            )
        conn.commit()
        return {
            "operacion_id": operacion_id,
            "importe": str(importe),
            "destinatario": email,
            "saldo_resultante": str(saldos[actor_id]),
        }
    except Exception:
        conn.rollback()
        raise
