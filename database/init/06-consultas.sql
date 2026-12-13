CREATE TABLE IF NOT EXISTS disponibilidades (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profesional_id BIGINT UNSIGNED NOT NULL,
    inicio DATETIME NOT NULL,
    fin DATETIME NOT NULL,
    costo DECIMAL(14,2) NOT NULL,
    CHECK (fin > inicio),
    FOREIGN KEY (profesional_id) REFERENCES cuentas(id),
    INDEX ix_disponibilidad (profesional_id,inicio,fin)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS consultas (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    disponibilidad_id BIGINT UNSIGNED NOT NULL UNIQUE,
    paciente_id BIGINT UNSIGNED NOT NULL,
    operacion_id BIGINT UNSIGNED NOT NULL UNIQUE,
    costo DECIMAL(14,2) NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'confirmada',
    consentimiento BOOLEAN NOT NULL DEFAULT FALSE,
    diagnostico TEXT NULL,
    notas TEXT NULL,
    iniciada_en DATETIME NULL,
    finalizada_en DATETIME NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (disponibilidad_id) REFERENCES disponibilidades(id),
    FOREIGN KEY (paciente_id) REFERENCES cuentas(id),
    FOREIGN KEY (operacion_id) REFERENCES operaciones_credito(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS mensajes_consulta (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    consulta_id BIGINT UNSIGNED NOT NULL,
    autor_id BIGINT UNSIGNED NOT NULL,
    clave_idempotencia VARCHAR(80) NOT NULL,
    texto TEXT NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_mensaje (consulta_id,autor_id,clave_idempotencia),
    FOREIGN KEY (consulta_id) REFERENCES consultas(id),
    FOREIGN KEY (autor_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS historial_consentimientos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    consulta_id BIGINT UNSIGNED NOT NULL,
    otorgado BOOLEAN NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (consulta_id) REFERENCES consultas(id)
) ENGINE=InnoDB;
