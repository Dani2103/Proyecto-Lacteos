-- Ejecutar después de cargar la muestra entregada (no modifica datos).
SET search_path TO lacteos, public;
SELECT 'centros_acopio' AS tabla,count(*) FROM centros_acopio UNION ALL
SELECT 'productores',count(*) FROM productores UNION ALL
SELECT 'tanques',count(*) FROM tanques UNION ALL
SELECT 'lotes',count(*) FROM lotes UNION ALL
SELECT 'tipos_sensor',count(*) FROM tipos_sensor UNION ALL
SELECT 'sensores',count(*) FROM sensores UNION ALL
SELECT 'lecturas_sensores',count(*) FROM lecturas_sensores UNION ALL
SELECT 'mediciones_sensor',count(*) FROM mediciones_sensor UNION ALL
SELECT 'pruebas_calidad',count(*) FROM pruebas_calidad UNION ALL
SELECT 'eventos_operativos',count(*) FROM eventos_operativos;
DO $$
BEGIN
 IF (SELECT count(*) FROM centros_acopio)<>3 OR (SELECT count(*) FROM productores)<>10 OR
 (SELECT count(*) FROM tanques)<>5 OR (SELECT count(*) FROM lotes)<>30 OR
 (SELECT count(*) FROM tipos_sensor)<>5 OR (SELECT count(*) FROM sensores)<>35 OR
 (SELECT count(*) FROM lecturas_sensores)<>1680 OR (SELECT count(*) FROM mediciones_sensor)<>11760 OR
 (SELECT count(*) FROM pruebas_calidad)<>50 OR (SELECT count(*) FROM eventos_operativos)<>100 THEN
  RAISE EXCEPTION 'Conteos distintos a la muestra';
 END IF;
 IF EXISTS(SELECT r.lectura_id FROM lecturas_sensores r LEFT JOIN mediciones_sensor m USING(lectura_id) GROUP BY r.lectura_id HAVING count(m.sensor_id)<>7) THEN
  RAISE EXCEPTION 'Lectura con cantidad distinta de siete mediciones';
 END IF;
 IF (SELECT count(*) FROM v_alertas_calidad_datos)<>1320 THEN RAISE EXCEPTION 'Auditoría temporal distinta a la muestra'; END IF;
END $$;
SELECT count(*) AS lecturas_anteriores_recepcion FROM v_alertas_calidad_datos;
SELECT count(*) AS lotes_centro_distinto FROM v_trazabilidad_lote WHERE centro_productor<>centro_receptor;
-- Pruebas negativas aisladas (subtransacciones PL/pgSQL)
DO $$
BEGIN
 BEGIN
  INSERT INTO centros_acopio SELECT * FROM centros_acopio LIMIT 1;
  RAISE EXCEPTION 'No se rechazó la PK duplicada';
 EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'OK: PK duplicada'; END;
 BEGIN
  INSERT INTO productores VALUES ('TEST-FK','Prueba','NO-EXISTE','finca_lechera');
  RAISE EXCEPTION 'No se rechazó la FK inexistente';
 EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'OK: FK huérfana'; END;
 BEGIN
  UPDATE lotes SET volumen_litros=0 WHERE lote_id='LT-2026-0001';
  RAISE EXCEPTION 'No se rechazó volumen cero';
 EXCEPTION WHEN check_violation THEN RAISE NOTICE 'OK: dominio'; END;
 BEGIN
  INSERT INTO mediciones_sensor VALUES ('LEC-01-01-01','SEN-002-TEMP-SUP',4.2);
  RAISE EXCEPTION 'No se rechazó sensor de otro tanque';
 EXCEPTION WHEN check_violation THEN RAISE NOTICE 'OK: consistencia tanque/sensor'; END;
END $$;
-- Consulta trazable, sin multiplicar volumen por resultados de laboratorio.
SELECT lote_id,productor_id,nombre_ficticio,tanque_id,centro_receptor,volumen_litros FROM v_trazabilidad_lote WHERE lote_id='LT-2026-0001';
-- Planes: el motor puede preferir escaneo secuencial con una muestra pequeña.
ANALYZE;
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM lecturas_sensores WHERE lote_id='LT-2026-0001' ORDER BY fecha_hora;
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM eventos_operativos WHERE tanque_id='TAN-001' AND fecha_hora >= '2026-11-05T00:00:00Z' ORDER BY fecha_hora;
