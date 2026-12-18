# Proyecto-Lacteos

Plataforma de gestión y trazabilidad — Lácteos del Valle S.A.S.

## Versión vigente 3.0 · TID-A3 · PostgreSQL

- [Informe técnico y bitácora de decisiones](entregas-v3/README.md)
- [MER vigente](entregas-v3/MER.md)
- [Diccionario de datos](entregas-v3/diccionario_datos.csv)
- [Modelo JSON](entregas-v3/modelo.json)
- [DDL PostgreSQL](entregas-v3/01_estructura.sql)
- [Transformación y carga](entregas-v3/02_cargar.py)
- [Validaciones y planes de ejecución](entregas-v3/03_validacion.sql)
- [Auditoría de los JSON originales](entregas-v3/auditoria_origen.json)

Versión basada en ocho exportaciones MongoDB; 10 tablas y 13.678 filas cargadas y verificadas en PostgreSQL 17.12 (modo autónomo local, sin servicio TCP publicado). [Evidencias](entregas-v3/evidencia_postgresql_17.txt).

## Antecedentes · versión 2.0

[Entregas 1 y 2 anteriores](entregas-v2/README.md). Alcance ampliado de producción y ventas, no respaldado aún por las ocho colecciones. No utilizar esos diagramas como el MER vigente.

[Presentación web v3.0](https://lacteos-del-valle-modelado-relacional.vigilantwalnut8.chatgpt.site)
