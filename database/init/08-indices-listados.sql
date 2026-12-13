CREATE INDEX ix_cuentas_directorio ON cuentas (rol,estado,nombre,id);
CREATE INDEX ix_disponibilidad_inicio_id ON disponibilidades (inicio,id);
CREATE INDEX ix_disponibilidad_prof_inicio_id ON disponibilidades (profesional_id,inicio,id);
