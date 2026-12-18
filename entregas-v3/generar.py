# Genera DDL, diccionario y MER desde una especificación común.
import csv,json
from pathlib import Path
P=Path(__file__).parent
# nombre, tipo, restricción, descripción
ID='varchar(32)'
def col(n,t,r,d): return (n,t,r,d)
def pk(n,d): return col(n,ID,'PRIMARY KEY',d)
def fk(n,tabla,d): return col(n,ID,f'NOT NULL REFERENCES {tabla}({n}) ON UPDATE RESTRICT ON DELETE RESTRICT',d)
def tx(n,d,extra=''): return col(n,'text','NOT NULL '+extra,d)
def fecha(n,d,t='timestamptz'): return col(n,t,'NOT NULL',d)
def num(n,t,d,check=''): return col(n,t,'NOT NULL '+(f'CHECK ({check})' if check else ''),d)
def dominio(n,vals,d): return tx(n,d,'CHECK ('+n+' IN ('+', '.join("'"+v+"'" for v in vals.split('|'))+'))')
def origen(): return tx('origen_dato','Procedencia declarada por el archivo; simulado en la muestra')
T={
'centros_acopio':[pk('centro_id','Identificador original del centro'),tx('nombre','Nombre del centro'),tx('municipio','Municipio del centro'),tx('departamento','Departamento del centro')],
'productores':[pk('productor_id','Identificador original del productor'),tx('nombre_ficticio','Nombre demostrativo'),fk('centro_id','centros_acopio','Centro asociado al productor; no necesariamente receptor del lote'),tx('tipo_unidad','Tipo de unidad productiva')],
'tanques':[pk('tanque_id','Identificador original del tanque'),fk('centro_id','centros_acopio','Centro propietario del tanque'),tx('codigo','Código operativo','UNIQUE'),num('capacidad_litros','numeric(12,3)','Capacidad nominal en litros','capacidad_litros > 0'),tx('material','Material del tanque'),dominio('estado_operativo','activo|mantenimiento_programado','Estado operativo observado'),fecha('fecha_instalacion','Fecha de instalación','date')],
'lotes':[pk('lote_id','Identificador original de lote'),fk('productor_id','productores','Productor de origen'),fk('tanque_id','tanques','Tanque asociado al lote'),fecha('fecha_recepcion','Fecha/hora de recepción original UTC'),num('volumen_litros','numeric(12,3)','Volumen de leche en litros','volumen_litros > 0'),dominio('estado_lote','despachado|en_almacenamiento|en_proceso','Estado observado de lote'),origen()],
'tipos_sensor':[col('tipo_sensor','text','PRIMARY KEY','Tipo de dispositivo del catálogo fuente'),tx('variable','Magnitud medida'),tx('unidad','Unidad original de la magnitud')],
'sensores':[pk('sensor_id','Identificador original del sensor'),fk('tanque_id','tanques','Tanque al que pertenece el sensor'),col('tipo_sensor','text','NOT NULL REFERENCES tipos_sensor(tipo_sensor) ON UPDATE RESTRICT ON DELETE RESTRICT','Tipo y magnitud del catálogo'),tx('ubicacion','Ubicación física del dispositivo'),tx('estado','Estado declarado del sensor'),origen()],
'lecturas_sensores':[pk('lectura_id','ID original del documento de lecturas'),fk('lote_id','lotes','Lote asociado por origen; tanque se obtiene del lote'),fecha('fecha_hora','Instante registrado en UTC'),dominio('estado_agitacion','activo|inactivo','Estado del sistema de agitación'),dominio('estado_lectura','normal|revision_requerida','Estado registrado de la lectura'),origen()],
'mediciones_sensor':[fk('lectura_id','lecturas_sensores','Cabecera del instante (parte de PK)'),fk('sensor_id','sensores','Sensor que produjo el valor (parte de PK)'),num('valor','numeric(14,6)','Valor en la unidad de tipos_sensor')],
'pruebas_calidad':[pk('prueba_id','Identificador original de ensayo'),fk('lote_id','lotes','Lote muestreado'),fecha('fecha_hora_muestreo','Instante de toma de muestra'),num('grasa_pct','numeric(6,3)','Porcentaje grasa','grasa_pct BETWEEN 0 AND 100'),num('proteina_pct','numeric(6,3)','Porcentaje proteína','proteina_pct BETWEEN 0 AND 100'),num('acidez_pct_acido_lactico','numeric(6,3)','Porcentaje acidez como ácido láctico','acidez_pct_acido_lactico BETWEEN 0 AND 100'),num('recuento_microbiano_ufc_ml','bigint','Recuento UFC/mL','recuento_microbiano_ufc_ml >= 0'),dominio('resultado_general','apto|requiere_revision','Clasificación original, no umbral normativo'),origen(),tx('nota','Nota original de alcance académico')],
'eventos_operativos':[pk('evento_id','Identificador original del evento'),fecha('fecha_hora','Instante del evento'),fk('tanque_id','tanques','Tanque afectado'),tx('tipo_evento','Clase de evento reportado'),dominio('severidad','advertencia|incidencia|informativo','Severidad declarada'),tx('descripcion','Descripción reportada del evento, no catálogo fijo'),col('atendido','boolean','NOT NULL DEFAULT false','Marca de atención; valor inicial falso'),origen()]
}
extras={'mediciones_sensor':['PRIMARY KEY (lectura_id, sensor_id)']}
ddl=['-- TID-A3 | PostgreSQL | esquema nuevo; no elimina objetos existentes','BEGIN;','CREATE SCHEMA lacteos;','SET LOCAL search_path TO lacteos, public;']
for t,cols in T.items():
 ddl.append('CREATE TABLE '+t+' (\n  '+',\n  '.join([f'{n} {typ} {r}'.strip() for n,typ,r,d in cols]+extras.get(t,[]))+'\n);')
ddl.append("""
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
""")
(P/'01_estructura.sql').write_text('\n\n'.join(ddl))
with (P/'diccionario_datos.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['tabla','atributo','tipo_postgresql','restricciones','descripcion'])
 for t,cols in T.items():
  for n,typ,r,d in cols:w.writerow([t,n,typ,r.strip()+(' | PK compuesta (lectura_id,sensor_id)' if t=='mediciones_sensor' else ''),d])
edges=[]
import re
for t,cols in T.items():
 for n,typ,r,d in cols:
  m=re.search('REFERENCES (\\w+)\\(',r)
  if m:edges.append((m[1],t,n))
mer=['erDiagram']
for parent,child,n in edges:
 mer.append(f'    {parent.upper()} ||{"--" if child=="mediciones_sensor" else ".."}o{{ {child.upper()} : "{n}"')
for t,cols in T.items():
 mer.append('    '+t.upper()+' {')
 for n,typ,r,d in cols:
  key='PK' if 'PRIMARY KEY' in r else 'FK' if 'REFERENCES' in r else 'UK' if 'UNIQUE' in r else ''
  if t=='mediciones_sensor':key='PK,FK'
  mer.append(f'        {typ.split("(")[0]} {n} {key}'.rstrip())
 mer.append('    }')
(P/'MER.md').write_text('# MER vigente — PostgreSQL\n\n10 relaciones; pata de gallo. Cada FK obligatoria apunta a un padre; cada padre admite 0..N hijos. El detalle tiene PK compuesta. La muestra contiene siete mediciones por lectura; no se presupone ese número en operación futura.\n\n```mermaid\n'+'\n'.join(mer)+'\n```\n',encoding='utf-8')
(P/'modelo.json').write_text(json.dumps({'tablas':{t:[dict(zip(['atributo','tipo','restriccion','descripcion'],c)) for c in cols] for t,cols in T.items()},'pk_compuesta':{'mediciones_sensor':['lectura_id','sensor_id']},'relaciones':[{'padre':p,'hijo':h,'fk':n} for p,h,n in edges]},ensure_ascii=False,indent=2))
