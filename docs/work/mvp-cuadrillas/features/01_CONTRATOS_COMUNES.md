# 01 — Contratos comunes de integración (propuesta)

**Leer antes de cualquier feature.** Este documento define el contrato candidato para la visión ampliada; si el ADR/implementación aprobada difiere, el integrador realiza una reconciliación explícita. No crear variantes privadas de los mismos DTO, tablas, estados o rutas. Los nombres son canónicos dentro del paquete, no APIs ya disponibles.

## 1. Arquitectura mínima y propiedad

Preferir un monolito modular Python/FastAPI/Pydantic con una sola DB transaccional y un frontend, reutilizando `voice/` existente. SQLite para demo de una instancia (transacciones serializadas, `BEGIN IMMEDIATE`, WAL si procede, timeout/reintento acotado); PostgreSQL si ya se aprueba o se requiere concurrencia distribuida (bloqueos de filas y orden estable). No usar ambos a la vez en la demo. No introducir dependencias o CI sin autorización. Motor puro en `optimization/`, canal en `channels/`, extracción en `agents/`, UI en `frontend/`, persistencia y reglas en `backend/`, módulos de voz existentes sin duplicar. El framework UI y la librería matemática se fijan mediante ADR. Rutas propuestas `backend/api/`, `backend/domain/`, `backend/services/`, `backend/persistence/`, `backend/fixtures/`; adaptar a la estructura vigente, no crear scaffolds redundantes.

- Backend: único escritor de estado operacional, autorizaciones, transacciones, deduplicación, eventos y outbox.
- Agentes: interpretación estructurada, ningún acceso de escritura directo; texto externo no es instrucción confiable.
- Optimización: función pura sobre snapshot, devuelve propuestas, razones, cotas y versión; no reserva ni envía.
- Canales: entrega/recepción, no deciden cupos. Voz: STT/TTS, no decide identidad ni intención por sí sola.
- Frontend: lee proyecciones; muta por API, no calcula la verdad operacional.
- Simulación: aislada de DB real y proveedores, reutiliza política pura sin side effects.

## 2. Convenciones

IDs opacos UUID/ULID o IDs deterministas exclusivamente para fixture. `tenant_id` obligatorio en todo objeto persistido/consulta. Derivar tenant y rol de sesión autenticada; no confiar en identificadores aportados por cliente. Roles mínimos `CONTRACTOR`, `WORKER`, `SYSTEM`, `REVIEWER` (alcance explícito); demo autenticada con cuentas ficticias, no auth omitida. Tiempos ISO 8601 UTC en almacenamiento; zona IANA por faena (`America/Santiago` fixture); intervalos semiabiertos `[start_at,end_at)`, validar zona/offset y solapamiento `s1<e2 && s2<e1`. Fecha operativa derivada en zona de la faena. Dinero entero en unidad mínima, moneda ISO 4217, sin floats; CLP sin decimales. `country_pack` aporta idioma/moneda/zona/formatos; no usa nacionalidad para asignar.

DTOs estrictos (tipos, enums, límites, `extra=forbid` para comandos internos); IDs externos de proveedor opacos; validación estructural 422, falta auth 401, prohibido 403 o 404 según política, conflicto 409, proveedor no disponible 503, rate limit 429. Error uniforme: `{error:{code,message,details,request_id,retryable}}` sin secretos/PII. Lecturas paginadas y filtradas por tenant. Mutaciones con `Idempotency-Key`, almacenamiento del hash de payload normalizado y resultado; misma clave y payload devuelve resultado original; distinta carga → 409. Acciones internas con `command_id` derivado de evento. Fecha servidor autoritativa; timestamp del dispositivo se guarda separado como declarado.

## 3. Modelo lógico único

| Entidad | Campos mínimos y restricción |
|---|---|
| Tenant | id, display_name, country_pack, timezone, demo_mode |
| Worker | id, tenant_id, alias, language, skills_declared[], availability_intervals[], transport_options[], preferences, profile_version, active; contacto en tabla restringida |
| WorkerChannel | worker_id, provider, external_subject_ref, consent_contact_at, active; clave única tenant+provider+subject; no contactos en logs |
| Faena | id, tenant_id, title, location_label, start_at,end_at,timezone, capacity, pay_amount_minor,currency,pay_unit, required_skills[], transport_options[], state, version, terms_version; un tramo/jornada por unidad demo |
| TransportOption | id, faena_id, pickup_zone, departure_at, seats, mode; `SELF` no consume bus; recursos compartidos tienen resource_id y capacidad global por tramo |
| Application/Assignment | id, tenant_id, worker_id, faena_id, state, reserved_until, accepted_at, terms_version, transport_option_id, version, reason, replaced_assignment_id nullable; identidad estable por intento; un intento activo por par |
| AcceptanceReceipt | id, assignment_id, terms_version, accepted_at, actor_id, channel, terms_hash, snapshot_terms, message_event_id; inmutable; no contrato |
| OperationalEvent | id, tenant_id, type, aggregate_id, aggregate_version, actor_type/id, occurred_at, recorded_at, correlation_id, causation_id, data_minimal, provenance, demo_run_id |
| Outbox | id,event_id,recipient_ref,template_code,payload_minimal, dedupe_key, state, attempts,next_retry_at, provider_message_id; nunca confirmar por callback de entrega |
| Scenario | id, tenant_id, input_snapshot_version/hash, changes, baseline, proposed, expiry, status; ejecución solo bajo autorización y versión vigente |
| Evidence | subject_ref, source, retrieved_at, evidence_status, summary, reference, expires_at?, provenance; no documentos sensibles crudos |
| JornadaProof | assignment_id único, checkin/out reports, worker_ack, contractor_ack, status, version, disputes; referencia eventos, no duplica la asistencia |
| Evaluation | assignment_id, direction, reporter_ref restringida, answers, status, version, corrected_at; única por dirección, hechos declarados |

Campos extra por feature en su archivo; si una entidad ya existe, migrar aditivamente tras revisión. No duplicar `ASISTIO` con otra tabla como fuente de cupos. No usar nombres, teléfonos, RUT, fotos o audios reales en Git. Demo con IDs W01… y A/B.

## 4. Estados e invariantes

Faena: `DRAFT → PUBLISHED → CLOSED` o `CANCELLED`; cambios materiales crean nueva `terms_version` y requieren aceptación nueva si son legítimos; jamás modificar compromisos silenciosamente. Cerrar no cancela confirmaciones ni obligaciones. Estados de Assignment (ampliación de FR-06): `EN_ESPERA`, `OFERTA_ENVIADA`, `RESERVADA`, `CONFIRMADA`, `RECHAZADA`, `EXPIRADA`, `CANCELADA`, `ASISTIO`, `NO_ASISTIO`. `RESERVADA` requiere expiración y ocupa cupo; `OFERTA_ENVIADA` no lo ocupa si no hay reserva. `ASISTIO` y `NO_ASISTIO` conservan historial de cupo ya comprometido; no liberan cupos para reusar en una jornada que comenzó. Transiciones permitidas en 06. Proof tiene estados independientes. Una aceptación es un hecho operacional; no es firma/contrato/consentimiento informado legal.

Para una faena no iniciada: `remaining = capacity - active_reservations - confirmed`; `confirmed` incluye compromisos posteriores a confirmación que aún ocupan capacidad según ciclo (incluidos ASISTIO/NO_ASISTIO para histórico). `active_reservations` se cuenta si `reserved_until > now`; expiración materializada bajo lock antes de mutar. `remaining>=0`; nunca confirmación sin aceptación explícita vigente y recibo asociado; no reservas/confirmaciones activas de la misma persona en intervalos incompatibles; capacidad de transporte nunca excedida. No confirmar por IA, silencio, mensaje entregado, evaluación, QR o What-If. Cancelación antes de cutoff libera una vez; después de inicio se registra excepción/revisión, no reemplazo irreal. Usar locks en orden worker → faenas ordenadas → recursos transporte ordenados, o transacción global equivalente. Revalidar capacidad, perfil, tiempo, versión y tenant dentro de transacción. No realizar llamadas externas bajo locks.

## 5. APIs y eventos de integración

Prefijo nuevo `/api` (voz conserva `/api/voice`). Endpoint candidato; integrador publica OpenAPI y ejemplo JSON antes de paralelizar. No implementar rutas duplicadas. Los IDs de URL no autorizan. Comandos de trabajador solo su propia asignación; comandos de contratista solo faenas de tenant y acciones autorizadas; `SYSTEM` no crea aceptación por cuenta del trabajador.

| Dominio | Comandos/lecturas propuestas | Eventos principales (v1) |
|---|---|---|
| Perfil | POST /workers, PATCH /workers/{id}, GET /workers/me | worker.created, worker.updated |
| Faena | POST /faenas, PATCH /faenas/{id}, POST /faenas/{id}/publish, GET /faenas | faena.published, faena.changed |
| Motor | POST /optimization/propose | optimizer.proposed (diagnóstico opcional, sin mutación de cupos) |
| Cupos | POST /assignments/offer, /{id}/accept, /{id}/decline, /{id}/cancel, /{id}/waitlist | assignment.offered, reserved, confirmed, cancelled, expired, waitlisted (todos prefijo assignment.) |
| Recovery | POST /faenas/{id}/recover (manual idempotente), procesamiento evento | vacancy.opened, recovery.offered, recovery.completed |
| What-If | POST /scenarios, POST /scenarios/{id}/apply | scenario.simulated, scenario.applied |
| Trust | POST /evidence/review, GET /evidence/{subject_id} | evidence.updated |
| Proof | POST /proof/{assignment_id}/checkin, /checkout, /ack, /resolve | proof.checkin, proof.checkout, proof.ack, proof.verified, proof.disputed |
| Evaluación | POST /evaluations, GET /contractors/{id}/compliance | evaluation.submitted, evaluation.corrected |
| Dashboard/CSV | GET /dashboard, /faenas/{id}/roster.csv | export.generated |
| Simulación | CLI (15), lectura de artefactos | sin eventos de producción |

Envelope: `{event_id,type,schema_version:1,tenant_id,aggregate_id,aggregate_version,occurred_at,recorded_at,actor:{type,id},correlation_id,causation_id,provenance:"synthetic"|"live"|"cached"|"declared",demo_run_id,data:{...}}`. Tipos en snake_case dentro de `data`; versionado aditivo. Event/outbox en misma transacción que estado; consumidores idempotentes por `event_id`; reintentos con backoff, dead-letter/revisión; reordenamientos no revierten estado. `demo_run_id` evita mensajes tardíos de escenarios reiniciados.

## 6. Seguridad, accesibilidad y evidencia

No guardar audio crudo salvo consentimiento/retención aprobados; para demo usar texto y audio sintético. No exponer `voice` estático con grabaciones privadas; servir audio autorizado o bytes, limitar tamaño antes de lectura, no loggear transcripciones. Firmas webhook y replay protection según proveedor verificado; descargas de medios solo hosts permitidos y límites; secretos en env. Croma no certifica identidad ni solvencia; no automatizar exclusiones por antecedentes, origen, idioma, nacionalidad, salud o atributos protegidos. Evaluación positiva y corregible no crea lista negra; revisión legal antes de datos reales. Offline es captura local, no coordinación en vivo. UI con texto claro, contraste, teclado, estados no basados solo en color, textos confirmables, no mostrar domicilios.

Cada feature: unitarios + integración de contrato + negativos/permiso + idempotencia y concurrencia cuando aplique + evidencia manual si proveedor externo. Etiquetar mock, fixture, simulación, ejecución real y resultado piloto por separado. Registrar `git rev-parse HEAD`, comandos exactos, exit codes, artefactos anonimizados, límites. `pytest` candidato ya existe en requirements; comprobar entorno real antes de afirmar que funciona. No alterar `main` ni agregar CI sin autorización. No llenar métricas ni capturas ficticias como resultados.

## 7. Criterio transversal de terminado

Código y pruebas reproducibles, migraciones aditivas revisadas, errores controlados, no datos reales, documentación de contrato y cambios, feature flag si no está integrada, handoff actualizado solo en slug autorizado. La prueba aislada no habilita afirmación de demo: verificar E2E. Si no puede cumplir una regla o hay conflicto con ADR, entregar propuesta y bloqueo, no degradar invariantes. Nunca fabricar resultados verdes para ganar.
