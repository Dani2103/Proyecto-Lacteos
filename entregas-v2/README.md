> **Antecedente histórico.** El modelo vigente para los datos suministrados es la [versión 3.0 PostgreSQL](../entregas-v3/README.md). Los diagramas y las reglas de esta versión se conservan para trazabilidad y alcance futuro.

# Lácteos del Valle S.A.S. — Entregas 1 y 2

**Especialización en Gestión de Bases de Datos · RAA1 / RAA2 · Versión 2.0 · Propuesta para validación**

Lácteos del Valle S.A.S. necesita reconstruir el flujo de leche desde su origen hasta los consumidores comerciales, porque los registros dispersos dificultan el análisis y la trazabilidad. El objetivo de estas dos entregas es construir un modelo relacional consistente, verificable y preparado para integrar la telemetría.

El modelo cubre los seis ámbitos de la empresa ficticia. Se diseñan los datos estructurados y el contrato de integración, no la implementación física, carga real, sensores, facturación contable, ERP, ni infraestructura en nube. La arquitectura híbrida, el ETL, el SQL ejecutable y las pruebas se desarrollarán en etapas posteriores.

## Entrega 1 — Requerimientos, MER y bitácora

### Requerimientos funcionales

| ID | Actor | Necesidad | Aceptación | Cobertura | Evidencia |
| --- | --- | --- | --- | --- | --- |
| RF01 | Productor / acopio | Registrar productores, fincas y ubicación de origen. | Consultar finca y productor a partir de una recepción. | PRODUCTOR, FINCA | F1 §1; F3 p.6 |
| RF02 | Acopio / logística | Registrar centros, tanques, rutas, recepciones, volumen y fecha/hora. | Recuperar centro, tanque (si aceptada), finca, ruta y litros por folio. | CENTRO_ACOPIO, TANQUE, RUTA, RECEPCION | F1 §1; F2 p.3 |
| RF03 | Calidad / acopio | Registrar pruebas fisicoquímicas y microbiológicas y decisión de aceptación. | Consultar pruebas y estado de cada recepción; no consumir leche rechazada. | PRUEBA_CALIDAD, RECEPCION_SIN_LOTE, ASIGNACION_ACOPIO | F1 §1; F3 pp.7–8 |
| RF04 | Acopio | Identificar lotes de acopio, tanque e intervalo de almacenamiento. | Rastrear recepciones aceptadas de un lote y ventana temporal. | LOTE_ACOPIO, ASIGNACION_ACOPIO | F1 §7.2; F4 pp.5–6 |
| RF05 | Producción | Registrar productos, lotes de fabricación, rendimiento y consumo de leche. | Recuperar todos los lotes de acopio y cantidades de un lote producido. Comparar unidades con consumo en L. | PRODUCTO, LOTE_PRODUCCION, CONSUMO_LECHE | F1 §1; F2 p.3 |
| RF06 | Producción / compras | Registrar insumos, lote de ingreso y cantidades consumidas. | Reconstruir insumos utilizados y cantidades en su unidad. | INSUMO, LOTE_INSUMO, CONSUMO_INSUMO | F1 §1; F2 p.3 |
| RF07 | Bodega | Consultar existencias de materia prima y productos, por ubicación y vencimiento. | Obtener saldo de leche por tanque y lote, insumos y productos por bodega; identificar vencimientos. | LOTE_ACOPIO, CONSUMO_LECHE, INVENTARIO, INVENTARIO_INSUMO | F1 §1; F2 p.3 |
| RF08 | Comercial | Registrar clientes, pedidos, renglones, cantidades y precio pactado. | Consultar pedido completo y valor de cada renglón (cantidad × precio). | CLIENTE, PEDIDO, DETALLE_PEDIDO | F1 §1; F2 p.3 |
| RF09 | Distribución | Registrar entregas totales o parciales y lote real por renglón y bodega. | Identificar clientes que recibieron unidades del lote X y ruta de entrega. | ENTREGA, DESPACHO_LOTE, INVENTARIO, RUTA | F1 §1; F3 p.8 |
| RF10 | Calidad / gerencia | Consultar trazabilidad en ambos sentidos y resultados de almacenamiento. | Trazar producto → lote → acopio → origen, y clientes entregados; vincular mediciones por lote/tanque/fecha. | Cadena completa; interfaz IoT | F1 §7.2; F4 p.11 |
| RF11 | Gerencia | Analizar calidad, rendimiento, ventas y disponibilidad. | Obtener totales por fecha, SKU, centro y cliente sin duplicar cantidades al reunir tablas. | Vista analítica futura | F1 §§3,5 |


### Requerimientos no funcionales

| ID | Atributo | Necesidad | Aceptación | Evidencia |
| --- | --- | --- | --- | --- |
| RNF01 | Integridad | PK/AK únicas y obligatorias; FK válidas, rangos y reglas de negocio. | Pruebas negativas: duplicado, FK inexistente y cantidad inválida rechazados. | F1 §4; F5 diap.9 |
| RNF02 | Calidad | Exactitud, completitud, consistencia, actualidad, validez y unicidad. | Revisar cantidad de nulos indebidos, claves duplicadas y conciliaciones; metas por definir. | F4 p.11; F5 diap.20 |
| RNF03 | Seguridad | Acceso de mínimo privilegio por calidad, producción, comercial y gerencia. | Matriz de permisos y prueba de acceso no autorizado (fase de nube). | F1 §7.2 |
| RNF04 | Disponibilidad | RPO/RTO, copias y restauración verificables. | Objetivos numéricos por acordar; prueba de recuperación posterior. | F1 §7.2 |
| RNF05 | Escalabilidad | Capacidad de ingesta IoT y consulta sin acoplar telemetría al OLTP. | Volumen y latencia por definir; pruebas de carga posteriores. | F1 §§1,7.2 |
| RNF06 | Auditabilidad | Conservar códigos, folios y trazabilidad histórica. | No eliminar maestros referenciados, ni reutilizar identificadores; bitácora de cambios futura. | F3 pp.7–10 |


### Reglas de negocio propuestas

| ID | Regla | Validación pendiente | RF |
| --- | --- | --- | --- |
| RN01 | Cada finca tiene un productor; un productor puede registrar varias fincas. | Validar propietario único e historia de cambios. | RF01 |
| RN02 | Cada tanque pertenece a un centro; capacidad positiva y código único. | Validar traslado o baja de tanques. | RF02, RF04 |
| RN03 | Cada recepción corresponde a una finca y opcionalmente a una ruta de recolección. Volumen > 0, fecha y temperatura obligatorias. | Validar unidades, precisión y rango de temperatura permitido. | RF02 |
| RN04 | Al recibir leche se crea exactamente una rama: pendiente/rechazada o asignada a acopio. Al aceptar se sustituye atómicamente la rama y se exige mismo centro receptor. | Validar recepción completa sin fraccionamiento; responsable de aceptación. | RF02, RF03 |
| RN05 | Un lote de acopio agrupa recepciones aceptadas, ocupa un tanque, sin intervalos activos superpuestos; para liberar exige ≥1 recepción. | Validar mezcla, transferencias y simultaneidad. | RF04 |
| RN06 | Toda prueba corresponde a una recepción; varias pruebas o repeticiones pueden compartir muestra. | Validar catálogo, unidades y umbrales por prueba; no inferirlos. | RF03 |
| RN07 | Cada lote producido pertenece a un SKU, tiene fecha de producción, vencimiento posterior y al menos un consumo de leche liberada. | Validar producción de múltiples SKU por proceso. | RF05 |
| RN08 | Consumo por pareja acopio–producción; litros > 0; total no supera litros aceptados disponibles; no consumir antes de recepción ni después de vencimiento aplicable. | Validar mermas y política de vida útil de leche. | RF05, RF07 |
| RN09 | Cada lote de insumo pertenece a un insumo; consumo por pareja producción–insumo, en unidad de catálogo; no exceder disponibilidad. | Validar conversiones, compras, lotes de proveedor y mermas. | RF06, RF07 |
| RN10 | Saldos por bodega y lote (cero permitido); leche disponible = suma recibida aceptada − suma consumida, sin mermas en v1. | Validar transferencias y ajustes; movimientos auditables en próxima fase. | RF07 |
| RN11 | Cada pedido pertenece a un cliente y un renglón identifica un producto; un pedido confirmado tiene al menos un detalle. | Validar líneas duplicadas y política de precios. | RF08 |
| RN12 | Precio unitario pactado en COP no negativo, fijo para el renglón; el total es derivado. No constituye factura. | Validar moneda, impuestos y descuentos. | RF08, RF11 |
| RN13 | Entrega depende de pedido; número local único; ruta de distribución opcional. Entregada exige fecha; despachada/entregada requiere al menos un despacho. | Validar entregas mixtas y estados. | RF09 |
| RN14 | Despacho vincula renglón y entrega del mismo pedido con bodega–lote; producto debe coincidir y no estar vencido; saldo suficiente y cantidad acumulada ≤ solicitada. | Validar devoluciones, sobreentrega y corte por cancelación. | RF09 |
| RN15 | Cada operación de consumo o despacho y ajuste de saldo debe ejecutarse atómicamente con control de concurrencia. | Validar estrategia de bloqueo, auditoría e idempotencia. | RF07, RF09 |
| RN16 | Clave de integración requerida: lote de acopio + tanque + fecha/hora de recepción; folio/id_recepcion desambigua cuando coinciden horas. Lecturas se enlazan por tanque e intervalo, no por temperatura de llegada. | Validar mapeo dataset ↔ tanque y reloj/zona horaria; no usar fecha sola como PK. | RF10 |
| RN17 | No eliminar filas operativas referenciadas; catálogos conservar identidad e histórico; cancelaciones por estado. | Validar política legal/operativa de retención antes de implementar. | RNF01, RNF06 |


### MER en pata de gallo

1 = exactamente uno; 0..1 = opcional uno; 0..N = cero o muchos; 1..N = uno o muchos. Línea continua identificadora; discontinua no identificadora. Las relaciones comparten las entidades comunes de las vistas. La rama de recepción exige XOR.

#### Origen, acopio y calidad

```mermaid
erDiagram
    PRODUCTOR ||..o{ FINCA : "administra"
    FINCA ||..o{ RECEPCION : "origina"
    CENTRO_ACOPIO ||..o{ TANQUE : "contiene"
    TANQUE ||..o{ LOTE_ACOPIO : "almacena"
    RUTA o|..o{ RECEPCION : "recolecta"
    RECEPCION ||--o| RECEPCION_SIN_LOTE : "queda pendiente/rechazada"
    CENTRO_ACOPIO ||..o{ RECEPCION_SIN_LOTE : "recibe"
    RECEPCION ||--o| ASIGNACION_ACOPIO : "se acepta"
    LOTE_ACOPIO ||..o{ ASIGNACION_ACOPIO : "agrupa"
    RECEPCION ||..o{ PRUEBA_CALIDAD : "se analiza"
```

#### Producción e insumos

```mermaid
erDiagram
    PRODUCTO ||..o{ LOTE_PRODUCCION : "se fabrica"
    LOTE_ACOPIO ||--o{ CONSUMO_LECHE : "aporta"
    LOTE_PRODUCCION ||--|{ CONSUMO_LECHE : "requiere leche"
    INSUMO ||..o{ LOTE_INSUMO : "se recibe"
    LOTE_INSUMO ||--o{ CONSUMO_INSUMO : "aporta"
    LOTE_PRODUCCION ||--o{ CONSUMO_INSUMO : "usa"
    BODEGA ||--o{ INVENTARIO : "almacena"
    LOTE_PRODUCCION ||--o{ INVENTARIO : "se almacena"
    BODEGA ||--o{ INVENTARIO_INSUMO : "almacena"
    LOTE_INSUMO ||--o{ INVENTARIO_INSUMO : "se almacena"
```

#### Inventario, pedido y distribución

```mermaid
erDiagram
    BODEGA ||--o{ INVENTARIO : "almacena"
    LOTE_PRODUCCION ||--o{ INVENTARIO : "se almacena"
    CLIENTE ||..o{ PEDIDO : "solicita"
    PEDIDO ||--o{ DETALLE_PEDIDO : "contiene"
    PRODUCTO ||..o{ DETALLE_PEDIDO : "se solicita"
    PEDIDO ||--o{ ENTREGA : "genera"
    RUTA o|..o{ ENTREGA : "distribuye"
    ENTREGA ||--o{ DESPACHO_LOTE : "incluye"
    DETALLE_PEDIDO ||--o{ DESPACHO_LOTE : "se despacha"
    INVENTARIO ||--o{ DESPACHO_LOTE : "abastece"
```

| Padre | Card. padre | Relación | Card. hija | Entidad hija | Identificadora |
| --- | --- | --- | --- | --- | --- |
| PRODUCTOR | 1 | administra | 0..N | FINCA | No |
| FINCA | 1 | origina | 0..N | RECEPCION | No |
| CENTRO_ACOPIO | 1 | contiene | 0..N | TANQUE | No |
| TANQUE | 1 | almacena | 0..N | LOTE_ACOPIO | No |
| RUTA | 0..1 | recolecta | 0..N | RECEPCION | No |
| RECEPCION | 1 | queda pendiente/rechazada | 0..1 | RECEPCION_SIN_LOTE | Sí |
| CENTRO_ACOPIO | 1 | recibe | 0..N | RECEPCION_SIN_LOTE | No |
| RECEPCION | 1 | se acepta | 0..1 | ASIGNACION_ACOPIO | Sí |
| LOTE_ACOPIO | 1 | agrupa | 0..N | ASIGNACION_ACOPIO | No |
| RECEPCION | 1 | se analiza | 0..N | PRUEBA_CALIDAD | No |
| PRODUCTO | 1 | se fabrica | 0..N | LOTE_PRODUCCION | No |
| LOTE_ACOPIO | 1 | aporta | 0..N | CONSUMO_LECHE | Sí |
| LOTE_PRODUCCION | 1 | requiere leche | 1..N | CONSUMO_LECHE | Sí |
| INSUMO | 1 | se recibe | 0..N | LOTE_INSUMO | No |
| LOTE_INSUMO | 1 | aporta | 0..N | CONSUMO_INSUMO | Sí |
| LOTE_PRODUCCION | 1 | usa | 0..N | CONSUMO_INSUMO | Sí |
| BODEGA | 1 | almacena | 0..N | INVENTARIO | Sí |
| LOTE_PRODUCCION | 1 | se almacena | 0..N | INVENTARIO | Sí |
| BODEGA | 1 | almacena | 0..N | INVENTARIO_INSUMO | Sí |
| LOTE_INSUMO | 1 | se almacena | 0..N | INVENTARIO_INSUMO | Sí |
| CLIENTE | 1 | solicita | 0..N | PEDIDO | No |
| PEDIDO | 1 | contiene | 0..N | DETALLE_PEDIDO | Sí |
| PRODUCTO | 1 | se solicita | 0..N | DETALLE_PEDIDO | No |
| PEDIDO | 1 | genera | 0..N | ENTREGA | Sí |
| RUTA | 0..1 | distribuye | 0..N | ENTREGA | No |
| ENTREGA | 1 | incluye | 0..N | DESPACHO_LOTE | Sí |
| DETALLE_PEDIDO | 1 | se despacha | 0..N | DESPACHO_LOTE | Sí |
| INVENTARIO | 1 | abastece | 0..N | DESPACHO_LOTE | Sí |


### Bitácora de decisiones

Registro v2.0, 11 dic 2026. Estados documentado, propuesto y por validar; no equivalen a aprobación por actores.

| ID | Tema | Decisión | Justificación / alternativa | Impacto / pendiente | Estado |
| --- | --- | --- | --- | --- | --- |
| D01 | Alcance transaccional | BD relacional para maestros y operaciones; telemetría alta frecuencia queda en NoSQL. | Separación OLTP/IoT conforme F1 §§4,7.2. | Dependemos del contrato IoT para RF10. | Documentado |
| D02 | Identificadores | PK ID y claves de negocio AK; claves compuestas en dependientes y puentes. | Estabilidad; comparación con códigos naturales reutilizables. | Control UNIQUE NOT NULL; no reemplazar FK por nombre. | Propuesto |
| D03 | Recepción y normalización | Separar RECEPCION_SIN_LOTE y ASIGNACION_ACOPIO (XOR). | Evita centro repetido: lote → tanque → centro; conserva recepción no asignada. | Exige transacción y validación de recepción no dividida. | Propuesto |
| D04 | Lote de acopio | Un tanque por lote, admite múltiples recepciones y no superposición. | Representa mezcla y ventana temporal para IoT. | Si hay transferencias o división, crear EVENTO_ALMACEN y asignación N:M con volumen. | Por validar |
| D05 | Consumos N:M | Puentes CONSUMO_LECHE y CONSUMO_INSUMO con cantidades acumuladas por pareja. | Evita listas y conserva genealogía; alternativa FK única pierde mezcla. | La granularidad no guarda eventos individuales. | Propuesto |
| D06 | Inventario | Saldo por bodega/lote y saldo lácteo derivado. | Evita repetir stock en PRODUCTO; separa producto terminado e insumo. | Bitácora de movimientos, mermas y ajustes queda pendiente. | Por validar |
| D07 | Pedido y despacho | Llaves locales por pedido y FK compuestas; entrega separada de renglón. | Permite entregas parciales y trazabilidad del lote efectivamente entregado. | Validar correspondencia SKU y cantidades entre relaciones. | Propuesto |
| D08 | Ruta logística | Catálogo RUTA y FK opcional en recepción y entrega. | Atiende alcance nombrado; no obliga a inventar paradas, vehículos ni conductores. | Detallar recorridos y zona más adelante. | Por validar |
| D09 | Telemetría | Vista de integración con códigos, fecha de recepción y ventana del lote. | Reúne con NoSQL usando tanque y timestamp, no replica lecturas en SQL. | Vinculación real y desambiguación a validar con el CSV. | Documentado / propuesto |
| D10 | Comercial | Precio pactado por renglón; ventas operativas derivadas de entregas. | Preserva historia sin dependencia SKU → precio de venta. | Facturas e impuestos no son alcance de este diseño. | Por validar |
| D11 | Calidad | Prueba por resultado individual, unidad opcional. | No asumir unidad única por tipo sin catálogo confirmado. | Si tipo determina unidad, extraer TIPO_PRUEBA antes de declarar FNBC. | Por validar |
| D12 | FNBC | Revisar todas las claves candidatas y determinantes declarados. | Criterio formal, no solo PK ni ausencia visual de duplicado. | Reevaluar con reglas validadas; no se certifica con datos de muestra. | Propuesto |


## Entrega 2 — Esquema relacional normalizado

PK = primaria; AK = candidata alterna única y no nula; FK = foránea; ? = admite nulo. Dominios lógicos, no DDL.

### Acopio

#### PRODUCTOR

Persona o empresa proveedora de leche

- PK: id_productor
- AK: tipo_documento, numero_documento
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_productor | Entero positivo | Sí |
| tipo_documento | Texto ≤ 10 caracteres | Sí |
| numero_documento | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| telefono | Texto ≤ 30 caracteres | No |


#### FINCA

Unidad productiva de origen

- PK: id_finca
- AK: codigo_finca
- FK: id_productor → PRODUCTOR(id_productor)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_finca | Entero positivo | Sí |
| codigo_finca | Texto ≤ 30 caracteres | Sí |
| id_productor | Entero positivo | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| municipio | Texto ≤ 80 caracteres | Sí |
| ubicacion | Texto ≤ 200 caracteres | No |


#### CENTRO_ACOPIO

Instalación receptora

- PK: id_centro
- AK: codigo_centro
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_centro | Entero positivo | Sí |
| codigo_centro | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| municipio | Texto ≤ 80 caracteres | Sí |


#### TANQUE

Equipo de almacenamiento en un centro

- PK: id_tanque
- AK: codigo_tanque
- FK: id_centro → CENTRO_ACOPIO(id_centro)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_tanque | Entero positivo | Sí |
| codigo_tanque | Texto ≤ 30 caracteres | Sí |
| id_centro | Entero positivo | Sí |
| capacidad_l | Decimal(12,3) > 0 | Sí |


#### RUTA

Ruta logística identificable, de recolección o distribución

- PK: id_ruta
- AK: codigo_ruta
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_ruta | Entero positivo | Sí |
| codigo_ruta | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| tipo | recolección \| distribución | Sí |


#### LOTE_ACOPIO

Mezcla trazable en un tanque durante un intervalo

- PK: id_lote_acopio
- AK: codigo_lote
- FK: id_tanque → TANQUE(id_tanque)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_lote_acopio | Entero positivo | Sí |
| codigo_lote | Texto ≤ 30 caracteres | Sí |
| id_tanque | Entero positivo | Sí |
| fecha_apertura | Fecha/hora con zona horaria | Sí |
| fecha_cierre | Fecha/hora con zona horaria | No |
| estado | abierto \| liberado \| cerrado | Sí |


#### RECEPCION

Ingreso de leche de una finca

- PK: id_recepcion
- AK: folio
- FK: id_finca → FINCA(id_finca); id_ruta → RUTA(id_ruta)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_recepcion | Entero positivo | Sí |
| folio | Texto ≤ 30 caracteres | Sí |
| id_finca | Entero positivo | Sí |
| id_ruta | Entero positivo | No |
| fecha_recepcion | Fecha/hora con zona horaria | Sí |
| volumen_l | Decimal(12,3) > 0 | Sí |
| temperatura_c | Decimal(5,2) en °C; rango por validar | Sí |


#### RECEPCION_SIN_LOTE

Recepción pendiente o rechazada, con su centro receptor

- PK: id_recepcion
- AK: —
- FK: id_recepcion → RECEPCION(id_recepcion); id_centro → CENTRO_ACOPIO(id_centro)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_recepcion | Entero positivo | Sí |
| id_centro | Entero positivo | Sí |
| estado | pendiente \| rechazada | Sí |


#### ASIGNACION_ACOPIO

Recepción aceptada y asignada a un lote

- PK: id_recepcion
- AK: —
- FK: id_recepcion → RECEPCION(id_recepcion); id_lote_acopio → LOTE_ACOPIO(id_lote_acopio)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_recepcion | Entero positivo | Sí |
| id_lote_acopio | Entero positivo | Sí |


#### PRUEBA_CALIDAD

Resultado individual de laboratorio por recepción

- PK: id_prueba
- AK: —
- FK: id_recepcion → RECEPCION(id_recepcion)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_prueba | Entero positivo | Sí |
| id_recepcion | Entero positivo | Sí |
| codigo_muestra | Texto ≤ 30 caracteres | Sí |
| tipo_prueba | Texto ≤ 50 caracteres | Sí |
| fecha_prueba | Fecha/hora con zona horaria | Sí |
| resultado | Texto ≤ 80 caracteres | Sí |
| unidad | Texto ≤ 20 caracteres | No |


### Producción

#### PRODUCTO

Producto terminado por SKU y presentación

- PK: id_producto
- AK: sku
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_producto | Entero positivo | Sí |
| sku | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| presentacion | Texto ≤ 60 caracteres | Sí |


#### LOTE_PRODUCCION

Fabricación de un producto terminado

- PK: id_lote_produccion
- AK: codigo_lote
- FK: id_producto → PRODUCTO(id_producto)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_lote_produccion | Entero positivo | Sí |
| codigo_lote | Texto ≤ 30 caracteres | Sí |
| id_producto | Entero positivo | Sí |
| fecha_produccion | Fecha/hora con zona horaria | Sí |
| vence_el | Fecha calendario | Sí |
| unidades_producidas | Entero > 0 | Sí |


#### CONSUMO_LECHE

Litros de un lote de acopio dedicados al lote producido

- PK: id_lote_produccion, id_lote_acopio
- AK: —
- FK: id_lote_produccion → LOTE_PRODUCCION(id_lote_produccion); id_lote_acopio → LOTE_ACOPIO(id_lote_acopio)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_lote_produccion | Entero positivo | Sí |
| id_lote_acopio | Entero positivo | Sí |
| volumen_l | Decimal(12,3) > 0 | Sí |


#### INSUMO

Catálogo de ingredientes y materiales auxiliares

- PK: id_insumo
- AK: codigo_insumo
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_insumo | Entero positivo | Sí |
| codigo_insumo | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| unidad_medida | Texto ≤ 20 caracteres | Sí |


#### LOTE_INSUMO

Partida de insumo recibida

- PK: id_lote_insumo
- AK: codigo_lote
- FK: id_insumo → INSUMO(id_insumo)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_lote_insumo | Entero positivo | Sí |
| codigo_lote | Texto ≤ 30 caracteres | Sí |
| id_insumo | Entero positivo | Sí |
| fecha_ingreso | Fecha/hora con zona horaria | Sí |
| vence_el | Fecha calendario | No |
| cantidad_ingresada | Decimal(12,3) > 0 | Sí |


#### CONSUMO_INSUMO

Cantidad acumulada de insumo usada por par de lotes

- PK: id_lote_produccion, id_lote_insumo
- AK: —
- FK: id_lote_produccion → LOTE_PRODUCCION(id_lote_produccion); id_lote_insumo → LOTE_INSUMO(id_lote_insumo)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_lote_produccion | Entero positivo | Sí |
| id_lote_insumo | Entero positivo | Sí |
| cantidad | Decimal(12,3) > 0 | Sí |


### Inventario

#### BODEGA

Ubicación de almacenamiento

- PK: id_bodega
- AK: codigo_bodega
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_bodega | Entero positivo | Sí |
| codigo_bodega | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |


#### INVENTARIO

Saldo de producto terminado por bodega y lote

- PK: id_bodega, id_lote_produccion
- AK: —
- FK: id_bodega → BODEGA(id_bodega); id_lote_produccion → LOTE_PRODUCCION(id_lote_produccion)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_bodega | Entero positivo | Sí |
| id_lote_produccion | Entero positivo | Sí |
| unidades_disponibles | Entero ≥ 0 | Sí |


#### INVENTARIO_INSUMO

Saldo de insumo por bodega y lote

- PK: id_bodega, id_lote_insumo
- AK: —
- FK: id_bodega → BODEGA(id_bodega); id_lote_insumo → LOTE_INSUMO(id_lote_insumo)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_bodega | Entero positivo | Sí |
| id_lote_insumo | Entero positivo | Sí |
| cantidad_disponible | Decimal(12,3) ≥ 0 | Sí |


### Comercial

#### CLIENTE

Comprador de productos terminados

- PK: id_cliente
- AK: tipo_documento, numero_documento
- FK: —

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_cliente | Entero positivo | Sí |
| tipo_documento | Texto ≤ 10 caracteres | Sí |
| numero_documento | Texto ≤ 30 caracteres | Sí |
| nombre | Texto ≤ 120 caracteres | Sí |
| tipo_cliente | Texto ≤ 40 caracteres | Sí |


#### PEDIDO

Solicitud comercial de un cliente

- PK: id_pedido
- AK: numero_pedido
- FK: id_cliente → CLIENTE(id_cliente)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_pedido | Entero positivo | Sí |
| numero_pedido | Texto ≤ 30 caracteres | Sí |
| id_cliente | Entero positivo | Sí |
| fecha_pedido | Fecha/hora con zona horaria | Sí |
| estado | borrador \| confirmado \| cerrado \| cancelado | Sí |


#### DETALLE_PEDIDO

Renglón de producto, cantidad y precio pactado

- PK: id_pedido, renglon
- AK: —
- FK: id_pedido → PEDIDO(id_pedido); id_producto → PRODUCTO(id_producto)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_pedido | Entero positivo | Sí |
| renglon | Entero > 0 | Sí |
| id_producto | Entero positivo | Sí |
| unidades_pedidas | Entero > 0 | Sí |
| precio_unitario_cop | Decimal(14,2) ≥ 0, COP | Sí |


#### ENTREGA

Entrega total o parcial de un pedido

- PK: id_pedido, numero_entrega
- AK: —
- FK: id_pedido → PEDIDO(id_pedido); id_ruta → RUTA(id_ruta)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_pedido | Entero positivo | Sí |
| numero_entrega | Entero > 0 | Sí |
| id_ruta | Entero positivo | No |
| fecha_entrega | Fecha/hora con zona horaria | No |
| estado | planeada \| despachada \| entregada \| cancelada | Sí |


#### DESPACHO_LOTE

Unidades asignadas a entrega, renglón, bodega y lote

- PK: id_pedido, numero_entrega, renglon, id_bodega, id_lote_produccion
- AK: —
- FK: (id_pedido, numero_entrega) → ENTREGA(id_pedido, numero_entrega); (id_pedido, renglon) → DETALLE_PEDIDO(id_pedido, renglon); (id_bodega, id_lote_produccion) → INVENTARIO(id_bodega, id_lote_produccion)

| Atributo | Dominio | Requerido |
| --- | --- | --- |
| id_pedido | Entero positivo | Sí |
| numero_entrega | Entero > 0 | Sí |
| renglon | Entero > 0 | Sí |
| id_bodega | Entero positivo | Sí |
| id_lote_produccion | Entero positivo | Sí |
| unidades_despachadas | Entero > 0 | Sí |


### Mapeo y normalización

Entidad fuerte → relación independiente; dependiente → PK del propietario + clave parcial (DETALLE_PEDIDO, ENTREGA); 1:N → FK en N; N:M → tabla puente con llaves de ambas partes; 1:1 → PK/FK en la rama opcional; atributos multivaluados → filas independientes, compuestos → componentes atómicos.

| Dependencia | Fundamento |
| --- | --- |
| id_pedido → fecha_pedido, id_cliente | Identidad de la cabecera |
| id_cliente → nombre_cliente | Catálogo cliente |
| id_producto → nombre_producto | Catálogo producto |
| (id_pedido, renglon) → id_producto, unidades, precio | Hechos del renglón; precio pactado |


#### 0 · Registro sin normalizar

`VENTA(Pedido, Fecha, Cliente, NombreCliente, {Renglón, SKU, NombreProducto, Cantidad, Precio})`

Una lista de renglones en una sola celda no permite identificar ni consultar cada hecho.

#### 1FN · Atomicidad

`VENTA(id_pedido, renglon, fecha_pedido, id_cliente, nombre_cliente, id_producto, nombre_producto, unidades, precio)`

Una fila por renglón, una celda por valor; llave candidata (id_pedido, renglon).

#### 2FN · Dependencia completa

`CABECERA(id_pedido, fecha_pedido, id_cliente, nombre_cliente) + LINEA(id_pedido, renglon, id_producto, nombre_producto, unidades, precio)`

id_pedido determina fecha y cliente; separar la parte dependiente de la llave.

#### 3FN · Independencia transitiva

`PEDIDO(id_pedido, fecha_pedido, id_cliente) + CLIENTE(id_cliente, nombre_cliente) + PRODUCTO(id_producto, nombre_producto) + DETALLE_PEDIDO(id_pedido, renglon, id_producto, unidades, precio)`

id_cliente → nombre_cliente e id_producto → nombre_producto se conservan en catálogos; el detalle retiene únicamente hechos de la línea.

#### FNBC · Determinantes superllave

`Cada determinante no trivial de las DF asumidas es una superllave de su relación.`

No hay determinantes parciales o transitivos adicionales según reglas declaradas. Si se valida una nueva DF, revisar la descomposición.

### Anomalías prevenidas

- Inserción: registrar cliente/producto sin pedido.
- Actualización: cambio de nombre en un único catálogo.
- Eliminación: borrar detalle de un borrador no elimina cliente, producto ni lote.

### Demostración de FNBC condicionada

Se asume que las únicas DF no triviales son las implicadas por las claves declaradas (nombre, municipio, muestra, tipo de prueba o unidad no se asumen únicos). Para cada llave candidata K, K⁺ contiene toda la fila; una vez validadas las reglas, ninguna DF con determinante distinto de superllave debe permanecer.

| Relación | DF de claves candidatas | Resultado bajo supuestos |
| --- | --- | --- |
| PRODUCTOR | (id_productor) → restantes; (tipo_documento, numero_documento) → restantes | FNBC |
| FINCA | (id_finca) → restantes; (codigo_finca) → restantes | FNBC |
| CENTRO_ACOPIO | (id_centro) → restantes; (codigo_centro) → restantes | FNBC |
| TANQUE | (id_tanque) → restantes; (codigo_tanque) → restantes | FNBC |
| RUTA | (id_ruta) → restantes; (codigo_ruta) → restantes | FNBC |
| LOTE_ACOPIO | (id_lote_acopio) → restantes; (codigo_lote) → restantes | FNBC |
| RECEPCION | (id_recepcion) → restantes; (folio) → restantes | FNBC |
| RECEPCION_SIN_LOTE | (id_recepcion) → restantes | FNBC |
| ASIGNACION_ACOPIO | (id_recepcion) → restantes | FNBC |
| PRUEBA_CALIDAD | (id_prueba) → restantes | FNBC |
| PRODUCTO | (id_producto) → restantes; (sku) → restantes | FNBC |
| LOTE_PRODUCCION | (id_lote_produccion) → restantes; (codigo_lote) → restantes | FNBC |
| CONSUMO_LECHE | (id_lote_produccion, id_lote_acopio) → restantes | FNBC |
| INSUMO | (id_insumo) → restantes; (codigo_insumo) → restantes | FNBC |
| LOTE_INSUMO | (id_lote_insumo) → restantes; (codigo_lote) → restantes | FNBC |
| CONSUMO_INSUMO | (id_lote_produccion, id_lote_insumo) → restantes | FNBC |
| BODEGA | (id_bodega) → restantes; (codigo_bodega) → restantes | FNBC |
| INVENTARIO | (id_bodega, id_lote_produccion) → restantes | FNBC |
| INVENTARIO_INSUMO | (id_bodega, id_lote_insumo) → restantes | FNBC |
| CLIENTE | (id_cliente) → restantes; (tipo_documento, numero_documento) → restantes | FNBC |
| PEDIDO | (id_pedido) → restantes; (numero_pedido) → restantes | FNBC |
| DETALLE_PEDIDO | (id_pedido, renglon) → restantes | FNBC |
| ENTREGA | (id_pedido, numero_entrega) → restantes | FNBC |
| DESPACHO_LOTE | (id_pedido, numero_entrega, renglon, id_bodega, id_lote_produccion) → restantes | FNBC |


En la relación VENTA, separar CLIENTE por id_cliente, PRODUCTO por id_producto y PEDIDO por id_pedido es sin pérdida: en cada intersección la llave determina toda una proyección. Las cuatro dependencias originales quedan localmente verificables; por transitividad de Armstrong se recuperan las derivadas. Esta es una prueba para VENTA, no para una tabla universal hipotética. La rama de recepción es reconstruible por unión de estados excluyentes: pendientes/rechazadas por RECEPCION_SIN_LOTE y aceptadas por ASIGNACION → LOTE_ACOPIO → TANQUE → CENTRO_ACOPIO; el XOR y el centro deben validarse al aceptar.

### Integridad y plan de pruebas

Entidad: PK y AK únicas/no nulas; referencial: FK válidas, nullable solo donde se permite; dominio: tipos/rangos/estados; reglas transversales: transacción, triggers/servicio según el motor futuro.

| Caso | Entrada / acción | Resultado esperado (no ejecutado) | Regla |
| --- | --- | --- | --- |
| V01 | Duplicar folio, código o documento de catálogo | Rechazo por UNIQUE | RN01–03 |
| V02 | Crear recepción sin finca existente | Rechazo FK | RN03 |
| V03 | Asignar recepción a lote del centro incorrecto; o dejarla en ambas ramas | Rechazo transaccional XOR / centro | RN04 |
| V04 | Solapar lotes en tanque o superar capacidad | Rechazo por validación de intervalo y agregado | RN05 |
| V05 | Usar lote no liberado o consumir más litros que los aceptados | Rechazo, no reajustar saldo | RN07–08 |
| V06 | Insertar registro con cero litros o fecha incoherente | Rechazo CHECK / validación | RN03, RN07 |
| V07 | Despachar lote de SKU distinto, vencido o sin saldo | Rechazo y rollback | RN14–15 |
| V08 | Compartir renglón 1 entre dos pedidos distintos | Permitido; FK compuesta impide cruzarlos | RN11–14 |
| V09 | Filtrar lote producido y entregas entregadas; unir a acopio, finca y cliente | Se obtienen clientes y orígenes sin perder asociaciones; telemetría en fase NoSQL | RN16 |
| V10 | Tratar dos recepciones en mismo tanque/fecha como un único registro | No fusionar; folio identifica evento | RN16 |


### Trazabilidad e integración IoT

Contrato lógico de integración: (codigo_lote_acopio, codigo_tanque, fecha_recepcion_utc, folio) + inicio/fin de almacenamiento. El trío lote–tanque–fecha es la llave común pedida por la propuesta; folio preserva unicidad si hay coincidencia de timestamp. La vista se deriva de RECEPCION → ASIGNACION_ACOPIO → LOTE_ACOPIO → TANQUE. Para almacenar telemetría, buscar lecturas por código de tanque e intervalo [fecha_apertura, fecha_cierre), restringiendo la exposición temporal de cada recepción desde su llegada. La temperatura de recepción NO sustituye el historial térmico. Un lote aún abierto usa corte de consulta; mapeo de IDs, timezone y frecuencia del CSV por validar.

Consulta conceptual: seleccionar lote producido X → CONSUMO_LECHE → LOTE_ACOPIO → ASIGNACION_ACOPIO → RECEPCION → FINCA → PRODUCTOR. Rama comercial: LOTE_PRODUCCION → INVENTARIO → DESPACHO_LOTE → ENTREGA (estado entregada) → PEDIDO → CLIENTE. Proyectar cliente, lote y recepción; evitar multiplicar agregados de los dos brazos.

Ejemplo ilustrativo, no real: LP-105 (yogur) consume 120 L de AC-012, que reúne REC-023 y REC-024 de dos fincas. PED-041 contiene un renglón de yogur; entrega 1 recibe 20 unidades de LP-105 desde BOD-1. Con AC-012 y el tanque T-03 se consulta la ventana de lecturas IoT; las pruebas de cada recepción permanecen separadas.

### Validaciones y límites abiertos

Validar con acopio y calidad: división o mezcla de recepciones, transferencias de tanque, umbrales y unidad por tipo de prueba. Con producción y bodega: lotes multiproducto, mermas, traslados, devoluciones y caducidad de materia prima. Con ventas: repetición de SKU, precios y devoluciones. Con arquitectura: proveedor de nube, correspondencia de códigos IoT, métricas/RPO/RTO. No se afirma haber entrevistado responsables ni realizado pruebas con datos reales.

### Fuentes documentales

| Clave | Archivo | Localización |
| --- | --- | --- |
| F1 | Propuesta proyecto integrador_Arquitectura y Modelado y Construcción de BDRelacionales.docx | §§1–7.3: problema, alcance, integración, calidad y seguridad. |
| F2 | Proyecto-integrador-y-Saber-1.pdf | pp.2–6, 9–15: seis procesos y alcance relacional. |
| F3 | Modelado-y-Construcción-de-BD-relacionales(1).pdf | pp.5–10 y 12–18: evidencia, TID-A1, trazabilidad. |
| F4 | Modelado-Relacional-y-Proyecto-Integrador(1).pdf | pp.2–7, 9–12: arquitectura, dataset y entregables. |
| F5 | Sesión 02-05-Modelado-y-normalización-de-datos-relacionales(1).pptx | diap.3–20: transformación, reglas, dependencias y FNBC. |
| F6 | 20261128-Modelado-y-normalización-de-datos-relacionales.pptx | diap.4–19, 21–23: requerimientos, modelos, álgebra, bibliografía. |
| F7 | --Modelado-y-Construcción-de-Bases-de-Datos-Relacionales.pptx | diap.3–9: resultados de aprendizaje y cronograma. |
| A1 | Borradores Notion: modelo_lacteos_del_valle y esquema_normalizado_lacteos_del_valle | Antecedentes de diseño; versión ampliada sin alterar originales. |


Bibliografía de clase: Elmasri y Navathe (2016), Fundamentos de sistemas de bases de datos, 7.ª ed.; Coronel y Morris (2019), Database Systems, 13.ª ed.; Date (2019), Database Design and Relational Theory, 2.ª ed.; DAMA International (2017), DAMA-DMBOK, 2.ª ed.
