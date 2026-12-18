-- TID-A3 | PostgreSQL | esquema nuevo; no elimina objetos existentes

BEGIN;

CREATE SCHEMA lacteos;

SET LOCAL search_path TO lacteos, public;

CREATE TABLE centros_acopio (
  centro_id varchar(32) PRIMARY KEY,
  nombre text NOT NULL,
  municipio text NOT NULL,
  departamento text NOT NULL
);

CREATE TABLE productores (
  productor_id varchar(32) PRIMARY KEY,
  nombre_ficticio text NOT NULL,
  centro_id varchar(32) NOT NULL REFERENCES centros_acopio(centro_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  tipo_unidad text NOT NULL
);

CREATE TABLE tanques (
  tanque_id varchar(32) PRIMARY KEY,
  centro_id varchar(32) NOT NULL REFERENCES centros_acopio(centro_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  codigo text NOT NULL UNIQUE,
  capacidad_litros numeric(12,3) NOT NULL CHECK (capacidad_litros > 0),
  material text NOT NULL,
  estado_operativo text NOT NULL CHECK (estado_operativo IN ('activo', 'mantenimiento_programado')),
  fecha_instalacion date NOT NULL
);

CREATE TABLE lotes (
  lote_id varchar(32) PRIMARY KEY,
  productor_id varchar(32) NOT NULL REFERENCES productores(productor_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  tanque_id varchar(32) NOT NULL REFERENCES tanques(tanque_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  fecha_recepcion timestamptz NOT NULL,
  volumen_litros numeric(12,3) NOT NULL CHECK (volumen_litros > 0),
  estado_lote text NOT NULL CHECK (estado_lote IN ('despachado', 'en_almacenamiento', 'en_proceso')),
  origen_dato text NOT NULL
);

CREATE TABLE tipos_sensor (
  tipo_sensor text PRIMARY KEY,
  variable text NOT NULL,
  unidad text NOT NULL
);

CREATE TABLE sensores (
  sensor_id varchar(32) PRIMARY KEY,
  tanque_id varchar(32) NOT NULL REFERENCES tanques(tanque_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  tipo_sensor text NOT NULL REFERENCES tipos_sensor(tipo_sensor) ON UPDATE RESTRICT ON DELETE RESTRICT,
  ubicacion text NOT NULL,
  estado text NOT NULL,
  origen_dato text NOT NULL
);

CREATE TABLE lecturas_sensores (
  lectura_id varchar(32) PRIMARY KEY,
  lote_id varchar(32) NOT NULL REFERENCES lotes(lote_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  fecha_hora timestamptz NOT NULL,
  estado_agitacion text NOT NULL CHECK (estado_agitacion IN ('activo', 'inactivo')),
  estado_lectura text NOT NULL CHECK (estado_lectura IN ('normal', 'revision_requerida')),
  origen_dato text NOT NULL
);

CREATE TABLE mediciones_sensor (
  lectura_id varchar(32) NOT NULL REFERENCES lecturas_sensores(lectura_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  sensor_id varchar(32) NOT NULL REFERENCES sensores(sensor_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  valor numeric(14,6) NOT NULL,
  PRIMARY KEY (lectura_id, sensor_id)
);

CREATE TABLE pruebas_calidad (
  prueba_id varchar(32) PRIMARY KEY,
  lote_id varchar(32) NOT NULL REFERENCES lotes(lote_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  fecha_hora_muestreo timestamptz NOT NULL,
  grasa_pct numeric(6,3) NOT NULL CHECK (grasa_pct BETWEEN 0 AND 100),
  proteina_pct numeric(6,3) NOT NULL CHECK (proteina_pct BETWEEN 0 AND 100),
  acidez_pct_acido_lactico numeric(6,3) NOT NULL CHECK (acidez_pct_acido_lactico BETWEEN 0 AND 100),
  recuento_microbiano_ufc_ml bigint NOT NULL CHECK (recuento_microbiano_ufc_ml >= 0),
  resultado_general text NOT NULL CHECK (resultado_general IN ('apto', 'requiere_revision')),
  origen_dato text NOT NULL,
  nota text NOT NULL
);

CREATE TABLE eventos_operativos (
  evento_id varchar(32) PRIMARY KEY,
  fecha_hora timestamptz NOT NULL,
  tanque_id varchar(32) NOT NULL REFERENCES tanques(tanque_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
  tipo_evento text NOT NULL,
  severidad text NOT NULL CHECK (severidad IN ('advertencia', 'incidencia', 'informativo')),
  descripcion text NOT NULL,
  atendido boolean NOT NULL DEFAULT false,
  origen_dato text NOT NULL
);


-- Asociaciones históricas inmutables: evitan invalidar la coherencia del detalle.
CREATE FUNCTION impedir_cambio_asociacion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF to_jsonb(OLD)->TG_ARGV[0] IS DISTINCT FROM to_jsonb(NEW)->TG_ARGV[0] THEN
  RAISE EXCEPTION 'Asociación histórica inmutable: %', TG_ARGV[0] USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER lote_tanque_inmutable BEFORE UPDATE OF tanque_id ON lotes FOR EACH ROW EXECUTE FUNCTION impedir_cambio_asociacion('tanque_id');
CREATE TRIGGER sensor_tanque_inmutable BEFORE UPDATE OF tanque_id ON sensores FOR EACH ROW EXECUTE FUNCTION impedir_cambio_asociacion('tanque_id');
CREATE TRIGGER sensor_tipo_inmutable BEFORE UPDATE OF tipo_sensor ON sensores FOR EACH ROW EXECUTE FUNCTION impedir_cambio_asociacion('tipo_sensor');
CREATE TRIGGER lectura_lote_inmutable BEFORE UPDATE OF lote_id ON lecturas_sensores FOR EACH ROW EXECUTE FUNCTION impedir_cambio_asociacion('lote_id');
CREATE FUNCTION validar_medicion() RETURNS trigger LANGUAGE plpgsql SET search_path = lacteos, pg_catalog AS $$
DECLARE tanque_lectura varchar(32); tanque_sensor varchar(32); magnitud text;
BEGIN
 SELECT l.tanque_id INTO tanque_lectura FROM lecturas_sensores r JOIN lotes l USING(lote_id) WHERE r.lectura_id=NEW.lectura_id;
 SELECT s.tanque_id,t.variable INTO tanque_sensor,magnitud FROM sensores s JOIN tipos_sensor t USING(tipo_sensor) WHERE s.sensor_id=NEW.sensor_id;
 IF tanque_lectura IS DISTINCT FROM tanque_sensor THEN
  RAISE EXCEPTION 'Sensor y lote pertenecen a tanques distintos' USING ERRCODE='23514';
 END IF;
 IF magnitud='humedad_ambiental' AND (NEW.valor<0 OR NEW.valor>100) THEN
  RAISE EXCEPTION 'Humedad fuera del dominio porcentual' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER validar_medicion BEFORE INSERT OR UPDATE ON mediciones_sensor FOR EACH ROW EXECUTE FUNCTION validar_medicion();
-- Índices B-tree: FK y consultas temporales; PK/UNIQUE ya tienen índice.
CREATE INDEX idx_productores_centro ON productores(centro_id);
CREATE INDEX idx_tanques_centro ON tanques(centro_id);
CREATE INDEX idx_lotes_productor ON lotes(productor_id);
CREATE INDEX idx_lotes_tanque_fecha ON lotes(tanque_id, fecha_recepcion);
CREATE INDEX idx_sensores_tanque ON sensores(tanque_id);
CREATE INDEX idx_sensores_tipo ON sensores(tipo_sensor);
CREATE INDEX idx_lecturas_lote_fecha ON lecturas_sensores(lote_id, fecha_hora);
CREATE INDEX idx_mediciones_sensor ON mediciones_sensor(sensor_id);
CREATE INDEX idx_pruebas_lote_fecha ON pruebas_calidad(lote_id, fecha_hora_muestreo);
CREATE INDEX idx_eventos_tanque_fecha ON eventos_operativos(tanque_id, fecha_hora);
CREATE VIEW v_telemetria AS
 SELECT r.lectura_id,r.fecha_hora,r.lote_id,l.tanque_id,r.estado_lectura,r.estado_agitacion,r.origen_dato,
 m.sensor_id,s.ubicacion,t.tipo_sensor,t.variable,t.unidad,m.valor
 FROM lecturas_sensores r JOIN lotes l USING(lote_id)
 JOIN mediciones_sensor m USING(lectura_id) JOIN sensores s USING(sensor_id) JOIN tipos_sensor t USING(tipo_sensor);
CREATE VIEW v_trazabilidad_lote AS
 SELECT l.*,p.nombre_ficticio,p.centro_id AS centro_productor,t.centro_id AS centro_receptor,t.codigo AS codigo_tanque,c.nombre AS centro_acopio
 FROM lotes l JOIN productores p USING(productor_id) JOIN tanques t USING(tanque_id) JOIN centros_acopio c ON c.centro_id=t.centro_id;
CREATE VIEW v_alertas_calidad_datos AS
 SELECT r.lectura_id,r.lote_id,r.fecha_hora,l.fecha_recepcion
 FROM lecturas_sensores r JOIN lotes l USING(lote_id) WHERE r.fecha_hora<l.fecha_recepcion;
COMMIT;
