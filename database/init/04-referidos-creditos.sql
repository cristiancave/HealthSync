CREATE TABLE IF NOT EXISTS cuenta_negocio (
    cuenta_id BIGINT UNSIGNED PRIMARY KEY,
    codigo_referido VARCHAR(32) NOT NULL UNIQUE,
    puntos INT NOT NULL DEFAULT 0 CHECK (puntos >= 0),
    premium_hasta DATETIME NULL,
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS referidos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    nuevo_usuario_id BIGINT UNSIGNED NOT NULL UNIQUE,
    referidor_id BIGINT UNSIGNED NOT NULL,
    puntos INT NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (nuevo_usuario_id <> referidor_id),
    FOREIGN KEY (nuevo_usuario_id) REFERENCES cuentas(id),
    FOREIGN KEY (referidor_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS movimientos_puntos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    cuenta_id BIGINT UNSIGNED NOT NULL,
    clave VARCHAR(100) NOT NULL UNIQUE,
    tipo VARCHAR(30) NOT NULL,
    puntos INT NOT NULL,
    saldo_resultante INT NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS canjes_premium (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    cuenta_id BIGINT UNSIGNED NOT NULL,
    clave_idempotencia VARCHAR(80) NOT NULL,
    puntos_usados INT NOT NULL,
    puntos_restantes INT NOT NULL,
    premium_hasta DATETIME NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_canje (cuenta_id, clave_idempotencia),
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS billeteras (
    cuenta_id BIGINT UNSIGNED PRIMARY KEY,
    saldo DECIMAL(14,2) NOT NULL DEFAULT 0 CHECK (saldo >= 0),
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS operaciones_credito (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    actor_id BIGINT UNSIGNED NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    clave_idempotencia VARCHAR(80) NOT NULL,
    huella CHAR(64) NOT NULL,
    destinatario_id BIGINT UNSIGNED NULL,
    importe DECIMAL(14,2) NOT NULL CHECK (importe > 0),
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_operacion (actor_id, tipo, clave_idempotencia),
    FOREIGN KEY (actor_id) REFERENCES cuentas(id),
    FOREIGN KEY (destinatario_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS asientos_credito (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    operacion_id BIGINT UNSIGNED NOT NULL,
    cuenta_id BIGINT UNSIGNED NOT NULL,
    importe DECIMAL(14,2) NOT NULL,
    saldo_resultante DECIMAL(14,2) NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_asiento (operacion_id, cuenta_id),
    FOREIGN KEY (operacion_id) REFERENCES operaciones_credito(id),
    FOREIGN KEY (cuenta_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
