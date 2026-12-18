# Lácteos del Valle S.A.S. | Entregas 1–3 — versión 3.0

**TID-A3 · RAA3 · PostgreSQL · entrega prevista: 18 diciembre 2026.**  
Documento vigente desde 17 diciembre 2026; reemplaza el modelo propuesto v2 para el alcance respaldado por las exportaciones. Los documentos de producción, inventario y ventas de v2 quedan como antecedentes de una posible ampliación, no como tablas implementadas ni descartadas del negocio.

## 1. Fuente y requerimientos revisados (RAA1)

Ocho exportaciones MongoDB proporcionadas por el estudiante: centros_acopio, productores, tanques, lotes, sensores, lecturas_sensores, pruebas_calidad y eventos_operativos. Son la fuente de estructura vigente; registros de laboratorio y telemetría rotulados como simulados, nombres ficticios. No constituyen mediciones certificadas ni criterios regulatorios.

| ID previo | Requerimiento vigente y evidencia |
|---|---|
| RF01 | Identificar productor, unidad productiva y centro asociado; productores.json. No existe finca individual ni documento personal. |
| RF02 | Centros, tanques, fecha de recepción y litros por lote; centros_acopio, tanques y lotes. No hay rutas ni recepción independiente. |
| RF03 | Consultar grasa, proteína, acidez, recuento y resultado por lote; pruebas_calidad. |
| RF04 | Identificar lote, productor, tanque y estado; lotes. No consta fecha de cierre, mezcla o traslado. |
| RF05–09 | Producción, insumos, inventario, ventas y distribución: pendiente de nuevas fuentes; conservar alcance histórico, sin crear datos ficticios. |
| RF10 | Trazar lote → productor y tanque → centro, con pruebas, sensores, lecturas y eventos del tanque. No atribuir evento a un lote sin evidencia. |
| RF11 | Analizar resultados por fecha, centro, tanque y lote; evitar multiplicar litros al combinar detalles. |
| RF12 (nuevo) | Registrar siete canales por lectura de la muestra, estado de agitación, condición de lectura y procedencia. |
| RF13 (nuevo) | Registrar eventos operativos, severidad y atención por tanque. |

RNF01 integridad: PK/FK, dominios y validación cruzada. RNF02 calidad: conteos, fechas y referencias; RNF03 seguridad: credenciales externas, mínimo privilegio (roles finales pendientes); RNF04 copias/restauración pendientes de entorno; RNF05 rendimiento: índices según consulta y EXPLAIN; RNF06 identificadores originales, sin borrar maestros referenciados.

## 2. MER y esquema normalizado (RAA1/RAA2)

- [MER actualizado en Mermaid](MER.md) — 10 tablas y 11 relaciones.
- [Modelo estructurado](modelo.json) y [diccionario completo](diccionario_datos.csv).

| Colección / derivación | Tabla SQL | Filas |
|---|---|---:|
| centros_acopio | centros_acopio | 3 |
| productores | productores | 10 |
| tanques | tanques | 5 |
| lotes | lotes | 30 |
| sensores: catálogo derivado | tipos_sensor | 5 |
| sensores | sensores | 35 |
| lecturas_sensores (cabecera) | lecturas_sensores | 1680 |
| lecturas_sensores (7 canales) | mediciones_sensor | 11760 |
| pruebas_calidad | pruebas_calidad | 50 |
| eventos_operativos | eventos_operativos | 100 |

Total de documentos: 1913. Total proyectado: 13678 filas. Se conservan los identificadores alfanuméricos; no se generan IDs enteros. La cabecera contiene lote, fecha, estado de lectura, estado de agitación y origen. El tanque original es recuperable de lotes y se verifica antes de importar; tipo, magnitud y unidad de cada medición se recuperan desde sensores y tipos_sensor. Las siete mediciones conservan su sensor, valor y significado: temperatura de leche superior/central/inferior (°C), velocidad angular (rad/s), aceleración (m/s2), temperatura ambiental (°C), humedad (%). No hay atributos JSON anidados en las tablas operativas.

**Dependencias funcionales.** lote_id → productor_id, tanque_id, fecha_recepcion, volumen_litros, estado_lote, origen_dato. lectura_id → lote_id, fecha_hora, estados, origen_dato; lote_id → tanque_id. sensor_id → tanque_id, tipo_sensor, ubicacion, estado, origen_dato; tipo_sensor → variable, unidad (regla adoptada para el catálogo de esta versión). (lectura_id, sensor_id) → valor. Las demás PK determinan los atributos de su entidad; codigo de tanque es AK. No se impone que el nombre, municipio, tipo de evento ni la descripción sean claves.

**1FN:** descomponer los objetos temperatura/agitación/ambiente en mediciones atómicas. **2FN:** en la relación aplanada, fecha y estados dependen de lectura_id y metadatos de sensor_id, no de ambos: separar cabecera y sensor. **3FN:** separar tanque de la cabecera, porque lote_id lo determina; separar magnitud y unidad a tipos_sensor. **FNBC condicionada:** bajo las DF declaradas, cada determinante no trivial es una superllave. No se considera evidencia de DF universal que la muestra tenga solo un departamento, una nota o una descripción por tipo de evento. Revisar si se valida otra regla de negocio. La reunión cabecera-detalle usa lectura_id y la reunión sensor-detalle usa sensor_id (ambas llaves de sus maestros); las dependencias de magnitud/unidad y tanque se preservan localmente en catálogo y lote. La carga valida la correspondencia del dato anidado con estos maestros.

Anomalías prevenidas: ingresar sensores sin lecturas; cambiar datos descriptivos en un catálogo sin repetirlos por cada lectura; eliminar una medición sin perder su definición. Se puede reconstruir la representación original por sensor/ubicación; se conserva el significado, no el formato exacto de serialización.

## 3. Diseño físico e implementación (RAA3)

Conforme a la sesión 12 de diciembre, diap. 4–8 (estructura, tipos y restricciones), 9 (DDL), 10–13 (índices, almacenamiento y planes), 14 (vistas), 15–18 (nombres, documentación, desnormalización). Motor PostgreSQL, esquema lacteos y nombres snake_case. Política no destructiva: crear en una base nueva; no aplicar sobre un esquema preexistente sin una migración.

- PK varchar(32) para códigos fuente; texto para descripciones sin inventar longitudes; date para instalación y timestamptz para instantes; numeric para litros y mediciones (precisión explícita), bigint para UFC/mL, boolean para atendido.
- PK obligatorias, UNIQUE en codigo de tanque, FK RESTRICT ON UPDATE/DELETE; NOT NULL; CHECK de volumen/capacidad positivos, porcentajes 0–100 y recuentos no negativos; dominios de estados observados (ampliables por migración). DEFAULT false para atención.
- Validación del sensor-tanque por trigger; impedir cambios de asociación lote-tanque, sensor-tanque/tipo y lectura-lote para preservar historia. Si hay traslados históricos, modelar vigencias en una migración. Se mantiene el centro del productor separado del centro receptor.
- Índices B-tree en FKs y consultas por lote/fecha, tanque/fecha y sensor. PK/UNIQUE ya crean índices; no duplicarlos. Cada índice cuesta almacenamiento y escrituras. Analizar con EXPLAIN (ANALYZE, BUFFERS); no prometer mejora sin medición.
- Organización ordinaria en tablas heap y páginas del motor. Sin particiones ni desnormalización por ahora: muestra pequeña; reevaluar partición temporal de telemetría según volumen/retención, impacto en claves y consultas. Vistas no materializadas v_telemetria, v_trazabilidad_lote y v_alertas_calidad_datos.
- El control de rango microbiológico, temperatura operativa, capacidad agregada/intervalos simultáneos y pertenencia centro productor/receptor requiere reglas del negocio; no se introducen criterios regulatorios.

## 4. Ejecución reproducible

Requisitos: PostgreSQL y cliente psql, Python 3. Ejecutar desde este directorio. Crear una BD vacía (con permisos adecuados). No subir credenciales ni los JSON originales al repositorio: usar los ocho archivos entregados en una carpeta local.

```bash
createdb lacteos_valle
psql -X -v ON_ERROR_STOP=1 -d lacteos_valle -f 01_estructura.sql
python 02_cargar.py /ruta/a/json
python 02_cargar.py /ruta/a/json --dsn lacteos_valle
psql -X -v ON_ERROR_STOP=1 -d lacteos_valle -f 03_validacion.sql
```

El script realiza validación y transformación primero; solo con --dsn llama psql, ejecuta COPY dentro de una transacción y aborta ante error. Carga inicial, no incremental: repetir en tablas ocupadas provoca rechazo de PK sin duplicar registros. Las fechas anteriores a recepción permanecen identificables en la vista de alertas. No se copian los JSON originales al repositorio.

## 5. Evidencia y calidad

[Auditoría de entrada](auditoria_origen.json), realmente ejecutada con los ocho JSON: 0 PK duplicadas, 0 FK huérfanas, 0 incompatibilidades lectura/tanque/sensor/unidad/ubicación, 0 lotes con volumen individual mayor a capacidad y 0 pruebas anteriores a recepción. **1320 lecturas/1680 (78,57 %) preceden a su recepción.** Conservar y marcar; confirmar reloj/criterio de asociación con responsable. **15 de 30 lotes** pertenecen a productores cuyo centro asociado es diferente al centro receptor del tanque; no se considera error sin regla de negocio. No se infiere recepción física a partir del estado de telemetría. No se afirma que se hayan verificado datos reales de operación de una empresa.

| Prueba | Resultado |
|---|---|
| Auditoría estructural y transformación Python | Ejecutada, éxito con observaciones temporales |
| Compilación de scripts Python | Ejecutada |
| DDL, carga COPY y conteos PostgreSQL 17.12 | Ejecutados correctamente en backend nativo autónomo local |
| Pruebas negativas PK, FK, dominio, tanque/sensor y EXPLAIN | Ejecutadas correctamente; evidencia capturada |

**Ejecución comprobada (17 dic 2026):** base lacteos_valle creada en PostgreSQL nativo 17.12 (modo autónomo de usuario único), 10 tablas, 13.678 filas, 3 vistas, 4 pruebas negativas y 2 planes de ejecución. Se usó modo local autónomo porque el entorno no permite abrir sockets. Validación independiente con PGlite 0.6.3 (PostgreSQL 19.0 compilado a WebAssembly). Consultar [evidencia estructurada](evidencia_postgresql.json) y [registro nativo](evidencia_postgresql_17.txt). El motor usó Bitmap Index Scan para idx_lecturas_lote_fecha y escaneo secuencial en eventos, según la muestra. El servicio PostgreSQL no queda publicado ni conectado al sitio estático.

## 6. Bitácora de decisiones (17 dic 2026)

| ID | Decisión | Justificación / pendiente |
|---|---|---|
| D13 | PostgreSQL como motor relacional; MongoDB es fuente de exportación | Reemplaza hipótesis v2 para datos suministrados; no se configura replicación en vivo. |
| D14 | 10 tablas, IDs originales, sin entidades sin fuente | 8 colecciones, dos relaciones derivadas; áreas restantes quedan como alcance futuro. |
| D15 | FK de calidad al lote y telemetría al lote | La fuente usa lote_id; no inventar recepción independiente. |
| D16 | Catálogo tipo/magnitud/unidad y detalle de medición | Atomicidad, preservación de identidad y reducción de redundancia; revisar cambios de unidad. |
| D17 | Conservar anomalías temporales y centros distintos | 1320 y 15 casos observados; pendientes de validación funcional. |
| D18 | Integridad, RESTRICT, asociaciones históricas inmutables y vistas | Evitar incoherencias; traslados requieren modelar historia. |
| D19 | B-tree según accesos, sin particiones iniciales | Carga medida pequeña; planes ejecutados; revisión a mayor escala pendiente. |
| D20 | Carga transaccional y documentación de pruebas | Implementación local en PostgreSQL 17.12, corroborada en PGlite; no es servicio desplegado. |

## 7. Fuente docente

Sesión 03-12-Diseño-físico-e-implementación-de-bases-de-datos.pdf, 21 diapositivas, 12 diciembre 2026; cronograma TID-A3: estructura física, scripts DDL, diccionario y bitácora, entrega 18 dic. Referencias de clase: Elmasri y Navathe (2016); Coronel y Morris (2019); Date (2019); DAMA International (2017); documentación de PostgreSQL.
