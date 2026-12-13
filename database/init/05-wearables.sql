CREATE TABLE IF NOT EXISTS dispositivos (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    paciente_id BIGINT UNSIGNED NOT NULL UNIQUE,
    identificador VARCHAR(80) NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paciente_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS metricas (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    dispositivo_id BIGINT UNSIGNED NOT NULL,
    id_fuente VARCHAR(100) NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    valor DECIMAL(12,3) NOT NULL,
    unidad VARCHAR(20) NOT NULL,
    tomada_en DATETIME NOT NULL,
    importada_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_metrica_tiempo (dispositivo_id,tipo,tomada_en),
    INDEX ix_metrica_ultima (dispositivo_id,tipo,tomada_en,id),
    FOREIGN KEY (dispositivo_id) REFERENCES dispositivos(id)
) ENGINE=InnoDB;
