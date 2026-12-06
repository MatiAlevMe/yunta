# F12 — Exportación de listado operacional preparado para administración

**Prioridad C soporte · funcionalidad.** Depende 04, 06; 13/09 opcionales. Backend y frontend. El blueprint habla de nómina, pero ADR vigente solo permite CSV genérico opcional. Propuesta no implica contrato, pago, liquidación, Mi DT ni compatibilidad con ERP. No crear documentos con apariencia oficial.

## Flujo y alcance

Contratista autorizado abre faena, revisa confirmados/estados, elige descargar listado CSV de coordinación para revisión administrativa. Incluye identificadores internos, condiciones declaradas, aceptación y asistencia/prueba si disponible. No exportar RUT, direcciones, contactos, documentos, datos bancarios ni respuestas de evaluación; datos reales requieren propósito y política aprobada. El CSV tiene etiqueta explícita de fuente y límites. Si se requiere formato de terceros después, primero confirmar schema/documentación y realizar test de importación real; no usar nombres/logos de ERP ni afirmar compatibilidad sin evidencia.

## Contrato

`GET /api/faenas/{id}/roster.csv?include=confirmed|operational` autenticado, tenant derivado. `confirmed` incluye CONFIRMADA/ASISTIO/NO_ASISTIO según historial; `operational` incluye estados adicionales autorizados y explícitos, no confundir lista de espera con personal contratado. Lectura transaccional consistente, cabecera `Content-Type:text/csv; charset=utf-8`, `Content-Disposition: attachment; filename="yunta-faena-<safe_id>-<date>.csv"`, `Cache-Control:no-store`. Esquema v1 UTF-8 (BOM opcional documentado), delimitador coma, RFC4180, fecha UTC ISO; exportar timezone aparte, no fórmulas. Columnas:

```csv
schema_version,provenance,faena_id,worker_id,assignment_id,state,start_at,end_at,timezone,pay_amount_minor,currency,pay_unit,accepted_at,terms_version,receipt_id,proof_status,generated_at
```

Campos pago son condiciones declaradas, no pago efectuado, y solo si ampliación aprobada; corte vigente usar subset sin campos no autorizados. `proof_status` vacío si F13 no disponible. Sanitizar celdas de texto que comiencen con `=`, `+`, `-`, `@`, tab/CR u otras variantes de inyección de fórmulas (prefijo seguro, documentado); validar IDs y nombres de archivo, no exponer notas libres. Usar librería CSV, no concatenación manual. Orden estable por faena/assignment/worker. Registrar `export.generated` con actor, filtros, conteo, schema_version y fecha, no contenido. Sin almacenar archivo en ruta pública; streaming o buffer acotado. Paginación/limite para exportación grande, demo pequeña.

## UI y pruebas

Botón «Descargar listado operacional (CSV)», confirmación de alcance y nota «No equivale a contrato ni formalización». Deshabilitado si sin permiso/feature flag. Error de red no genera éxito ficticio. X01 parsear CSV y comparar DB snapshot; X02 caracteres especiales y fórmula injection; X03 otro tenant/rol worker denegado; X04 sin registros devuelve cabecera válida; X05 historial y timestamps correctos; X06 sin proof no inventar estado; X07 solo columnas permitidas; X08 auditoría sin PII; X09 no descarga pública; X10 fixture visible synthetic. No prometer API de terceros.

**DoD:** descarga real abierta y verificable en demo, contiene aceptaciones con recibo operativo y estado, sin campos no autorizados. No dedicar más tiempo de demo que al motor/impacto.
