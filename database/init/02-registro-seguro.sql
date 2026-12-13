ALTER TABLE cuentas ADD COLUMN nacimiento DATE NULL;
CREATE TABLE IF NOT EXISTS documentos_profesional (
 cuenta_id BIGINT UNSIGNED PRIMARY KEY,
 ruta_privada VARCHAR(255) NOT NULL,
 tipo VARCHAR(80) NOT NULL,
 tamano BIGINT NOT NULL,
 estado_revision VARCHAR(20) NOT NULL DEFAULT 'pendiente',
 revisado_por BIGINT UNSIGNED NULL,
 motivo TEXT NULL,
 creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 revisado_en TIMESTAMP NULL,
 FOREIGN KEY (cuenta_id) REFERENCES cuentas(id),
 FOREIGN KEY (revisado_por) REFERENCES cuentas(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
