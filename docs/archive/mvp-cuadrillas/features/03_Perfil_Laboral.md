# F03 — Perfil laboral reutilizable y disponibilidad

**Prioridad B habilitante.** Dependencias 01; consumidores 02, 05, 06, 09, 10. Propiedad backend + agentes. Perfil no equivale a identidad verificada ni CV certificado.

## Objetivo y flujo

Registrar una sola vez por voz/texto o formulario accesible una ficha mínima que permita convocatorias compatibles y continuidad. Contratista puede importar su base existente sintética con autorización y contacto opt-in; no abrir marketplace. Trabajador revisa su propia ficha, actualiza disponibilidad, habilidades declaradas, zona/punto de recogida, transporte y preferencias. Evitar formularios repetitivos y uso de atributos sensibles. No excluir por idioma, nacionalidad, género, edad, origen ni historial negativo. Idioma solo comunicación.

## Modelo y API

`Worker`: campos en 01, `alias` 1–80, `language` código soportado, `skills_declared` conjunto de códigos del catálogo (cosecha, poda, raleo, embalaje, otros aprobados), `availability_intervals` con inicio/fin y zona, `transport_options` lista de `SELF` o pickup_zone IDs, `preferences` con preferencia de zona, horario, faena y remuneración mínima declarada opcional; preferencia no es restricción dura salvo declaración explícita. `availability_status=KNOWN|UNKNOWN`; UNKNOWN nunca se asume disponible, solicitar aclaración. `profile_version`, `updated_at`, `active`, `contact_consent_at` en WorkerChannel. No pedir RUT, documento, domicilio exacto, biometría ni foto en demo. Evidencia documental futura se referencia por ID de F09 sin exponerla al optimizador.

- `POST /api/workers` rol autorizado, idempotente; si ya existe subject vinculado, mostrar conflicto y proceso de vinculación, no duplicar.
- `GET /api/workers/me` trabajador; `GET /api/workers` contratista, devuelve solo campos operacionales, filtros/cursores.
- `PATCH /api/workers/{id}` trabajador propio o corrección autorizada, `expected_version`, cambios parciales explícitos; `null` distinto de omitir. Registrar `worker.updated`; notificar motor que futuras propuestas se recalculen.
- `POST /api/workers/import` opcional, valida CSV sintético completo primero, retorna filas rechazadas sin mutaciones parciales (o batch atomic explícito); no guardar archivo crudo. No enviar mensajes a personas sin autorización.

Ejemplo sintético (fechas solo de ejemplo):
```json
{"alias":"W03","language":"es","skills_declared":["COSECHA"],"availability_intervals":[{"start_at":"2026-12-06T10:00:00Z","end_at":"2026-12-06T19:00:00Z"}],"transport_options":[{"mode":"PICKUP","pickup_zone":"NORTE"}],"preferences":{"preferred_zones":["NORTE"]}}
```

## Reglas y algoritmo de disponibilidad

Validar `end>start`, fusionar intervalos adyacentes/solapados de disponibilidad con el mismo significado, no convertir indisponibilidad explícita en disponibilidad por fusión. Una faena debe quedar cubierta íntegramente por disponibilidad y tiempos de transporte requeridos; aplicar F05. Bloqueos provienen de Assignment vigente, no mantener calendario duplicado. Si se cambia disponibilidad después de confirmar, conservar compromiso, mostrar conflicto al trabajador y ofrecer cancelación explícita/revisión; no reasignar a la fuerza. Desactivar perfil impide nuevas propuestas, no borra eventos ni compromisos existentes. Permitir rectificación y retiro de contacto; retención/deletion sujetos a revisión legal.

## UI y agente

Ficha de pasos breves: habilidades → fechas/horario → transporte → preferencias → resumen y guardar. Modo «no sé» solicita aclaración, no penaliza. Calendario con ocupaciones, disponibilidad y conflictos, visible solo para actor autorizado; trabajador puede rechazar propuestas sin castigo. Mostrar experiencia como «declarada», no validada. Comparador opcional de ofertas: pago con unidad, duración, traslado/costo solo si declarado, no estimar ingresos garantizados; permitir selección sin priorizar por interés comercial del contratista.

## Tareas

1. Definir catálogo y DTO, repositorio y migración aditiva; fixtures W01–W10 con diversidad operacional sin atributos sensibles.
2. Implementar API con versión, autenticación, pertenencia y eventos; servicio `is_available(worker, interval)` puro para F05.
3. Integrar intención de registro/actualización F02; mostrar resumen antes de ejecutar. UI worker y búsqueda limitada del contratista.
4. Probar aislamiento, duplicados, cambios concurrentes y disponibilidad desconocida. No agregar OCR ni identidad en esta feature.

| Test | Caso | Resultado |
|---|---|---|
| P01 | registro repetido misma clave | mismo worker_id |
| P02 | intervalo inválido/zona desconocida | 422 |
| P03 | perfil sin disponibilidad | UNKNOWN y no elegible |
| P04 | actualización con versión vieja | 409, recargar |
| P05 | cambio de idioma | mensajes cambian; ranking idéntico |
| P06 | cambio horario con cupo confirmado | conserva compromiso; pide resolución |
| P07 | trabajador accede a ficha ajena | 403/404 sin fuga |
| P08 | opt-out | sin nuevas convocatorias; historial conservado según política |

**DoD:** perfil sintético completo, actualización por voz/texto si F02 real, motor consume snapshot común, tests anteriores y panel sin PII. Evidencia de facilidad de uso solo con medición, no declarar ahorro sin prueba.
