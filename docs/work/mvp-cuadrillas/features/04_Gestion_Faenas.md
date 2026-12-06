# F04 — Publicación y gestión estructurada de faenas

**Prioridad A habilitante · funcionalidad.** Dependencias 01, 03 opcional; consumidores 02, 05–08, 11–15. Backend propietario. Una faena demo representa una jornada/turno; faenas de varios días se descomponen en tramos explícitos, no multiplicar jornadas sin modelo.

## Flujo

Contratista crea borrador manual o desde extracción F02; revisa fechas, lugar, pago, capacidad, competencias, transporte y requisitos; publica tras confirmación explícita. Panel permite consultar y editar mientras se respetan compromisos. El trabajador ve condiciones canónicas antes de aceptar. Si se cambia una condición material, notificar y obtener nueva aceptación donde corresponda, con revisión humana de compromisos ya existentes; nunca alterar recibos históricos.

## DTO y reglas

`FaenaDraft`: title, location_label, start_at/end_at UTC con timezone, capacity entero 1..límite configurable, pay_amount_minor entero no negativo (si falta pago, no publicar), currency, pay_unit `JORNADA|HORA|TRATO` (demo JORNADA; no calcular producción/pago real), required_skills códigos, transport_options `{id,mode, pickup_zone, departure_at, seats, resource_id?}`, requisitos operacionales explicables y notas. `terms_version` se incrementa en cambios materiales; `version` en toda mutación. `state=DRAFT|PUBLISHED|CLOSED|CANCELLED`. `location_label` público de faena, sin domicilios de trabajadores. `terms_hash` de JSON canónico (campos que el trabajador debe aceptar), fechas ISO, claves ordenadas. Separar precio declarado de cumplimiento normativo; F09 opcional no bloquea por timeout ni etiqueta legal sin evidencia; inconsistencias requieren revisión.

- `POST /api/faenas` crea DRAFT; `PATCH /api/faenas/{id}` `expected_version`; `POST /api/faenas/{id}/publish` con `expected_version` y acción explícita; `GET /api/faenas?state=&date=`; `GET /api/faenas/{id}`; `POST /api/faenas/{id}/close` y `/cancel` con motivo y revisión.
- Publicación idempotente devuelve faena, `terms_version`, `terms_hash`, snapshot de términos; emite `faena.published` y permite motor solo después de commit.
- Validar zona y offset, fecha inicio posterior al momento para nueva convocatoria, fin>inicio, punto de encuentro y horario transporte coherentes (incluye estimación de viaje si se conoce), cupos positivos, no reducir capacidad bajo ocupación actual. No publicar si faltan condiciones críticas ni si texto contradice datos.
- Cambios de título no material vs. pago, horario, lugar, condiciones, transporte requerido material. Aumento de cupos/parada adicional no altera condiciones aceptadas si son independientes; mantener `terms_version` de ofertas vigentes si no se cambian sus términos, versionar disponibilidad global. F08 usa este servicio. Reducción/cancelación de oferta antes de confirmar → expiración/invalida propuestas y avisa; compromiso existente requiere resolución autorizada, no cancelación unilateral automática.

## Implementación

- Dominio con `validate_draft`, `validate_publish`, `classify_change`, `snapshot_terms(assignment_option)` y repositorio transaccional. No duplicar en frontend/LLM.
- Historial de versión y eventos, idempotencia, aislamiento de tenant, RBAC. Outbox para avisos relevantes; no llamar proveedor durante commit.
- UI contratista: listado y estado, wizard breve (identidad/horario, cupos/requisitos, pago/transporte, revisión), validación inline, resumen final, confirmación de cambios materiales. UI trabajador obtiene vista de oferta por asignación propia.
- Importación de faenas recurrentes opcional: duplicar como nuevo borrador con fechas y capacidad explícitas; no copiar personas ni confirmaciones.

| Test | Resultado exigido |
|---|---|
| F01 borrador incompleto | persiste opcionalmente, no publica |
| F02 pago desconocido o horario inválido | 422 y detalle |
| F03 publicación repetida | un evento y una faena publicada |
| F04 cupo reducido bajo reservas/confirmados | 409 |
| F05 actualización simultánea | control de versión, sin pérdida de datos |
| F06 cambio de remuneración tras oferta | oferta antigua inválida, nueva aceptación necesaria; recibo histórico inmutable |
| F07 otro tenant consulta o edita | denegado |
| F08 cambio What-If sin alterar condiciones aceptadas | versiona recurso, respeta compromisos |
| F09 cierre con pendientes | advertencia/revisión; no borra historial |

**DoD:** crear A y B reales en DB sintética, consultar estado desde panel y F05, publicar solo tras acción humana, pruebas de concurrencia/versiones. No simular integración de pagos, contrato ni normativa.
