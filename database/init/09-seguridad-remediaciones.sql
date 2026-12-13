-- Tablas y columnas para remediaciones de seguridad (HS-02, HS-03, HS-07).

CREATE TABLE IF NOT EXISTS intentos_ingreso (
    clave           VARCHAR(320) PRIMARY KEY,
    fallos          INT          NOT NULL DEFAULT 0,
    bloqueado_hasta DATETIME     NULL,
    actualizado_en  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

ALTER TABLE cuentas ADD COLUMN sesion_version INT NOT NULL DEFAULT 1;
ALTER TABLE cuentas ADD COLUMN verificado_correo BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE cuentas ADD COLUMN token_verificacion VARCHAR(64) NULL;
ALTER TABLE cuentas ADD COLUMN token_expira_en DATETIME NULL;
ALTER TABLE cuentas ADD COLUMN codigo_referido_pendiente VARCHAR(32) NULL;
