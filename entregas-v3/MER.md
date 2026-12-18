# MER vigente — PostgreSQL

10 relaciones; pata de gallo. Cada FK obligatoria apunta a un padre; cada padre admite 0..N hijos. El detalle tiene PK compuesta. La muestra contiene siete mediciones por lectura; no se presupone ese número en operación futura.

```mermaid
erDiagram
    CENTROS_ACOPIO ||..o{ PRODUCTORES : "centro_id"
    CENTROS_ACOPIO ||..o{ TANQUES : "centro_id"
    PRODUCTORES ||..o{ LOTES : "productor_id"
    TANQUES ||..o{ LOTES : "tanque_id"
    TANQUES ||..o{ SENSORES : "tanque_id"
    TIPOS_SENSOR ||..o{ SENSORES : "tipo_sensor"
    LOTES ||..o{ LECTURAS_SENSORES : "lote_id"
    LECTURAS_SENSORES ||--o{ MEDICIONES_SENSOR : "lectura_id"
    SENSORES ||--o{ MEDICIONES_SENSOR : "sensor_id"
    LOTES ||..o{ PRUEBAS_CALIDAD : "lote_id"
    TANQUES ||..o{ EVENTOS_OPERATIVOS : "tanque_id"
    CENTROS_ACOPIO {
        varchar centro_id PK
        text nombre
        text municipio
        text departamento
    }
    PRODUCTORES {
        varchar productor_id PK
        text nombre_ficticio
        varchar centro_id FK
        text tipo_unidad
    }
    TANQUES {
        varchar tanque_id PK
        varchar centro_id FK
        text codigo UK
        numeric capacidad_litros
        text material
        text estado_operativo
        date fecha_instalacion
    }
    LOTES {
        varchar lote_id PK
        varchar productor_id FK
        varchar tanque_id FK
        timestamptz fecha_recepcion
        numeric volumen_litros
        text estado_lote
        text origen_dato
    }
    TIPOS_SENSOR {
        text tipo_sensor PK
        text variable
        text unidad
    }
    SENSORES {
        varchar sensor_id PK
        varchar tanque_id FK
        text tipo_sensor FK
        text ubicacion
        text estado
        text origen_dato
    }
    LECTURAS_SENSORES {
        varchar lectura_id PK
        varchar lote_id FK
        timestamptz fecha_hora
        text estado_agitacion
        text estado_lectura
        text origen_dato
    }
    MEDICIONES_SENSOR {
        varchar lectura_id PK,FK
        varchar sensor_id PK,FK
        numeric valor PK,FK
    }
    PRUEBAS_CALIDAD {
        varchar prueba_id PK
        varchar lote_id FK
        timestamptz fecha_hora_muestreo
        numeric grasa_pct
        numeric proteina_pct
        numeric acidez_pct_acido_lactico
        bigint recuento_microbiano_ufc_ml
        text resultado_general
        text origen_dato
        text nota
    }
    EVENTOS_OPERATIVOS {
        varchar evento_id PK
        timestamptz fecha_hora
        varchar tanque_id FK
        text tipo_evento
        text severidad
        text descripcion
        boolean atendido
        text origen_dato
    }
```
