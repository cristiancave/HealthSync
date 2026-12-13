CREATE TABLE IF NOT EXISTS alertas (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    paciente_id BIGINT UNSIGNED NOT NULL,
    tipo VARCHAR(30) NOT NULL,
    operador VARCHAR(10) NOT NULL,
    umbral DECIMAL(12,3) NOT NULL,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    profesional_id BIGINT UNSIGNED NULL,
    autorizar_profesional BOOLEAN NOT NULL DEFAULT FALSE,
    version INT NOT NULL DEFAULT 1,
    disparada BOOLEAN NOT NULL DEFAULT FALSE,
    ultimo_metrica_id BIGINT UNSIGNED NULL,
    episodio INT NOT NULL DEFAULT 0,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paciente_id) REFERENCES cuentas(id),
    FOREIGN KEY (profesional_id) REFERENCES cuentas(id),
    INDEX ix_alertas_activas (activa,paciente_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS eventos_alerta (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    alerta_id BIGINT UNSIGNED NOT NULL,
    version INT NOT NULL,
    episodio INT NOT NULL,
    metrica_id BIGINT UNSIGNED NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_evento_episodio (alerta_id,version,episodio),
    FOREIGN KEY (alerta_id) REFERENCES alertas(id),
    FOREIGN KEY (metrica_id) REFERENCES metricas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS contexto_notificacion (
    notificacion_id BIGINT UNSIGNED PRIMARY KEY,
    alerta_id BIGINT UNSIGNED NOT NULL,
    evento_id BIGINT UNSIGNED NOT NULL,
    receptor_id BIGINT UNSIGNED NOT NULL,
    profesional BOOLEAN NOT NULL,
    version INT NOT NULL,
    FOREIGN KEY (notificacion_id) REFERENCES notificaciones(id),
    FOREIGN KEY (alerta_id) REFERENCES alertas(id),
    FOREIGN KEY (evento_id) REFERENCES eventos_alerta(id),
    FOREIGN KEY (receptor_id) REFERENCES cuentas(id)
) ENGINE=InnoDB;
