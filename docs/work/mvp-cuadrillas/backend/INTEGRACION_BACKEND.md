# Integración del backend — Core y features

**Slug:** `mvp-cuadrillas` · **Fecha:** 2026-12-06 · **Base contrastada:** `develop` @ `64721d3`
**Naturaleza:** propuesta técnica del slug, no ADR ni prueba de que las funciones estén construidas.
**Autoridad:** mandan el [`ADR 0002`](../../../decisions/0002-seleccion-coordinacion-cuadrillas.md), el
[`ADR 0003`](../../../decisions/0003-arquitectura-mvp-cuadrillas.md) y el
[`ADR 0004`](../../../decisions/0004-alcance-ampliado-por-etapas.md). Este documento no autoriza
dependencias, servicios, migraciones, cuentas ni despliegues.

Este archivo fusiona y reemplaza a los dos borradores anteriores de backend. Hay una sola fuente de
verdad para arquitectura, persistencia, estados, API, eventos y QA del backend. El comportamiento de
cada función vive en [`../features/`](../features/00_LEEME.md) y no se repite aquí.

## 0. Mandato y precedencia

Construir un backend operacional único que conecte las funciones `00–17` sobre un solo despliegue. El
objetivo del producto es maximizar jornadas efectivamente concretadas con restricciones reales; el
objetivo de la hackathon es demostrar funcionalidad sin inventar resultados.

No reemplazar el repositorio por otro scaffold. No crear microservicios, bases paralelas ni un segundo
motor de cupos. No crear endpoints ficticios que aparenten funciones realizadas.

Orden de autoridad:

1. `AGENTS.md` y autorizaciones explícitas.
2. ADR aceptados (`0002`, `0003`, `0004` y posteriores).
3. Código y contrato vigente comprobado.
4. Este documento, para reconciliar arquitectura.
5. Las features `00–17`, para comportamiento funcional.

Los blueprints v5–v8 son visión propuesta, no autorización. No recortar la visión al P0, pero tampoco
implementar extensiones sin autorización: primero el núcleo aprobado y luego las etapas habilitadas según
el ADR 0004. Si una extensión cambia política de cupos, confianza, privacidad, stack, proveedor o alcance
de un ADR, redactar propuesta con diferencias y pruebas y obtener aprobación antes de activarla.

### Arranque obligatorio del agente

1. Leer `AGENTS.md`, `docs/README.md`, ADR 0002, 0003 y 0004, la especificación del MVP, el README de
   backend y `PLAN.md`/`HANDOFF.md` del slug. Leer este documento y el archivo de la función asignada.
2. Confirmar SHA y estado del worktree (`git status --short`, `git log -5 --oneline`, `git branch -a`).
   No asumir que el SHA de este documento sigue siendo HEAD.
3. Inventariar rutas, modelos, migraciones, dependencias, tests y capacidades reales. Si existen,
   adaptar el mapa de carpetas sin duplicar. Levantar `/api/salud` y ejecutar tests existentes antes de
   cambiar código; registrar fallos preexistentes.
4. Trabajar en rama corta desde la integración autorizada. Coordinar propiedad de archivos compartidos.
   No push a `main`, no force-push, no otros repositorios, no desplegar ni agregar dependencias sin
   autorización.
5. Entregar primero OpenAPI y contratos compartidos, luego verticales verificadas. Mantener archivos
   ≤1000 líneas.

## 1. Estado comprobado y límites

| Archivo existente | Estado observado / acción |
|---|---|
| `app/backend/yunta/main.py` | FastAPI, lifespan, `check_egress`, `GET /api/salud`; extender esta app, no otro servidor |
| `app/backend/yunta/config.py` | dataclass `Settings`, `get_settings`, `DATABASE_PATH`, `DEMO_MODE`, `VERIFY_EGRESS`, `EGRESS_CHECK_URL`, `EGRESS_TIMEOUT_S`; ampliar compatible |
| `app/backend/yunta/db.py` | `connect(path)`, `write_tx(conn)` con `BEGIN IMMEDIATE`, `foreign_keys=ON`, `busy_timeout` 5000 ms, `runtime_meta`, `register_boot`, `read_runtime`; conservar |
| `app/backend/tests/test_salud.py` | salud, persistencia entre arranques, salida HTTPS; conservar y ejecutar |
| `app/backend/requirements*.txt` | FastAPI, Pydantic, httpx, Uvicorn y pytest fijados; no instalar ORM, Redis ni solver sin aprobación |
| `Dockerfile` | `python:3.14-slim`, `/srv`, DB en `/data/demo.sqlite`, Uvicorn IPv4; extender para frontend y voz cuando proceda |
| `voice/`, `tests/test_voice.py`, `requirements.txt` raíz | módulo STT/TTS autónomo; reutilizar como biblioteca, no montar router ni estáticos |
| `app/web/` | no existe en la base inspeccionada; frontend aprobado por ADR, no afirmar implementado |

En la base inspeccionada no había tablas de dominio, canal conectado, agente, motor, dashboard ni APIs de
negocio. Desde entonces existe un motor matemático puro en `optimization/yunta_opt/`, verificado sobre
snapshots sintéticos. No se ejecutaron pruebas al preparar este documento. `docs/fundamentacion-or` contenía una
fundamentación matemática no integrada; consultarla si está disponible, sin convertirla en decisión.

## 2. Decisiones congeladas para el Core

| Tema | Contrato de ejecución |
|---|---|
| Runtime | Python 3.14, FastAPI, Pydantic v2, Uvicorn en un proceso |
| DB | `sqlite3` estándar, SQL explícito, sin ORM, una conexión por operación, `BEGIN IMMEDIATE`, `foreign_keys=ON`, `busy_timeout` 5000 ms |
| Frontend | React + Vite + TS + Tailwind + shadcn/ui, mismo origen, polling 2–3 s; OpenAPI es el contrato HTTP |
| Cupos (D1–D4) | La oferta **no** reserva plaza. El primer SÍ válido según orden de ingreso persistente confirma. Espera FIFO por respuesta. Una oferta activa por vacante de recuperación |
| Expiración | `min(sent_at + X, start_at − Y)`; demo `X = 3 min`, `Y = 30 min`, configurables y rotulados. No hay reemplazo automático pasado `Y` |
| Canal | WhatsApp Cloud API (D6) y adaptador simulado rotulado (D17); SMS y llamada no disponibles (D7) |
| Voz | D23: `VOICE_ENABLED=false`, uso interno de `voice.service`, sin `/api/voice/*` ni `/static/audio`; eco escrito obligatorio |
| Offline | D5/D11: el encargado captura llegada en PWA/IndexedDB y sincroniza explícitamente; no coordina cupos offline ni usa Background Sync |
| Reset | D13: solo CLI protegida, `DEMO_MODE=true` y base terminada en `demo.sqlite`; nunca endpoint HTTP |
| Hosting | Docker/Railway con volumen persistente y gate de persistencia/egress; Fly.io solo respaldo autorizado |
| Acceso | D16: acceso demo para panel y terreno con números de prueba mapeados a roles; no es autenticación de producción |
| País | `cl`: `es-CL`, CLP, `America/Santiago`; `lab`: `en-US`, XTS, `Pacific/Auckland` (D21) |

**Correcciones obligatorias al paquete de features:**

| Tema | Propuesta anterior | Regla de integración |
|---|---|---|
| Directorios | `/backend`, `/agents`, `/optimization`, `/channels`, `/frontend` en raíz | `app/backend/yunta/` y `app/web/`; `voice/` permanece en la raíz; no duplicar |
| Persistencia | SQLite o PostgreSQL, locks por fila | D10: `sqlite3`, SQL explícito, `BEGIN IMMEDIATE`, una instancia, sin ORM |
| Política de cupos (01, 05, 06, 07, 08, 15) | `RESERVADA` ocupa cupo; priorizar globalmente incluso en reemplazo | D1–D4: la oferta no ocupa cupo; primer SÍ válido confirma atómicamente; espera por orden de respuesta; una oferta de recuperación activa por vacante |
| Estado | `RESERVADA`, reservas con TTL | No usar reserva dura ni `RESERVADA`; usar `OFERTA_ENVIADA` con plazo y `BLOQUEADA` según D18 |
| Voz (02) | montar `/api/voice` o servicio separado | D23: apagada por defecto, llamada interna a `voice.service`, nunca montar router ni `/static/audio`; confirmación solo con eco escrito |
| Reinicio (00, 01, 17) | `POST /api/demo/reset` | D13: exclusivamente CLI protegida; sin ruta HTTP |
| UI (11, 16) | frontend por decidir, polling 2–5 s o SSE | React/Vite/TS/Tailwind/shadcn; mismo origen; polling 2–3 s; PWA IndexedDB con sync explícita, sin Background Sync |
| Mensajería | adaptadores candidatos | WhatsApp Cloud API (D6), simulado explícito (D17); Telegram no es fallback offline |
| Confianza y documentos (09, 10, 13) | verificación, ranking, prevalidación, códigos | fuera del P0; revisión legal y de privacidad más ADR antes de datos reales; sin scoring punitivo ni atributos protegidos; QR solo evidencia operacional |
| Croma y Firecrawl | adaptadores externos | opcionales, no dependencia del núcleo; acceso y contrato reales por verificar; no inventar API ni enviar PII |
| Hosting | variable | D22 Docker/Railway con volumen, gate de persistencia y egress; Fly.io solo fallback autorizado |

La visión ampliada incluye *What-If*, Proof, Smart Profile/Filter/Enrichment, evidencia y exportación. Se
implementan con flags y contratos comunes tras acuerdo de alcance, nunca como bypass de un ADR. La
política de reservas y cualquier modo distinto de convocatoria requieren decisión explícita.

## 3. Estructura objetivo, ownership e imports

```text
app/backend/
  README.md
  requirements.txt / requirements-dev.txt
  yunta/
    main.py                    # composición, lifespan y routers
    config.py                  # settings, flags y secretos de entorno
    db.py                      # conexiones y transacciones existentes
    contracts/                 # enums, DTOs, eventos, puertos; dueño Core
    domain/                    # reglas puras, tipos, compatibilidad básica
    persistence/               # migrations SQL, repositorios y unit of work
    services/                  # perfiles, faenas, cupos, recovery, arrivals
    api/                       # routers, deps, auth y manejo uniforme de errores
    jobs/                      # inbox/outbox, expiración y recovery persistente
    integrations/              # adapters: simulado, WhatsApp, voice, LLM, fuentes
    agents/                    # punto de extensión de perfilado y filtros
    optimization/              # punto de extensión de solver y What-If
    projections/               # consultas dashboard y export operacional
    simulation/                # entrada aislada de simulación futura
    demo/                      # fixtures, reloj, reset CLI
    country_packs/             # cl, lab
  tests/
    test_salud.py
    unit/ integration/ contracts/ e2e/
app/web/                       # cliente aprobado por ADR, aún no implementado
voice/                         # biblioteca existente, no mover sin acuerdo
Dockerfile
```

Si las carpetas aún no existen, crear solo las necesarias por etapa. Regla de dependencias: `contracts`
no importa infraestructura; `domain` importa contratos y tipos puros; `services` depende de puertos y
repositorios; `persistence` implementa repositorios; `integrations`, `agents` y `optimization` implementan
puertos; `api` llama servicios; `main` compone dependencias. Sin importaciones circulares ni singleton
SQLite compartido. El solver y los agentes no importan `api`, `db` ni repositorios de escritura. El
frontend solo usa HTTP, nunca SQLite. Los módulos se registran por inyección explícita, no por
descubrimiento dinámico arbitrario.

Core posee `contracts/`, schema y migraciones, servicios transaccionales, `api` base, composición y job
runner. Cada función posee su lógica especializada, sus pruebas y su adaptador. Los cambios de DTO, ruta o
migración compartida pasan revisión del Core. No crear carpetas vacías ni falsos endpoints.

### Composition root y ciclo de vida

Preservar `yunta.main:app`. Se recomienda `create_app(settings=None, adapters=None, clock=None)` para
tests, manteniendo `app` y el lifespan. Arranque: validar settings, abrir DB, aplicar migraciones
versionadas, `register_boot`, cargar country-pack, construir repositorios, servicios y adaptadores,
lanzar jobs y verificación HTTPS no bloqueante. Si el esquema es inválido, no servir mutaciones. Salida:
detener intake, terminar o cancelar jobs con plazo, esperar tareas y cerrar clientes y conexiones. No
reseed en startup.

Cada job usa su propia conexión; nunca compartir `sqlite3.Connection` entre hilos. SQLite síncrono corto
en endpoint sync o threadpool (`anyio.to_thread`), sin `await` dentro de `write_tx`. Solver y scraping
fuera del event loop y fuera de transacciones, con presupuesto y timeout. Un proceso Uvicorn, no varios
workers.

### Configuración y switches

Preservar `Settings`. Añadir campos tipados y validación *fail-closed*: `DEMO_ACCESS_CODE` (sin default
inseguro), `SESSION_SECRET`, `COUNTRY_PACK`, `OFFER_TTL_MINUTES`, `TRAVEL_CUTOFF_MINUTES`,
`CHANNEL_MODE=simulated|whatsapp`, `VOICE_ENABLED`, `WHATSAPP_ACCESS_TOKEN`,
`WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN` y versión Graph confirmada
por el equipo. El mapeo sintético teléfono → `Wxx` es solo de runtime.

Flags de extensión, todos `false` por defecto: `SMART_PROFILE_ENABLED`, `SMART_FILTER_ENABLED`,
`SMART_ENRICHMENT_ENABLED`, `WHAT_IF_ENABLED`, `WHAT_IF_ECONOMIC_ENABLED`, `PROOF_ENABLED`,
`EVALUATIONS_ENABLED`, `EXPORT_ENABLED`, `CROMA_ENABLED`, `FIRECRAWL_ENABLED`, `LLM_ENABLED`. URLs,
claves y modelos de proveedor se documentan tras consultar el contrato real, sin inventarlos.

`.env.example` contiene solo placeholders. Secretos por entorno, nunca en el frontend, logs o fixtures.
`capabilities` distingue `DISABLED|NOT_IMPLEMENTED|MOCK|LIVE_UNVERIFIED|LIVE_TESTED|DEGRADED` con
`reason_code`, `checked_at` y `mode`; `flag=true` no equivale a proveedor probado. El modo demo nunca
admite datos reales por error.

## 4. Contrato común: convenciones, modelos y errores

- IDs string opacos (UUID; fixtures deterministas), dinero entero en unidad mínima ISO 4217, tiempos UTC
  RFC 3339 normalizados, intervalos `[start_at, end_at)`; tramos adyacentes no se solapan. Zona y moneda
  por country-pack.
- DTO Pydantic con `extra='forbid'`, límites de longitud y rango, enums explícitos y sin coerción de
  strings a enteros en comandos críticos. No aceptar `tenant_id`, actor, estado final, timestamp de
  servidor, score ni provenance arbitrarios desde el cliente. Un ID de ruta no concede acceso.
- Agregados con `version >= 1`, `created_at`, `updated_at`; actualización por `expected_version` o versión
  de condiciones. Snapshot consistente con `snapshot_hash` y `as_of`; el hash incluye solo datos
  relevantes al cálculo. Un cambio concurrente obliga a revalidar dentro de la transacción.
- `provenance`: `synthetic|live|cached|declared`. Un dato declarado o recuperado no es verificado.
  `demo_run_id` y época aparecen en comandos offline, inbox/outbox y fixtures.
- `ActorContext(tenant_id, actor_id, role, demo_run_id, request_id)`; roles
  `CONTRACTOR|WORKER|SYSTEM|REVIEWER`. Worker solo sus datos; contratista solo su tenant y faenas; system
  no simula aceptación.
- Errores uniformes:
  `{"error":{"code":"VERSION_CONFLICT","message":"...","details":{},"request_id":"...","retryable":false}}`.
  401 falta de autenticación; 403/404 ámbito; 409 versión obsoleta, idempotencia o conflicto; 422 DTO o
  regla; 429 límite; 503 bloqueo o proveedor temporal. Sin stack traces. `EN_ESPERA` por cupo lleno es
  resultado de negocio persistido, no rollback.
- Mutaciones externas exigen `Idempotency-Key`, salvo webhook firmado con ID de proveedor. Scope
  `(tenant, actor, command, key, epoch)` y hash canónico del payload. Repetición exacta devuelve el mismo
  resultado; misma clave con payload distinto devuelve 409.

### 4.1 Entidades del núcleo

| Entidad | Campos mínimos y restricciones |
|---|---|
| `Worker` | id, alias, zona, `availability[]`, `transport_options[]`, preferencias, idioma de comunicación, `profile_version`, `active`, `opt_in`; idioma y atributos protegidos no se usan para seleccionar |
| `AvailabilityInterval` | `start_at`, `end_at`, `state=AVAILABLE\|UNAVAILABLE\|UNKNOWN`, `source_event_id`, `confirmed_at?`; desconocido no es falso |
| `Faena` | id, `contractor_id`, label, `location_label`, `start_at`, `end_at`, `capacity >= 0`, `terms_version`, `version`, `status=DRAFT\|PUBLISHED\|CLOSED\|CANCELLED`, `required_skills[]`, `pickup_options[]`, `currency`, `declared_pay_minor`, `pay_unit` |
| `FaenaTerms` | `faena_id`, `terms_version`, condiciones inmutables, `terms_hash`, `reviewed_by`, `published_at`; un cambio material no se aplica a una aceptación antigua sin nueva respuesta |
| `Assignment` | id, `worker_id`, `faena_id`, `state`, `reason_code?`, `version`, `confirmed_at?`, `acceptance_receipt_id?`, `transport_option_id?`; un intento activo por par |
| `Offer` | id, `assignment_id`, `terms_version`, `vacancy_id?`, `prepared_at`, `sent_at?`, `expires_at`, `state`, `explicit_response_ref?`; no reserva capacidad |
| `AcceptanceReceipt` | id, `assignment_id`, `offer_id`, `worker_id`, `terms_version`, `terms_hash`, `response_event_id`, `received_at`, `accepted_at`; evidencia operacional, no contrato |
| `WaitlistEntry` | `worker_id`, `faena_id`, `first_yes_received_at?`, `state`, `tie_break_id`, `current_offer_id?`; FIFO determinista |
| `Vacancy` | id, `faena_id`, `cancelled_assignment_id` único, `opened_at`, `cutoff_at`, `state=OPEN\|OFFERED\|FILLED\|UNFILLED\|CLOSED`, `recovered_assignment_id?`, `reason` |
| `Arrival` | `local_id` único, `assignment_id`, `actor_id`, `client_occurred_at` declarado, `server_recorded_at`, `demo_run_id`, `version`; una llegada operacional por asignación |
| `CompatibilityAssessment` | `worker_id`, `faena_id`, `status=ELIGIBLE\|INELIGIBLE\|NEEDS_CLARIFICATION`, `hard_reasons[]`, `missing_fields[]`, `preference_components[]`, `transport_option_ids[]`, `profile_version`, `faena_version`, `catalog_version` |

`AssignmentState` canónico: `OFERTA_ENVIADA`, `EN_ESPERA`, `CONFIRMADA`, `RECHAZADA`, `EXPIRADA`,
`CANCELADA`, `BLOQUEADA`, `ASISTIO`, `NO_ASISTIO`. `OfferState`: `PREPARED`, `SENT`, `ACCEPTED`,
`DECLINED`, `EXPIRED`, `SUPERSEDED`. `ACCEPTED` corresponde a la oferta aceptada, no a la entrega del
mensaje. `DeliveryState`: `PREPARED|SUBMITTED|SENT|DELIVERED|READ|FAILED|UNKNOWN`; el acuse del proveedor
no equivale a aceptación. `RESERVADA` no existe en la política aprobada. Toda transición terminal exige
un comando explícito; no se edita el estado con un `PATCH` genérico.

### 4.2 DTO de extensión

Publicar en `contracts/` esquemas estrictos para los tipos de las funciones. No almacenar dos copias
editables del mismo dato.

| DTO | Campos indispensables |
|---|---|
| `SkillCatalogEntry` | `skill_code`, label, `aliases[]`, `parent_code?`, `task_scope`, `catalog_version`, `source_refs[]`, `review_status=DRAFT\|APPROVED\|RETIRED` |
| `SkillClaim` | `worker_id`, `skill_code`, `claim_status=DECLARED_YES\|DECLARED_NO\|UNKNOWN`, `experience_value?`, `experience_unit=SEASONS\|MONTHS\|YEARS`, `evidence_ref?`, `evidence_status=SELF_DECLARED\|HUMAN_REVIEWED\|NOT_AVAILABLE`, `source_event_id`, `version` |
| `InterviewSession` | id, `worker_id`, `purpose=ONBOARDING\|UPDATE\|ENRICHMENT`, state, `profile_version`, `catalog_version`, `pending_question_id?`, `draft_patch`, `expires_at`, `consent_scope`, `version` |
| `ProfilePatchProposal` | `session_id`, `expected_profile_version`, `catalog_version`, `changes[]` con `field_key`, `typed_value`, `source_event_id`, `evidence_status`, `missing_fields[]`, `ambiguities[]`, `requires_confirmation=true` |
| `SkillCriterion` / `MatchQueryDraft` | `skill_code`, `mode=REQUIRED\|PREFERRED`, `min_experience?`, `justification?`, `weight?`; `query_id`, `faena_refs`, `criteria[]`, `interval?`, `transport_requirement?`, `requested_count?`, `ambiguities[]`, `unsupported_fields[]`, `catalog_version`, `version`, `state` |
| `OptimizationInput` | scope de tenant del servidor, horizonte, workers y claims, faenas y cupos residuales, compromisos fijos, recursos y opciones de transporte, `policy_id`, `catalog_version`, `as_of`, `snapshot_hash` |
| `OptimizationResult` | `solver_status=OPTIMAL\|FEASIBLE\|INFEASIBLE\|TIMEOUT\|ERROR`, `proposals[]`, `unfilled[]`, `reason_codes`, `objective_vector`, `bound`/`gap` solo si se conocen, `runtime_ms`, `snapshot_hash`, `solver_version` |
| `Scenario` / `ScenarioResult` | id, `expected_snapshot_hash`, baseline, cambios autorizados, cobertura propuesta, supuestos, expiry, state, version; simular nunca muta |
| `EnrichmentPlan` | id, `snapshot_hash`, `candidate_questions[]` (worker, `field_key`, `skill_code?`, `target_faena_ids`, `conditional_gain`, `reason_codes`), `baseline_coverage`, `optimistic_upper_bound`, límites, expiry, state, version |
| `ReferenceDocument` / `EvidenceRecord` | `source_id`/ref, provider, URL o referencia canónica, título, `retrieved_at`, `published_at?`, `content_hash`, propósito, `review_status`, `subject_scope` autorizado, `evidence_status`, limitaciones, provenance; sin datos personales enviados a scraping o Croma |
| `ProofSummary` / `ProofAck` | `assignment_id`, `arrival_id`, `checkout_at?`, `summary_version`, state, provenance; ack con actor, versión y timestamp; dos ACK distintos de la misma versión |
| `EvaluationFacts` | `assignment_id`, direction, hechos declarados, revisión, estado de corrección; agregación sin lista negra |
| `EconomicAssumptions` / `EconomicResult` | `additional_journeys_potential`, `contribution_per_journey_minor`, `incremental_action_cost_minor`, currency, fuente, rangos; beneficio, ROI y equilibrio opcionales con sensibilidad |
| `SimulationArtifact` | `policy_id`, `seed`/`config_hash`, `run_id`, `synthetic=true`, supuestos, réplicas, KPI agregados, incertidumbre, `artifact_version` |

Solo los claims confirmados actualizan `Worker`; el resto es proyección, no duplicación editable. La
ausencia es desconocido. `conditional_gain` es hipotético, no probabilidad. El LLM propone; el core valida
y exige confirmación. No inferir identidad, habilidad, carácter, productividad ni confiabilidad a partir
de voz, nacionalidad, edad, género, discapacidad, origen, salud u otros atributos protegidos ni proxies.
Sin ranking subjetivo, listas negras ni exclusión automática por falta de evidencia.

## 5. Persistencia, migraciones e invariantes

Conservar `runtime_meta`. Añadir `schema_migrations(version, checksum, applied_at)` y migraciones SQL
ordenadas con checksum inmutable. No usar `executescript()` dentro de `write_tx` porque puede generar
commit implícito; usar sentencias completas (`sqlite3.complete_statement` o lista revisada) en una única
transacción de migración. Nunca resetear una base para aplicar schema. Backup y aprobación antes de una
migración destructiva. Todas las relaciones se limitan por tenant (FK compuestas si procede), con índices
por faena, worker, estado y fecha, y `CHECK` para estados y capacidad. No guardar todo en un blob JSON que
eluda constraints.

| Migración | Tablas utilizables en Core |
|---|---|
| 001 identidad y demanda | `tenants`, `workers`, `worker_channels`, `sessions`, `worker_availability`, `worker_transport`, `worker_preferences`, `faenas`, `faena_terms`, `faena_requirements`, `transport_resources`, `transport_options` |
| 002 transaccional | `assignments`, `offers`, `acceptance_receipts`, `waitlist`, `vacancies`, `recovery_attempts`, `arrivals` |
| 003 plataforma | `operational_events`, `provider_inbox`, `outbox`, `idempotency_keys`, `processed_events`, `demo_meta` |
| 004 perfil base | `skill_catalog`, `skill_claims` e índices y relaciones del perfil declarativo |

Para entrevistas, escenarios, evidencia, Proof, evaluaciones y planes de enriquecimiento se definen
esquemas y migraciones de extensión acordadas en el handoff. No crear tablas vacías por completar una
lista: si se crean anticipadamente deben tener repositorios y tests. Si se posponen, el dueño de cada
función agrega migraciones aditivas numeradas y coordinadas con Core. Ninguna función puede rediseñar
`workers`, `faenas`, cupos o `arrivals` ni modificar una migración aplicada.

**Invariantes SQL obligatorias (D10), además de la validación de servicio:**

| ID | Defensa |
|---|---|
| I1 | Trigger INSERT/UPDATE que impide confirmados o compromisos históricos de jornada por sobre la capacidad |
| I2 | Trigger de compromiso superpuesto del mismo worker; excluye self, usa intervalos normalizados y contempla cambios de horario; turnos adyacentes son válidos |
| I3 | Trigger que exige oferta `ACCEPTED` y recibo explícito de la misma persona, faena y versión de condiciones antes de confirmar |
| I4 | Índice único parcial de una oferta activa de recovery por `vacancy_id` |
| I5 | Trigger que impide reducir `capacity` bajo la ocupación válida y protege cancelación o cambio de términos con compromisos existentes |
| I6 | `UNIQUE(provider, provider_event_id)` en inbox; si los IDs no son globales, documentar scope y cuenta |
| I7 | `UNIQUE(local_id)` para llegada, además de unicidad operacional por assignment |
| I8 | Capacidad de transporte compartida por recurso, tramo e intervalo, con control atómico de asientos (servicio y DB) |

Mantener `connect()` con `isolation_level=None`, timeout y `foreign_keys`. Robustecer `write_tx` para
hacer rollback incluso si falla `COMMIT`, solo si `conn.in_transaction`. No compartir conexión entre
hilos ni hacer `await` durante una transacción. `SQLITE_BUSY` devuelve error retryable acotado. No añadir
múltiples workers, WAL no probado, ORM, Redis ni Celery. Una unidad de trabajo cambia dominio, recibo,
eventos, outbox y resultado idempotente juntos; el commit ocurre antes del envío externo.

### Comandos transaccionales

Ruta de una mutación: autenticar → validar DTO estricto → validar tenant, rol y ownership → hash canónico
y scope de idempotencia → `BEGIN IMMEDIATE` → leer estado y versión → aplicar regla → mutar entidades e
insertar evento, outbox, recibo y resultado idempotente → `COMMIT` → despachar. No llamar a LLM, Meta,
Croma, Firecrawl, TTS ni solver dentro de la transacción. No confirmar por modelo, por mensaje entregado
ni por resultado de optimización.

## 6. Política de cupos: baseline FIFO y modo ampliado

### 6.1 Baseline aprobado (`FIFO_COMPATIBLE`)

- La convocatoria a compatibles se envía con `OFERTA_ENVIADA`, que **no** retiene plaza. Plazo
  `min(sent_at + X, faena.start_at − Y)`; si ya pasó el cutoff no se envía. Separar preparado, aceptado
  por proveedor y entregado; el plazo usa timestamp de servidor y no se extiende por un callback tardío.
  Una oferta pendiente no permite aceptar una versión distinta.
- Un worker puede recibir ofertas de faenas superpuestas, pero nunca confirmarlas a la vez. El primer SÍ
  explícito válido procesado ocupa cupo en una transacción. Registrar `received_at` al ingreso
  persistente, `processed_at` y `accepted_at` por separado; procesar la cola de aceptaciones por
  `received_at, event_id` en orden estable. No retrasar texto por proveedor de voz o LLM. Desempate por
  ID.
- Tras confirmar, bloquear otras ofertas incompatibles como `BLOQUEADA` con `DOBLE_COMPROMISO`; no enviar
  un aviso de “no viajes” relativo a una faena ya confirmada.
- Sin capacidad: `EN_ESPERA`, conservar la hora del primer SÍ y avisar inequívocamente. Sin
  compatibilidad logística u horaria: `BLOQUEADA` o rechazo operacional con motivo; no inferir baja
  confiabilidad. La expiración no borra la fila de espera. Declinar retira el interés de esa convocatoria.
  No se asigna por silencio.
- Cancelación: el worker responde `CANCELAR` y confirma con `SI CANCELO` (D4); el contratista cancela con
  motivo obligatorio y confirmación. Libera exactamente una vez. Pasado `Y`, registrar vacante y alertar
  sin oferta automática (D4b). Después del inicio, registrar incidencia y preservar la ocupación
  histórica.
- Recuperación antes del cutoff: primero quienes dijeron SÍ sin cupo por `received_at`, luego compatibles
  sin respuesta, desempate por ID. Revalidar elegibilidad, consentimiento y expiración. Una sola oferta
  activa por vacante, sin reserva. Si otro acepta y llena la plaza, cerrar o superar el intento y avisar.
  Una vacante solo cuenta como recuperada con una nueva aceptación.

### 6.2 Motor multifaena y modo ampliado (no aprobado)

El paquete experimental `optimization/yunta_opt/` ya implementa `solve` puro sobre snapshots internos,
con política lexicográfica, restricciones y cotas verificables. La integración debe adaptar
`OptimizationInput → Snapshot` y `Plan → OptimizationResult`, revalidando el snapshot en el Core.
Construir `solve(OptimizationInput) → OptimizationResult` puro: snapshot de tenant y horizonte, workers,
disponibilidad, skills, transporte, compromisos fijos, cupos residuales, versión y clock. Variables
binarias por worker, faena y opción; capacidad, incompatibilidad, solapamiento y bus compartido. Objetivo
lexicográfico: maximizar jornadas propuestas factibles → preferencias operacionales declaradas →
continuidad voluntaria → minimizar desplazamiento o costo definido → desempate estable. Sin score de
valor de persona, historial punitivo ni atributos protegidos. Devolver `solver_status`, `objective_vector`,
cotas solo si se conocen, motivos, runtime y hash. Para 8–10 workers usar un exacto pequeño por
enumeración, branch-and-bound o flujo y probarlo contra fuerza bruta; OR-Tools solo con aprobación,
instalación y compatibilidad con Python 3.14. Un timeout devuelve solución factible etiquetada, no
`OPTIMAL`. Nunca confirma ni envía mensajes.

Con D1 activo, `solve` entrega propuestas y diagnóstico de cobertura potencial; no obliga el orden de
aceptación ni sustituye el FIFO de recuperación. Si todos los compatibles reciben oferta, la solución real
puede diferir del óptimo: medir la diferencia, no atribuir la solución calculada a la cobertura efectiva.

Para demostrar beneficio de una selección global se requiere un ADR complementario que autorice
`OPTIMIZED_WAVES` (convocatorias por olas, un candidato por plaza, ofertas no reservantes, reoptimización
de rechazadas y expiradas). Cambia D1 y no se activa por defecto. D2 FIFO de recuperación sigue vigente.
En simulación, comparar ambas políticas por separado con las mismas restricciones. Si no se aprueba,
presentar el motor y el *What-If* como capacidad prescriptiva y benchmark contrafactual, no como
ejecución del baseline. Prohibido el híbrido silencioso que dice FIFO pero prioriza por score.

### 6.3 Aceptación y recuperación: pseudocódigo

```python
with write_tx(conn):
    replay = idem.lookup(command)
    if replay: return replay
    offer, assignment, faena = load_scoped_and_current(command)
    require_explicit_worker_response(command, offer.terms_version)
    require_not_expired(offer, clock.now())
    if overlaps_confirmed(worker, faena):
        outcome = block_double_commitment(assignment)
    elif not compatible_current(worker, faena):
        outcome = block_with_reason(assignment)
    elif remaining(faena) == 0 or no_feasible_transport_seat(worker, faena):
        outcome = waitlist_and_enqueue_no_travel(assignment)
    else:
        mark_offer_accepted(offer, command)
        insert_acceptance_receipt(assignment, offer, command)
        confirm_assignment(assignment)  # triggers de DB
        close_competing_recovery_if_filled(faena)
        block_other_overlapping_offers(worker, faena)
        outcome = confirmed_and_enqueue_receipt(assignment)
    append_events_and_outbox(outcome)
    idem.store(command, outcome)
# el despacho ocurre después del commit
```

Consumidor de recovery: evento `vacancy.opened` → cargar estado actual → detenerse con motivo si hay
cutoff o está lleno → elegir el compatible FIFO → bajo transacción revalidar todo y persistir intento,
oferta y outbox con intento activo único → al expirar o declinar avanzar una vez → la aceptación cierra la
vacante solo si está asociada causalmente y la capacidad se recuperó, sin doble conteo. Reintentos
acotados y *dead-letter* visible. Los jobs de expiración no reemplazan la validación síncrona del cutoff
al aceptar.

## 7. Núcleo operacional que debe funcionar

### 7.1 Perfiles, faenas y compatibilidad mínima

Crear o importar base sintética y actualizar disponibilidad y claims con versiones y control de acceso.
Publicar faenas solo tras validar capacidad, fechas, condiciones, remuneración declarada, requisitos y
transporte. Mantener versión inmutable de la oferta. La compatibilidad determinista mínima usa
disponibilidad, horario, requisitos laborales pertinentes y logística, con reason codes `OVERLAP`,
`NOT_AVAILABLE`, `SKILL_MISSING`, `TRANSPORT_INCOMPATIBLE`, `PROFILE_UNKNOWN`, `CUTOFF_PASSED` y
`FAENA_CLOSED`; no declarar elegible si falta un requisito duro. `NEEDS_CLARIFICATION` no es rechazo ni
score. Es una regla pura reutilizada por todos los puertos, no un solver provisional.

### 7.2 Oferta, aceptación y espera

1. El contratista publica y autoriza la convocatoria; se seleccionan compatibles, se generan ofertas no
   reservantes y se persisten eventos y outbox. La ventana se fija según D3, sin extenderse por callback
   tardío. El código de faena identifica oferta y versión sin ambigüedad. No confirmar al preparar ni al
   enviar.
2. Entrada explícita del worker autenticado por canal o sesión: registrar orden de recepción persistente y
   revalidar versión, ventana, elegibilidad, cupo y transporte dentro de `BEGIN IMMEDIATE`. Texto `SI A`
   o botón validado; una ambigüedad genera pregunta, no mutación. La cola de aceptaciones de todos los
   canales respeta el mismo orden autoritativo; desempate estable por ID. Si el procesamiento es
   posterior, no confirmar una aceptación fuera de vigencia.
3. Si ya existe un compromiso superpuesto: `BLOQUEADA/DOBLE_COMPROMISO`. Si no hay plaza: `EN_ESPERA`,
   conservando el primer SÍ y generando aviso de no viaje. Si es elegible y hay plaza y asiento: marcar
   oferta `ACCEPTED`, guardar recibo, confirmar, bloquear ofertas incompatibles, publicar evento y
   mensajes. No enviar un aviso contradictorio a quien ya quedó confirmado en esa faena.
4. Expirar no crea confirmación ni borra la posición de espera; el silencio no es rechazo ni inasistencia.
   Declinar es explícito. No modificar compromisos aceptados por un resultado de IA, matching o *What-If*.

### 7.3 Cancelación y recuperación

Worker: `CANCELAR` → eco con código → `SI CANCELO`. Contratista: confirmación y motivo obligatorio.
Liberar una sola vez y crear una vacante causal única. Antes del cutoff elegir primero a quienes dijeron
SÍ sin plaza (FIFO por hora de recepción), luego a compatibles sin respuesta, con desempate por ID.
Revalidar elegibilidad y contacto permitido; una oferta activa por vacante. Si vence o se rechaza,
avanzar una vez. Si otro candidato ocupa la plaza, cerrar el intento sobrante sin duplicar métricas.
Pasado `Y`, liberar y alertar, sin reemplazo automático. Después del inicio, preservar el historial y
registrar incidencia o revisión. La recuperación solo se cuenta al confirmar un reemplazo válido.

### 7.4 Llegadas y estado visible

El encargado registra la llegada de un confirmado desde `/terreno`. Core ofrece sincronización idempotente
por `local_id` y época, con respuesta por ítem. Conservar la hora del cliente como declarada y la del
servidor como autoritativa; validar rol, ventana, asignación y conflicto. `ASISTIO` no prueba jornada
completa ni pago. `NO_ASISTIO` exige cierre humano explícito y motivo; no se infiere por silencio. El
dashboard muestra estado persistido, no optimista, con cupos, confirmados, espera, disponibilidad,
cancelaciones, vacantes, recuperadas, llegadas, ofertas y entrega separadas; incluye `as_of`,
`snapshot_version`/`hash`, época y capabilities. Proof extiende `arrivals` sin crear una fuente paralela.

## 8. API HTTP única

Prefijo `/api`, OpenAPI en `/openapi.json`. Si el repo ya tiene rutas equivalentes, documentar la canónica
y adaptar antes del freeze. Ninguna ruta de reset o de voz pública. Autenticación por sesión y rol, o por
webhook firmado. `GET` no muta ni ejecuta efectos externos. Las rutas de extensión no construidas no
aparentan éxito: se omiten del OpenAPI operativo o devuelven 503 `FEATURE_DISABLED`/`NOT_IMPLEMENTED` con
la capability correspondiente. El OpenAPI futuro se publica por separado y no se confunde con rutas vivas.

### 8.1 Rutas funcionales del Core

| Método y ruta bajo `/api` | Comando o resultado |
|---|---|
| GET `/salud`, `/ready`, `/capabilities` | compatibilidad, readiness real y estado de integración |
| POST `/session`; DELETE `/session` | acceso demo, rol validado por servidor y sesión revocable; el cliente no elige privilegios |
| POST `/workers`; GET `/workers`; GET `/workers/me`; PATCH `/workers/{id}` | perfiles declarativos con scope y versión |
| GET `/skills/catalog` | catálogo curado aprobado localmente; sin scraping real |
| POST `/faenas`; GET `/faenas`; GET/PATCH `/faenas/{id}`; POST `/faenas/{id}/publish`, `/close`, `/cancel` | demanda, estado y versiones; cierre y cancelación con reglas explícitas, sin borrado |
| POST `/assignments/offer` | autorización y convocatoria a compatibles por el puerto de canal, sin reservar |
| POST `/assignments/{id}/accept`, `/decline`, `/cancel`, `/waitlist`; GET `/workers/me/assignments` | comandos versionados, actor correcto y recepción explícita |
| POST `/faenas/{id}/recover` | reintento autorizado y deduplicado del mismo servicio de recovery |
| POST `/arrivals/sync` | lote acotado de eventos locales con resultado individual, conflicto y replay |
| GET `/dashboard?date=YYYY-MM-DD` | snapshot consistente y KPI operacionales, sin métricas de impacto inventadas |

Ejemplos (el DTO exacto se exporta en OpenAPI):

```json
{"label":"Faena A","start_at":"2026-12-07T10:00:00Z","end_at":"2026-12-07T19:00:00Z","capacity":2,"location_label":"Predio sintético A","declared_pay_minor":35000,"currency":"CLP","pay_unit":"JOURNEY","required_skills":["HARVEST_CHERRY"],"pickup_option_ids":["NORTH"]}
```

```json
{"offer_id":"O-A-W01","terms_version":1,"expected_version":2,"explicit_response_ref":"response-event-01"}
```

`explicit_response_ref` referencia el acto autenticado del worker asociado a la oferta; un cliente no
puede fabricar una aceptación con un ID inventado. El servidor puede generarla desde el propio comando
autenticado y la confirmación explícita de condiciones. Para un proveedor se usa el ID de evento del
inbox verificado. Respuesta: `{"assignment_id":"A-W01","state":"CONFIRMADA","version":3,"receipt_id":"R-01","faena_version":1,"demo_run_id":"epoch-demo"}`.
Sin cupo: `{"assignment_id":"A-W03","state":"EN_ESPERA","reason_code":"CAPACITY_FULL","next_action":"WAIT_FOR_CONFIRMATION"}`.

### 8.2 Rutas reservadas para las funciones

| Función | Rutas planificadas bajo `/api` |
|---|---|
| F02 canal real | GET/POST `/webhooks/whatsapp` (challenge y firma); sin router de voz |
| F02/F03 Smart Profile | POST `/workers/me/interviews`, `/interviews/{id}/answers`, `/interviews/{id}/confirm` |
| F04/F05 Smart Filter y solver | POST `/match-queries`, `/match-queries/{id}/preview`, GET `/match-queries/{id}`, POST `/optimization/propose` |
| F08 Smart Enrichment | POST `/enrichment-plans`, GET `/enrichment-plans/{id}`, POST `/enrichment-plans/{id}/authorize` |
| F08/F14 What-If y economía | POST `/scenarios`, GET `/scenarios/{id}`, POST `/scenarios/{id}/apply`, `/scenarios/{id}/economics` |
| F09 confianza | POST `/evidence/review`, GET `/evidence/{subject_id}`, POST `/evidence/{id}/correct`, `/appeal` |
| F10 evaluación | POST `/evaluations`, GET `/contractors/{id}/compliance` |
| F12 export | GET `/faenas/{id}/roster.csv` (operacional, no ERP ni nómina oficial) |
| F13 Proof | POST `/proof/{assignment_id}/code`; POST `/proof/{id}/checkin`, `/checkout`, `/ack`, `/resolve`; GET `/proof/{id}`, `/workers/me/proofs` |
| F15 simulación | CLI `python -m yunta.simulation ...` y lectura de artefactos autorizada; sin mutar la DB operacional |
| F11/F16 frontend | consume las APIs Core y las futuras según capability; la PWA sincroniza llegada, no cupos |

F02 puede empezar el webhook en paralelo una vez congelado `InboundEnvelope`; que Meta funcione no es
requisito del gate Core. Los endpoints especializados reutilizan identidad, errores, idempotencia,
versionado y eventos comunes. El dueño del Core publica esquemas de request y response para cada ruta
reservada; no basta con devolver un `dict` sin modelo.

## 9. Puertos tipados y registro de funciones

El Core entrega un paquete importable y una suite de conformidad para que cada agente implemente solo su
adaptador. Usar `typing.Protocol` y DTO Pydantic. Las operaciones de IO son `async`; las reglas y solvers
CPU son `sync` y se ejecutan fuera del event loop con presupuesto. El contexto de autorización se valida
antes de invocar un puerto; no se pasan secretos ni conexiones SQLite. Un timeout, una respuesta inválida
o un fallo se representan con un error tipado, nunca con un éxito vacío.

```python
# yunta/contracts/ports.py — firmas de referencia; los tipos se implementan en contracts/
from typing import Protocol

class Clock(Protocol):
    def now(self) -> datetime: ...

class CompatibilityPort(Protocol):
    def assess(self, request: CompatibilityInput) -> CompatibilityAssessment: ...

class OptimizerPort(Protocol):
    def solve(self, request: OptimizationInput) -> OptimizationResult: ...

class ChannelPort(Protocol):
    async def send(self, message: OutboundMessage) -> SendResult: ...

class VoicePort(Protocol):
    async def transcribe(self, request: TranscribeInput) -> TranscribeResult: ...
    async def synthesize(self, request: SynthesizeInput) -> SynthesizeResult: ...

class ProfileAgentPort(Protocol):
    async def extract_patch(self, request: InterviewInput) -> ProfilePatchProposal: ...
    async def next_question(self, request: InterviewInput) -> ProfileQuestionProposal: ...

class FilterAgentPort(Protocol):
    async def parse_query(self, request: MatchQueryInput) -> MatchQueryDraft: ...

class EnrichmentPort(Protocol):
    def propose(self, request: EnrichmentInput) -> EnrichmentPlan: ...

class ScenarioPort(Protocol):
    def simulate(self, request: ScenarioInput) -> ScenarioResult: ...

class EconomicsPort(Protocol):
    def evaluate(self, request: EconomicAssumptions) -> EconomicResult: ...

class CatalogSourcePort(Protocol):
    async def fetch_public(self, request: PublicCatalogRequest) -> list[ReferenceDocument]: ...

class EvidenceSourcePort(Protocol):
    async def query_context(self, request: NormativeContextRequest) -> EvidenceResult: ...
```

Los tipos deben existir y ser importables; el bloque es pseudocódigo de firmas, no un archivo listo para
copiar. Completar entradas y salidas con tests de JSON. No dejar `Any`, `dict` genérico ni
`NotImplementedError` sin manejo en ruta de ejecución. Usar un `FeatureRegistry` tipado e inyectado en el
composition root, con registro explícito de implementación, configuración, estado y versión. El core usa
compatibilidad determinista y canal simulado funcional; los demás puertos tienen un adaptador deshabilitado
que devuelve `PortUnavailable` tipado. Los dobles de prueba devuelven valores deterministas con `MOCK` y se
inyectan solo en tests o demo explícita. Probar que reemplazar un adaptador no exige modificar los
servicios centrales.

| Entrada o salida auxiliar | Contenido obligatorio |
|---|---|
| `CompatibilityInput` | snapshot de Worker, Faena, compromisos fijos, transporte y versiones de clock y catálogo; inmutable |
| `InboundEnvelope` | provider, `provider_event_id`, `channel_subject_ref` opaco, `event_kind=TEXT\|AUDIO\|BUTTON\|DELIVERY_STATUS`, `received_at` del servidor, `provider_occurred_at?`, `text?`, `media_ref?`, `reply_context?`, `correlation_id`, epoch; construido por el adaptador tras verificar la firma |
| `OutboundMessage` | `outbox_id`, `dedupe_key`, destinatario opaco, kind, `template_id`/texto, locale, oferta y versión relacionadas, `correlation_id`, epoch, expiry; sin secretos; se envía después del commit |
| `SendResult` | `provider_message_id?`, `status=SUBMITTED\|FAILED\|UNKNOWN`, retryable, `error_code?`, `checked_at`, provenance; nunca `ACCEPTED` |
| `TranscribeInput/Result` | bytes acotados, mime y locale; `transcript?`, `confidence?` solo si se informa, status, `error_code`; no almacenar audio |
| `SynthesizeInput/Result` | texto ya validado, locale, formato; bytes opcionales, status y error; sin estáticos públicos |
| `InterviewInput` | sesión, perfil y catálogo versionados, respuesta explícita, campos autorizados; nunca otras personas ni atributos sensibles |
| `ProfileQuestionProposal` | `session_id`, `field_key`, `skill_code?`, `question_template_id`, locale, `reason_code`; el core asigna ID y expiry |
| `MatchQueryInput` | actor con scope, texto del requerimiento, catálogo aprobado, faenas autorizadas; sin SQL ni herramientas arbitrarias |
| `EnrichmentInput` | snapshot, baseline del solver, incógnitas elegibles, presupuesto, cutoff, opt-in; plan puro que no contacta personas |
| `ScenarioInput` | snapshot inmutable, cambios hipotéticos permitidos, política y versión; sin escritura en DB ni envío |
| `PublicCatalogRequest` | URL pública en allowlist, propósito `SKILL_TAXONOMY`, límites de timeout y tamaño; sin PII |
| `NormativeContextRequest/EvidenceResult` | país, actividad, pregunta no personal; referencias fechadas, citas, alcance, limitaciones y estado `EVIDENCE_REVIEWED\|PENDING\|NEEDS_CLARIFICATION\|NOT_VERIFIABLE` |

### 9.1 Servicios del Core invocables por extensiones

Fachada de comandos y queries con tipos definidos; no CRUD libre. Todo comando exige `ActorContext`,
`CommandContext(idempotency_key, request_id, expected_version?, demo_run_id)` y DTO validado; toda query
impone scope.

| Servicio | Operaciones disponibles |
|---|---|
| `WorkerService` | create/get/list/update_declared_profile, confirm_profile_patch, get_snapshot; los agentes no escriben el perfil |
| `FaenaService` | create/update/publish/close/cancel, get/list, validate_requirements, load_terms; las funciones proponen y el core valida y aplica |
| `AssignmentService` | offer/accept/decline/waitlist/cancel/expire, list_for_worker; único dueño de cupos, recibos y compromisos |
| `RecoveryService` | request_recovery/process_vacancy, retry/advance, close_filled; idempotente y con reglas FIFO |
| `ArrivalService` | record/sync/list; evento único y estado `ASISTIO`; Proof reutiliza la llegada |
| `SnapshotService` | build_optimization_snapshot, build_dashboard_snapshot; lectura consistente y DTO inmutable; un hash obsoleto no autoriza |
| `EventService/OutboxService` | append/enqueue dentro de la unidad de trabajo; read/lease/ack/retry por consumidor; nunca enviar antes del commit |
| `CapabilityService` | registra estado de puertos, flags y evidencia de smoke; el frontend consulta capabilities |

El Core no ejecuta código LLM libre, SQL generado ni funciones fuera de allowlist. `confirm_profile_patch`
rechaza cambios no autorizados, obsoletos o ambiguos y no permite aceptar empleo desde una entrevista.
`ScenarioPort` no tiene `apply`: una futura `ScenarioService` autorizada traduce el cambio validado a
comandos del core, verifica el snapshot y registra una sola aplicación. F10 y F13 agregan servicios para
sus hechos y ACK, reutilizando sesión, llegada y event store. F12 usa consultas de lectura con escaping y
RBAC; F15 ejecuta políticas puras fuera de la DB real. No crear puertos artificiales para lógica que no
cruza frontera.

### 9.2 Conexión por función

| Función | Qué recibe preparado | Qué desarrolla después |
|---|---|---|
| 02 WhatsApp y voz | `InboundEnvelope`, `ChannelPort`, `VoicePort`, parser explícito, inbox/outbox, servicios | adaptador Meta firmado, prueba real, voz interna con eco escrito |
| 03 Smart Profile | `Worker`/`SkillClaim`, `ProfileAgentPort`, `confirm_profile_patch`, eventos | entrevista adaptativa, extracción, repreguntas, confirmación y catálogo |
| 04 Gestión de faenas | `FaenaService` y API funcional, `MatchQueryDraft` | captura natural de requisitos, Smart Filter y revisión |
| 05 Motor matemático | `SnapshotService`, `CompatibilityPort`, `OptimizerPort`, constraints | solver lexicográfico exacto o limitado, razones y pruebas contra oráculo |
| 06 Cupos y no viajes | baseline completo del Core | pruebas y UX; política ampliada solo con ADR aceptado |
| 07 Recovery | baseline de `RecoveryService` | continuidad ampliada sin romper FIFO ni autoaceptar |
| 08 What-If y Enrichment | `ScenarioPort`, `EnrichmentPort`, versión y hash, `worker.updated` | contrafactual, autorización, preguntas limitadas y reoptimización |
| 09 Firecrawl y Croma | puertos, flags, `ReferenceDocument`/`EvidenceResult` | adaptadores reales, catálogo curado y normativa citada, sin PII ni certificación |
| 10 Evaluación | identidad, arrivals, eventos, `EvaluationFacts` | evaluación bilateral, agregación con n y corrección; sin ranking punitivo |
| 11 Dashboard | API Core, OpenAPI, capabilities y fixtures | React y PWA, estados, polling 2–3 s y visualización |
| 12 Exportación | query con scope, receipt y terms | CSV operacional, seguridad y prueba; no compatibilidad ERP no validada |
| 13 Yunta Proof | `ArrivalService`, `ProofSummary`/`ProofAck`, epoch | token o código opcional autorizado, checkout, dos ACK de la misma versión y disputa |
| 14 What-If económico | `EconomicsPort` y DTO monetario | fórmula de beneficio, ROI, equilibrio y sensibilidad con supuestos declarados |
| 15 Simulación | tipos de dominio, políticas puras, fixtures, `SimulationArtifact` | CRN B0/B1/B2, ablaciones e incertidumbre, sin red ni DB operacional |
| 16 Offline | `/arrivals/sync`, `local_id`, epoch, conflictos | IndexedDB, service worker, sync explícita y prueba en modo avión |

## 10. Eventos, inbox y outbox

Sobre SQLite, sin broker adicional. `operational_events` es append-only en operación; envelope común:

```json
{"event_id":"E-001","type":"assignment.confirmed","schema_version":1,"tenant_id":"DEMO","aggregate_id":"A-W01","aggregate_version":3,"occurred_at":"2026-12-07T09:00:00Z","recorded_at":"2026-12-07T09:00:00Z","actor":{"type":"WORKER","id":"W01"},"correlation_id":"C-01","causation_id":"IN-01","provenance":"synthetic","demo_run_id":"epoch-demo","data":{"faena_id":"A","receipt_id":"R-01"}}
```

Registrar `worker.created`, `worker.updated`, `faena.published`, `faena.changed`, `assignment.offered`,
`.confirmed`, `.waitlisted`, `.cancelled`, `.declined`, `.expired`, `.blocked`, `vacancy.opened`,
`recovery.offered`, `recovery.completed` y `arrival.recorded`. Reservar `scenario.simulated`,
`.applied`, `profile.patch_confirmed`, `evidence.updated`, `proof.ack`, `proof.verified`,
`proof.disputed`, `evaluation.submitted` y `evaluation.corrected`. No publicar `assignment.reserved`.
Cada evento tiene esquema de `data` registrado y tests; actor y tenant se derivan del comando. No
persistir secretos ni transcripciones crudas. Las correcciones se hacen con nuevos eventos, sin editar
la historia.

| Evento | Productor | Consumidor o efecto |
|---|---|---|
| `worker.created` / `worker.updated` | F03 con commit confirmado | invalidación de snapshot en F05, reoptimización autorizada con debounce, read model de F11 |
| `faena.published` / `faena.changed` | F04 | snapshot de F05; convocatoria de F06 solo con acción autorizada |
| `assignment.offered/confirmed/waitlisted/blocked/expired/cancelled` | F06 | outbox de F02, cierre o recuperación de F07, F11 |
| `vacancy.opened` / `recovery.offered` / `recovery.completed` | F06/F07 | job idempotente de F07 y panel |
| `profile.answer_recorded` | F03 | borrador; no cambia elegibilidad |
| `profile.interview_completed` | F03 | un solo `worker.updated` si hay cambios, deduplicado por versión |
| `enrichment.authorized` / `question_resolved` / `completed` | F08 | consultas de F02, sesiones de F03, recálculo de F05 tras `worker.updated` |
| `scenario.simulated` / `applied` | F08 | proyección; convocatoria solo tras `apply` autorizado y revalidado |
| `catalog.published` / `reference.reviewed` / `evidence.updated` | F09/F03 | caché, catálogo y proyección; nunca autorización laboral automática |
| `arrival.recorded` / `proof.checkin` / `checkout` / `ack` / `verified` / `disputed` | F16/F13 | F10, F11 y F12; un hecho de llegada único |
| `evaluation.submitted` / `corrected` | F10 | índice agregado de F11; no altera cupo ni ranking |

1. **Entrada externa.** El adaptador valida autenticidad, persiste el inbox con `UNIQUE` y payload mínimo,
   y responde 200 solo tras el commit. Normalizar varios mensajes del mismo webhook por ID individual.
   Ordenar aceptaciones por ingreso persistente, no por callbacks de entrega ni reloj del cliente. Un
   replay no recrea la acción. Un evento de época vieja no muta el escenario nuevo.
2. **Procesamiento.** Jobs con estado `PENDING|PROCESSING|SUCCEEDED|FAILED|DEAD_LETTER`, `attempt_count`,
   `available_at`, `lease_until`, `last_error_code` y epoch; claim atómico corto. No mantener una
   transacción abierta esperando HTTP. El consumidor deduplica por `(consumer, event_id)` en la misma
   transacción del efecto. Reintentos acotados con backoff; un error definitivo queda en revisión visible.
3. **Salida.** Outbox con `dedupe_key` única, payload mínimo, `expires_at`, destinatario autorizado, lease
   y `provider_message_id`. Comprobar estado actual, cutoff y epoch antes de despachar; no enviar una
   oferta ya superada. Persistir `SUBMITTED`, `FAILED` o `UNKNOWN` según la respuesta. Si hay timeout tras
   un posible envío, no prometer *exactly-once* externo: mantener `UNKNOWN` y reconciliar según el
   contrato del proveedor antes de reintentar. La unicidad de efectos internos sí es obligatoria.
4. **Entrega.** Los callbacks son monotónicos según semántica real: no revertir `READ` por un `SENT`
   tardío ni interpretar `DELIVERED` como SÍ. La entrega no cambia el assignment automáticamente. Si el
   proveedor falla, mostrar estado degradado y una alternativa explícita.
5. **Orquestación.** `assignment.cancelled` → `vacancy.opened` → job de recovery → oferta → aceptación
   voluntaria → `recovery.completed`. `worker.updated` invalida snapshots y planes obsoletos; el Core no
   necesita solver. `arrival.recorded` alimenta la proyección del dashboard y el futuro puerto de Proof.
   Los handlers especializados se registran explícitamente y no mutan por fuera de los comandos.

## 11. Proveedores y extensiones

El comportamiento de los proveedores externos (WhatsApp, voz, LLM, Firecrawl y Croma) y de las
extensiones conectadas al mismo núcleo (What-If, enriquecimiento, economía, Proof, evaluación,
exportación, dashboard y simulador) vive en
[`PROVEEDORES_Y_EXTENSIONES.md`](PROVEEDORES_Y_EXTENSIONES.md). Ese documento no cambia la arquitectura ni
la política de cupos definidas aquí; si discrepan, manda este documento.

## 12. Seguridad, privacidad y demo reproducible

Código de acceso de demo (D16) para panel y terreno, sesión aleatoria firmada o del lado del servidor con
expiración, cookies `HttpOnly`/`SameSite`/`Secure` en HTTPS, CSRF u origin en mutaciones con cookie, rate
limit en login, webhook y acciones, y separación de roles `CONTRACTOR`, `WORKER`, `SYSTEM` y `REVIEWER` con
mínimo privilegio. El worker se autentica por mapping de canal o el mecanismo demo acordado; nunca confiar
en un `worker_id` del request. Si los roles reales no están aprobados, no habilitar público más allá del
acceso demo; el código compartido no es autenticación productiva. Aislar tenant incluso en dashboard,
exports, caché y jobs.

Sanitizar URLs y HTML; el texto no se interpreta como comandos del sistema; evitar open redirects y SSRF;
limitar body y archivos; sin secretos ni contactos en logs. No devolver `database_path` completo ni
configuración sensible en salud, conservando los campos del gate. El estado de egress solo prueba
conectividad, no autorización ni entrega. Definir retención de inbox, transcripciones y PII antes de datos
reales, con revocación, opt-out y corrección. No usar atributos protegidos ni proxies en contratación.
Auditoría de eventos con actor y correlación, sin payload sensible. No exponer endpoints de debug, reset o
proveedor sin autenticación.

### 12.1 Fixture de demo

Un contratista sintético, faena A con 2 cupos y faena B con 3 en horario solapado, 8–10 workers sintéticos
con competencias y transporte diferenciados, al menos un incompatible conocido y un perfil con incógnitas.
Incluir un candidato de reemplazo y un turno adyacente para pruebas. Identificadores deterministas y clock
fijo inyectable en tests; si se acelera el reloj, mostrarlo. El canal simulado registra envío y estado y
permite introducir una respuesta por un harness de test o CLI local, sin endpoint público que simule a un
tercero. El panel rotula canal simulado y datos sintéticos. Los fixtures no se usan para aparentar prueba
en terreno.

### 12.2 Reset de demo (D13)

CLI propuesta desde `app/backend`: `python -m yunta.demo reset --confirm-demo` y
`python -m yunta.demo inspect`. Debe implementarse de verdad y documentarse. El reset comprueba
`DEMO_MODE`, nombre terminado en `demo.sqlite`, ruta autorizada, acceso local y confirmación; exige el
proceso detenido o un mecanismo de exclusión comprobado, nunca concurrente con jobs. Crea una época nueva,
limpia solo tablas de demo dentro de una transacción y produce un hash lógico estable que excluye época y
timestamps operacionales; conserva la metadata de arranque según la política documentada. Rechaza
cualquier DB que no sea demo. Nunca es una operación HTTP pública. Los eventos externos pendientes de un
escenario anterior se invalidan por época y no se reciclan identificadores de mensaje real. Si no se puede
desambiguar, pedir una confirmación contextual nueva.

## 13. Despliegue y frontend

Reutilizar el Dockerfile actual: `python:3.14-slim`, `/srv`, Uvicorn `0.0.0.0` y `${PORT:-8000}`, volumen
`/data`; no volver a bind IPv6 ni a varios workers. Agregar una etapa Node con versión fijada y aprobada
que compile `app/web` con lockfile y copie `dist` a la imagen final; incluir `voice/` solo si se requiere;
conservar migraciones SQL y fixtures de país. FastAPI sirve assets y PWA en el mismo origen, con rutas SPA
`/panel`, `/terreno` y las vistas del worker; el fallback SPA no intercepta `/api/*` ni salud, y el service
worker no cachea respuestas privadas por defecto. Build reproducible, secretos fuera de build args y
assets, sin `.env` en la imagen. Confirmar compatibilidad de Python 3.14 con las dependencias y el solver
antes de añadir.

Mantener `app/backend/README.md` con comandos reales (Windows y Linux), variables, OpenAPI y pruebas. No
afirmar que Railway sigue gratuito ni que Fly.io no cobra: comprobar planes y cuentas, y obtener
aprobación antes de desplegar. Gate D22: volumen persistente, `boot_count` que aumenta, `first_boot_at`
igual y egress alcanzable; un error HTTP de Meta sin token solo prueba salida HTTPS. Si el gate falla,
registrarlo y decidir el fallback autorizado. La prueba real de proveedor es separada. El reinicio y el
seed se ejecutan por terminal en el entorno demo. Hosting, canal y llaves bloqueados no impiden desarrollar
el core y los mocks, pero la demo debe rotular los mocks.

## 14. Plan de ejecución

### 14.1 Etapas de producto

| Etapa | Entregable mínimo y puerta |
|---|---|
| 0. Reconciliación | SHA, tests de salud, inventario, matriz de conflictos, ADR y alcance confirmados, ownership, OpenAPI preliminar. No borrar trabajo ajeno |
| 1. Foundation | migraciones, DB, enums, auth, config, country-packs, clock, fixtures, command service, event/inbox/outbox, reset CLI. Tests de salud, triggers e idempotencia |
| 2. Core vertical | F03 sintético, F04 faenas, F05 compatibilidad, F06 aceptación y FIFO, F07 recovery, proyección F11; E2E con adaptador simulado. Dos faenas y 8–10 workers |
| 3. Canal y UI | WhatsApp real firmado, parser y eco, entrega separada, panel en el mismo origen y F16 offline. T-01 a T-11 y prueba entre teléfonos. El núcleo no se bloquea si el proveedor falla; se declara |
| 4. Motor avanzado | Adaptar el solver puro ya verificado, explicación, F08 What-If, F14 económico; benchmark contra fuerza bruta, snapshot obsoleto, apply autorizado; ADR para `OPTIMIZED_WAVES` si se desea ejecución optimizada |
| 5. Agentes | F02 voz según D23, F03 entrevista, F04 Smart Filter, F05 reason codes, F08 Smart Enrichment; catálogo curado y tests de esquema, inyección y sensibilidad; habilitar solo con puertas |
| 6. Evidencia | F09 Firecrawl y Croma opcionales, F13 Proof, F10 evaluación, F12 CSV. Integrar con arrivals, revisión legal y de privacidad, autorizaciones y capacidades reales |
| 7. Impacto y release | F15 simulador y artefactos, dashboard, E2E completo, smoke de despliegue, matriz afirmación-prueba y handoff. Congelar lo no probado |

Después de la etapa 1 se puede paralelizar por contratos: canal y voz, matemática, IA y catálogo, frontend,
y core y contratos. No asignar personas sin acuerdo. Cada PR incluye prueba, documento y sin DTO duplicado.
Integrar en `develop` solo lo verificado y coordinado. Con tiempo limitado, priorizar core, recuperación,
motor y What-If, y evidencia reproducible antes que extras no probados; no sacrificar transacciones por más
funciones. Etiquetas `not_started`, `in_progress`, `tested_mock`, `tested_live` y `blocked` no sustituyen
evidencia.

### 14.2 Hitos del agente de Core

| Hito | Trabajo y resultado verificable |
|---|---|
| H0 Inventario | SHA, árbol, ADR, matriz de conflictos, baseline de tests y propietarios de archivos; bloqueos registrados |
| H1 Contratos y schema | `contracts`, puertos, modelos estrictos, eventos, error handler, migraciones, country-packs y clock. Tests de SQL directo y de snapshot JSON; OpenAPI preliminar |
| H2 Core de dominio | `WorkerService`, `FaenaService`, `AssignmentService`, FIFO y recovery, sync de arrivals. Rutas reales, sin mocks para la lógica central |
| H3 Runtime | auth, scopes, idempotencia, inbox/outbox persistentes, job runner, registry, canal fake y capabilities. Pruebas de crash, replay, orden y reinicio |
| H4 Vertical completa | fixture y reset CLI, API de dashboard, llegada y ciclo completo con canal simulado; ejemplos HTTP |
| H5 Freeze de contratos | OpenAPI real, contrato de extensiones, puertos y DTO importables, suite de conformidad, guía por módulo, hash y versión |
| H6 Handoff | informe de evidencia, commit revisado y estado READY o NOT_READY por criterios. Solo entonces integrar funciones sin rediseñar el Core |

Durante H1 se puede compartir un borrador de contratos para que otros agentes preparen lógica pura y pruebas
sin editar archivos comunes. Después de H5 pueden trabajar en paralelo contra los puertos. Integrar
verticalmente, no esperar una integración masiva. Congelar contratos, no funcionalidades: los cambios
aditivos se documentan y un cambio incompatible exige acuerdo, versión y migración de consumidores.

## 15. QA y gates

### 15.1 Gate Core READY (C01–C24)

Ejecutar desde `app/backend` la suite sin red ni credenciales, con DB temporal basada en archivo (no
`:memory:` con varias conexiones), fake clock y `httpx.MockTransport` para el proveedor. Mantener los tests
de salud. No modificar tests para ocultar regresiones; registrar fallos preexistentes. Los tests reales de
Meta, ElevenLabs, Croma, Firecrawl, UI y hosting son gates de sus funciones o del release, no requisito
para que el Core sea conectable.

| ID | Caso obligatorio | Resultado exigido |
|---|---|---|
| C01 | Arranque, reinicio, migraciones aplicadas y repetidas | salud compatible, datos persisten, checksum correcto, sin reseed |
| C02 | Crear worker y faena, publicar y leer dashboard | persistencia real, términos y versiones correctos, scope y snapshot |
| C03 | 2 cupos y 3 aceptaciones concurrentes, 20 repeticiones | 2 confirmadas, 1 en espera, 0 sobrecupos, orden conforme D1/D2 |
| C04 | Un worker acepta A y B solapadas a la vez | solo 1 confirmada, la otra bloqueada; turno adyacente permitido |
| C05 | INSERT/UPDATE SQL directo inválido | los triggers I1–I8 aplicables rechazan y hay rollback completo |
| C06 | Replay de idempotencia y clave reutilizada con otra carga | mismo resultado exacto, 409 en conflicto, evento y outbox únicos |
| C07 | Expiración, cutoff, delivery y ausencia de SÍ | cero confirmaciones indebidas, espera conservada, sin reemplazo tras `Y` |
| C08 | Cancelación duplicada y dos jobs de recovery | una vacante y una oferta activa, FIFO, avance al expirar o rechazar |
| C09 | Otro worker llena la plaza durante recovery | cerrar el intento sin sobrecupo ni doble conteo de recuperación |
| C10 | Fallo tras commit y antes del dispatch, con reinicio | el outbox se conserva y se procesa; sin doble efecto interno |
| C11 | Envío con resultado ambiguo y callbacks tardíos | `UNKNOWN` honesto, sin falsa entrega o aceptación ni retry ciego |
| C12 | Auth, tenant ajeno, CSRF y actor falso en payload | 401/403/404 según contrato, sin filtración ni mutación |
| C13 | Skill desconocida, preferencia contra requisito duro y perfil obsoleto | razón explícita, sin inferir datos, conflicto de versión controlado |
| C14 | Sync de llegada repetida y época anterior | una llegada por assignment, replay coherente y conflicto visible |
| C15 | Reset desde dos estados sucios y DB no demo | mismo hash inicial lógico, época nueva, DB real intacta, sin ruta HTTP |
| C16 | País `lab`, UTC, horario adyacente y moneda XTS | sin hardcode de CLP o Chile, tiempo normalizado |
| C17 | Inyectar fake de Optimizer, ProfileAgent, Channel y Source | contratos importables, DTO validado, adapter reemplazable sin editar el Core; ningún mock autoacepta |
| C18 | Puertos deshabilitados, timeout y resultados inválidos | capability correcta, error tipado, core operativo, sin éxito ficticio |
| C19 | OpenAPI y errores | JSON válido, operation IDs únicos, contrato de rutas reales y futuras separado, auth documentada |
| C20 | E2E: dos faenas → confirmación → no viaje → cancelación → reemplazo → llegada → dashboard | coherencia de DB y eventos, cero invariantes violadas, canal simulado visible |
| C21 | Seguridad del módulo de voz | `/api/voice/*` y `/static/audio` no montados; ningún audio confirma o cancela por sí solo |
| C22 | Cambio de condiciones, horarios o capacidad con compromisos activos | prohibición o revisión explícita; no invalidar el recibo en silencio |
| C23 | Compatibilidad de transporte compartido | sin exceso de asientos; selección y confirmación atómicas |
| C24 | Importar un contrato desde un ejemplo externo de función | ejemplo ejecutable y suite de conformidad con adaptadores de prueba, sin modificar tablas centrales |

**READY solo si** C01–C24 pasan (si un caso no aplica, se justifica y revisa con su dueño; nunca se marca
aprobado sin ejecución), los tests previos pasan, la API real es consumible, el snapshot y la idempotencia
son reproducibles, no hay secretos ni PII, los contratos son importables y versionados, los adaptadores
deshabilitados no mienten y la guía de integración está completa. Cualquier fallo de integridad,
concurrencia, seguridad o contrato bloquea READY. No exigir servicios externos vivos para el Core; registrar
cuáles faltan para el release.

### 15.2 Gate de release con funciones integradas (I01–I25)

Estas pruebas aplican a las funcionalidades realmente integradas, no al Core aislado.

| ID | Prueba | Resultado exigido |
|---|---|---|
| I01 | salud, doble arranque, migraciones repetidas y checksum | estado y datos sobreviven, sin reseed; tests previos pasan |
| I02 | 2 cupos y 3 aceptaciones concurrentes (20 repeticiones) | exactamente 2 confirmadas, la tercera en espera, 0 sobrecupos |
| I03 | El mismo worker acepta A y B superpuestas a la vez | 1 confirmada, la otra bloqueada; turnos adyacentes permitidos |
| I04 | INSERT/UPDATE SQL inválidos directos | los triggers rechazan sobrecupo, doble compromiso, falta de oferta aceptada, reducción de capacidad y exceso de bus |
| I05 | Mismo webhook o comando repetido, con payload cambiado | efecto único; 409 si la clave cambia de carga; evento y outbox únicos |
| I06 | Oferta expirada, cutoff, silencio y estado entregado | ninguna confirmación sin SÍ; espera conservada; cancelación pasada `Y` con alerta |
| I07 | Cancelación doble y dos jobs de recovery | una vacante, un intento activo, FIFO por recepción, avance al expirar o declinar, confirmación explícita |
| I08 | Otro candidato llena la plaza con recovery activo | cerrar el intento sin sobrecupo ni doble contador |
| I09 | Firma inválida, contacto no autorizado y webhook desordenado | 401 o denegación, sin mutación, estado monotónico |
| I10 | Crash después del commit y antes del dispatch, y después del envío | outbox persiste, estado `UNKNOWN` si es ambiguo, sin falsa entrega ni confirmación |
| I11 | Auth de actor o tenant ajeno, CSRF y export | sin acceso ni datos filtrados; logs saneados |
| I12 | Audio ambiguo, timeout o cuota, eco escrito | no confirmar ni cancelar por STT; fallback a texto; router de voz ausente |
| I13 | Filtro prohibido, skill `UNKNOWN`, inyección y JSON inválido del LLM | bloqueo del criterio, aclaración, sin mutación ni score subjetivo |
| I14 | Perfil con versión obsoleta, respuesta doble y opt-out | 409 o replay; patch una vez y solo tras confirmación |
| I15 | Solver exacto contra enumeración de casos pequeños | objetivo factible y optimalidad comprobada, determinismo, límites de bus y horario |
| I16 | Copia de What-If, apply sin autorización, obsoleto o replay | sin mutación en preview, rechazo o 409, apply una vez, sin autoaceptación |
| I17 | Enrichment sin opt-in, preguntas solapadas, silencio y cambios concurrentes | sin contacto indebido, límites respetados, sin inventar datos, reoptimización solo tras `worker.updated` |
| I18 | Croma sin fuente, Firecrawl con URL privada o maliciosa | `NO_VERIFICABLE` o rechazo, catálogo local, sin PII ni certificación falsa |
| I19 | Offline en modo avión, cierre del cliente, replay de sync y época vieja | una llegada; pendiente y conflicto visibles; sin cupo offline |
| I20 | Proof con un ACK, dos ACK simultáneos y disputa | solo el bilateral válido suma; evento único; KPI corregible |
| I21 | Economía con costo, margen cero o negativo y sensibilidad | sin división por cero, moneda exacta, sin ROI inventado |
| I22 | B0/B1/B2 con la misma semilla, salida reproducible y sin red | artefactos, supuestos y deltas pareados; sin mutar la DB |
| I23 | Reset desde dos estados sucios y DB no demo | mismo hash lógico, época nueva, rechazo de DB no demo, sin API de reset |
| I24 | Country-pack `lab`, zona con DST y límites de dinero y horas | UTC correcto, sin hardcode de Chile, moneda XTS |
| I25 | E2E completo, polling de UI y caída de proveedor | estados del servidor coherentes, capabilities degradadas honestas, mock rotulado |

**Definition of Done:** suite core verde, triggers directos comprobados, OpenAPI sin duplicados, ninguna
ruta sin auth indebida, cero confirmaciones sin aceptación, cero dobles compromisos o sobrecupos en los
escenarios, sin regresión de salud, prueba viva de canal, voz o proveedor si se afirma en el pitch, smoke
Docker y volumen, evidencia de simulación reproducible, datos sintéticos y alcance visible. Si una función
no pasa, se desactiva y se declara. No falsear el porcentaje de pruebas.

### 15.3 Comandos de verificación

Desde `app/backend`, con el entorno aprobado:

```powershell
python -m pytest -q tests
python -m uvicorn yunta.main:app --host 127.0.0.1 --port 8000
```

En otra terminal consultar `/api/salud`, `/api/ready` y `/openapi.json`; documentar los comandos de seed y
reset y el smoke del recorrido con autenticación. Crear `python -m yunta.demo smoke` o equivalente, que
ejecute el flujo y falle con código distinto de cero si una invariante se rompe; verificar que no muta una
DB que no sea demo. Si hace falta instalar dependencias o modificar Docker, obtener autorización y registrar
comando y entorno; no prometer compatibilidad sin prueba. La prueba de Docker y hosting es aparte: un solo
proceso, volumen, arranques persistentes, salida HTTPS y cierre ordenado.

## 16. Demo y matriz de evidencia

Secuencia reproducible de máximo 90 s según el guion del equipo, seleccionando solo lo probado: perfil por
pregunta o voz y filtro si funcionan → dos faenas, oferta real y aceptación sin doble compromiso → no viaje
y cancelación con reemplazo → What-If de transporte con valor incremental y supuestos, y apply autorizado →
información faltante y reoptimización si está disponible → Proof de jornada sintética preexistente y KPI →
B0/B1/B2 con provenance. Preparar una grabación de respaldo de una corrida real, sin fingir que es en vivo.
Si el tiempo sobra o falta, concentrar en núcleo, What-If e impacto y mostrar el resto como disponible solo
con prueba.

| Afirmación | Evidencia requerida |
|---|---|
| Canal real sin app | dos teléfonos de prueba, webhook firmado, proveedor y respuesta registrados |
| Motor global | solve contra fuerza bruta, restricciones y objetivo; con FIFO, propuesta potencial; ejecución óptima solo si la política fue aprobada y verificada |
| Recovery y no viaje | eventos y estado persistido, I02/I07/I08; un mensaje no equivale a un viaje evitado real |
| Agente inteligente | entrevista, filtro o aclaración con input real de demo, patch aprobado y razones deterministas |
| What-If accionable | snapshots antes y después, apply autorizado, propuesta y no aceptación |
| Economía | supuestos declarados y fórmula verificable, sin ahorro realizado |
| Confianza | citas y fecha con alcance real, sin certificación automática; Proof con dos ACK sintéticos |
| Impacto | B0/B1/B2 reproducible y etiquetado; no es piloto ni causalidad real |
| Offline | modo avión, cierre y reapertura, sync única y conflicto visible |

**Congelamiento:** antes de la demo, toda afirmación del pitch apunta a una prueba ejecutada y a una
evidencia registrada. Si no existe, se retira del discurso o se traslada explícitamente al roadmap. Que una
función se ejecute en vivo demuestra funcionamiento, no impacto.

## 17. Entrega del agente

- Código bajo `app/backend/yunta`, migraciones aditivas y tests; mantener `main.py`, `config.py`, `db.py`,
  salud y Docker compatibles. Sin `TODO` en el recorrido Core.
- `app/backend/README.md` con instalación y ejecución real, configuración, reset protegido, fixtures, auth,
  pruebas y límites.
- OpenAPI exportado de la aplicación real (por ejemplo `app/backend/contracts/openapi.core.json`), esquemas
  Pydantic y contrato de extensiones separado (`extensions.v1.json` y ejemplos). El código de DTO es la
  autoridad; los artefactos se generan y comprueban.
- `app/backend/INTEGRATION.md` o equivalente aceptado, con versión de contratos, catálogo de endpoints vivos
  y planeados, tabla de ownership, registro de puertos, esquemas de eventos, ejemplo de `FeatureRegistry`,
  cómo crear un adaptador y cómo ejecutar su contract test. Referencia explícita a cada archivo de función.
- Artefacto de prueba con SHA, comandos, exit codes, resultados C01–C24, baseline y cobertura si se midió;
  separar prueba real, mock y plan. Reporte READY o NOT_READY, bloqueos, decisiones pendientes y próximos
  pasos. Sin datos reales en Git.
- Handoff del slug y commits atómicos. Si una verificación no se puede ejecutar, queda pendiente y no se
  declara READY.

**Mensaje que habilita el trabajo paralelo:** “Backend Core READY @ `<SHA>` · contratos `<versión/hash>` ·
C01–C24 `<resultados observados>` · API `<ruta OpenAPI>` · guía `<ruta>` · feature flags `<estado>` ·
bloqueos `<lista>`”. No emitirlo si los gates no se cumplen.

Después del gate, cada agente recibe este documento, los contratos **generados por el Core real** (no una
copia vieja de `01`), `INTEGRATION.md`, su archivo de función y los tests de conformidad. Importa los tipos,
implementa su puerto o servicio, registra el adaptador, agrega una migración aditiva si fue aprobada, prueba
la integración y solicita revisión. No redefine `Worker`, `Faena`, los estados de cupos ni los eventos ya
publicados.

**Instrucción final:** una función debe poder conectarse sin rediseñar el backend, pero eso no significa
integrarla sin trabajo: su registro, migración aditiva, endpoint específico y pruebas siguen siendo
obligatorios. Priorizar un núcleo ejecutable y una frontera estable sobre la apariencia de una arquitectura
compleja. No duplicar lo que ya existe y no confundir una propuesta con una transacción confirmada.
