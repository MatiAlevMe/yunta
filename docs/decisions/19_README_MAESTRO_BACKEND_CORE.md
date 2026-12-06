# Yunta — README maestro de ejecución: Backend Core y contratos de integración

**Repositorio:** `MatiAlevMe/yunta` · **Base contrastada:** `develop` @ `64721d3acd84ad38d85d1064b2ffe9225254296e` · **Fecha:** 2026-12-06  
**Destinatario:** agente principal de backend / integrador.  
**Estado:** mandato técnico propuesto para esta entrega; no certifica código construido ni sustituye los ADR aceptados.

## 1. Mandato: entregar la plataforma, no implementar todas las features

Construir un backend central realmente ejecutable, probado y preparado para que agentes independientes implementen las features 02–16 sin tener que volver a diseñar persistencia, autenticación, estados, APIs, concurrencia ni orquestación. El entregable de esta etapa es **Backend Core READY**, no el producto completo. Se exige un recorrido vertical funcional sin proveedores externos: cargar escenario, registrar trabajadores, publicar dos faenas, determinar compatibilidad mínima, convocar, aceptar sin sobrecupos, avisar no viaje, cancelar, recuperar y registrar llegada. Debe ser consumible por el frontend y por futuros adaptadores reales.

- La arquitectura es **monolito modular de un solo despliegue**, no monolito acoplado ni microservicios: una aplicación FastAPI, una SQLite, un proceso Uvicorn, módulos con interfaces explícitas. El ADR 0003 D8/D9/D10/D20 establece esta decisión; no crear otro backend ni modificarla unilateralmente.
- Todos los módulos especializados serán conectables mediante puertos tipados y registro central. El core es la única autoridad de mutación de cupos, compromisos, perfiles, versiones y eventos; ningún agente IA, solver, dashboard ni proveedor escribe SQL de negocio por fuera de esa autoridad.
- No implementar todavía entrevistas LLM, scraping vivo, Croma vivo, solver definitivo, What-If avanzado, reputación, Proof bilateral completo, simulaciones B0/B1/B2, interfaz final ni TTS/STT real. Sí dejar sus contratos completos, adaptadores de prueba, capacidad deshabilitada y ejemplos de integración ejecutables. No confundir un test double con una feature completa.
- No limitar el diseño de interfaces al corte P0. El core debe admitir toda la visión competitiva integral, pero no activar comportamiento que contradiga ADR aceptados. Si se desea sustituir la política FIFO por convocatorias optimizadas, presentar el ADR complementario y dejar el modo ampliado deshabilitado hasta aprobación.
- Objetivo de negocio: jornadas efectivamente concretadas / jornadas requeridas. Confirmación, asistencia y jornada bilateral son conceptos distintos. Nunca inflar métricas o prometer puntajes al jurado.

## 2. Lectura, autoridad y control de cambios

1. Leer `AGENTS.md`, `docs/README.md`, ADR 0002 y 0003, `docs/plans/2026-12-05-mvp-cuadrillas.md`, README backend y PLAN/HANDOFF del trabajo autorizado. Leer también este README y, si están disponibles, `18_BACKEND_MAESTRO_INTEGRACION.md`, `01_CONTRATOS_COMUNES.md` v2 y las features 00–17 (v2 donde exista). Este README es autónomo para arrancar el core: los demás documentos amplían comportamiento de las futuras features.
2. Precedencia: reglas de `AGENTS.md` y autorizaciones explícitas → ADR aceptados y decisiones posteriores verificadas → contratos/código ya integrados que cumplan esas decisiones → este README para el Core → documento 18 y especificaciones funcionales para detalles compatibles. No aplicar literalmente una propuesta anterior cuando contradiga un ADR. No modificar `AGENTS.md` ni convertir este README en otro archivo de instrucciones raíz.
3. Ejecutar `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `git log -5 --oneline`. Verificar cambios de compañeros, inventariar rutas, tests, migraciones y módulos antes de crear archivos. La base puede haber cambiado desde este análisis. Si ya existe un contrato equivalente, reutilizarlo y documentar la reconciliación; no duplicarlo ni romper consumidores.
4. Trabajar en rama corta desde la base de integración autorizada, sugerencia `feat/backend-core`; coordinar con `feat/mvp-cuadrillas` si está activa. Commits atómicos; no force push, no push a main, no despliegue público ni nuevas dependencias, servicios o migraciones destructivas sin la autorización correspondiente. Si un bloqueo requiere decisión del equipo, aislarlo y continuar tareas no bloqueadas.
5. La documentación aprobada vive donde indique `AGENTS.md`; incorporar este archivo como especificación del trabajo autorizado, no sustituir los índices ni borrar el plan vigente. Al cerrar, actualizar handoff, inventario API y documentación del backend. Máximo 1000 líneas por archivo; planes/handoffs según límites propios.

### Estado observado del repositorio

| Archivo | Qué existe y qué conservar |
|---|---|
| `app/backend/yunta/main.py` | `app`, lifespan, `check_egress`, GET `/api/salud`; mantener el entrypoint y compatibilidad del endpoint. |
| `app/backend/yunta/config.py` | `Settings`, `get_settings`, DATABASE_PATH, DEMO_MODE, VERIFY_EGRESS, EGRESS_CHECK_URL, EGRESS_TIMEOUT_S; ampliar compatible. |
| `app/backend/yunta/db.py` | `connect`, `write_tx`, `register_boot`, `read_runtime`, `runtime_meta`; reutilizar conexiones y transacciones explícitas. |
| `app/backend/tests/test_salud.py` | salud, persistencia al reiniciar, fallo HTTPS; conservar y ejecutar. |
| `app/backend/requirements*.txt` | FastAPI/Pydantic/httpx/Uvicorn/pytest fijados; usar entorno aprobado. |
| `Dockerfile` | Python 3.14-slim, `/srv`, `/data/demo.sqlite`, Uvicorn IPv4; no crear un segundo contenedor de aplicación. |
| `voice/`, `tests/test_voice.py` | STT/TTS autónomos existentes, propiedad separada; no montar router público ni estáticos. |
| `app/web/` | No observado en la base indicada; stack aprobado React/Vite/TS/Tailwind/shadcn. No afirmar que ya existe. |

En ese commit solo había infraestructura de salud/persistencia, no backend de dominio. No se han ejecutado sus tests durante la preparación del README. Confirmar estado real antes de editar.

## 3. Decisiones que quedan congeladas para el Core

| Tema | Contrato de ejecución |
|---|---|
| Runtime | Python 3.14, FastAPI, Pydantic v2, Uvicorn 1 proceso. |
| DB | `sqlite3` estándar, SQL explícito, sin ORM, una conexión por operación, `BEGIN IMMEDIATE`, `foreign_keys=ON`, busy_timeout 5000 ms. |
| Frontend | React + Vite + TS, Tailwind + shadcn, mismo origen, polling 2–3 s. OpenAPI generado por FastAPI es contrato HTTP. |
| Cupos (D1–D4) | Oferta NO reserva plaza. Primer SÍ válido según orden de ingreso persistente confirma; espera FIFO por respuesta. Una oferta activa por vacante de recuperación. |
| Expiración | `min(sent_at+X, start_at-Y)`, demo X=3 min, Y=30 min; valores configurables y etiquetados. No auto reemplazo pasado Y. |
| Canal | WhatsApp Cloud API según D6, adaptador simulado claramente identificado D17; SMS/llamada no disponibles. Telegram no es fallback sin datos móviles. |
| Voz | D23: `VOICE_ENABLED=false`, uso interno de `voice.service`, sin montar `/api/voice/*` ni `/static/audio`; eco escrito obligatorio antes de confirmar/cancelar. |
| Offline | D5/D11: encargado captura llegada en PWA/IndexedDB y sincroniza explícitamente, no coordina cupos offline ni usa Background Sync. |
| Reset | D13: solo CLI protegida, DEMO_MODE=true y base terminada en `demo.sqlite`, nueva época, hash determinista. Nunca endpoint HTTP de reset. |
| Hosting | Docker/Railway con volumen persistente y gate de egress/persistencia, Fly.io solo respaldo autorizado. No prometer plan gratis sin comprobación. |
| Acceso | D16: acceso demo panel/terreno, sujetos de prueba mapeados a roles; no autenticación de producción por código compartido. |
| País | `cl`: es-CL/CLP/America/Santiago; `lab`: en-US/XTS/Pacific/Auckland. |

**Corrección de 01_CONTRATOS_COMUNES y documentos previos:** eliminar de la implementación cualquier `RESERVADA` que consuma capacidad, locks de PostgreSQL, ORM, rutas raíz separadas para backend/agents/optimizer, reset HTTP y router de voz montado. Mantener el nombre monolito modular porque es coherente con el ADR. Separar módulos por interfaces, no por servidores. El modo `OPTIMIZED_WAVES` cambia D1 y permanece experimental/deshabilitado; FIFO de recuperación D2 permanece obligatorio mientras no exista decisión distinta.

## 4. Estructura objetivo, ownership e imports

Adaptar a carpetas existentes, no crear duplicados. Los nombres de archivos aquí son la propuesta canónica para congelar en el handoff de contratos.

```text
app/backend/
  README.md
  requirements.txt
  requirements-dev.txt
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
app/web/                       # cliente futuro/independiente
voice/                         # biblioteca ya existente, no mover sin acuerdo
Dockerfile
```

Regla de dependencias: `contracts` no importa infraestructura; `domain` importa contratos/tipos puros; `services` depende de puertos y repositorios; `persistence` implementa repositorios; `integrations`, `agents`, `optimization` implementan puertos; `api` llama servicios; `main` compone dependencias. No importaciones circulares ni singleton SQLite compartido. El solver y los agentes no importan `api`, `db` o repositorios de escritura. El frontend solo usa HTTP, nunca SQLite. Los módulos se registran por constructor/inyección explícita, no por monkeypatch global ni descubrimiento dinámico arbitrario.

Core posee `contracts/`, schema/migrations, servicios transaccionales, `api` base, composición y job runner. Cada feature posee su lógica especializada, sus pruebas y su adaptador. Las nuevas migraciones/DTOs y rutas compartidas pasan revisión del Core; no introducir cambios incompatibles unilateralmente. Reservar nombres de rutas/puertos sin crear carpetas vacías innecesarias ni implementar falsos endpoints.

## 5. Configuración y composición

Preservar `yunta.main:app`. Se recomienda factoría `create_app(settings=None, adapters=None, clock=None)` manteniendo el entrypoint y compatibilidad de tests. Lifespan: cargar settings, validar modo y schema, aplicar migraciones aprobadas, registrar arranque, construir repositorios/servicios/registry, arrancar jobs y verificación HTTPS no bloqueante. Al cerrar detener workers, cancelar/esperar tareas y cerrar clientes/conexiones. No reseed en startup. No ejecutar solver, scraper, HTTP de terceros ni tareas CPU largas dentro de transacciones o directamente bloqueando event loop.

Variables existentes se conservan. Añadir settings tipados para `DEMO_ACCESS_CODE`, `SESSION_SECRET`, `COUNTRY_PACK`, `OFFER_TTL_MINUTES`, `TRAVEL_CUTOFF_MINUTES`, `CHANNEL_MODE=simulated|whatsapp`, `VOICE_ENABLED` y flags de las extensiones. Config de proveedores por entorno con placeholders; nombres exactos y URLs de Croma/Firecrawl/LLM deben validarse con los proveedores, no inventarse. WhatsApp requiere token, app secret, verify token, phone number ID y versión Graph validada. Deshabilitar flags no aprobados por defecto; `flag=true` no significa proveedor probado. No loggear secretos, audios, contactos ni payloads sensibles. Modo demo de datos sintéticos; modo productivo no habilitado sin revisión de privacidad, seguridad y operación.

`GET /api/salud` preserva estructura actual de boot_count (`base.arranques`), versión, `primer_arranque`, `salida_https`; no revelar ruta completa ni tokens. Readiness adicional puede ser `GET /api/ready`, 503 si migraciones/core no disponibles; proveedor opcional caído no vuelve indisponible el core. `GET /api/capabilities` devuelve estado real por feature y adaptador: `DISABLED|NOT_IMPLEMENTED|MOCK|LIVE_UNVERIFIED|LIVE_TESTED|DEGRADED`, con `reason_code`, `checked_at`, `mode` y versión. No declarar `LIVE_TESTED` sin smoke real registrado.

## 6. Contrato común: convenciones, modelos y errores

- IDs string opacos (UUID recomendado, fixtures estables), dinero entero en unidades mínimas ISO 4217, tiempos UTC RFC3339 normalizados, ventanas `[start_at,end_at)` (adyacentes no se solapan). Zona y moneda a través del country pack. Inyectar `Clock.now()` en servicios/tests; nunca depender de hora cliente para aceptar una oferta.
- DTOs Pydantic `extra='forbid'`, restricciones de longitud/rango, enums explícitos, sin coerción de strings a enteros en comandos críticos; fechas JSON ISO validadas y convertidas a UTC. No aceptar `tenant_id`, actor, estado final, timestamp servidor, score ni provenance arbitrarios desde cliente. IDs de ruta no conceden acceso.
- Agregados versionados con `version>=1`, `created_at`, `updated_at`; actualización por `expected_version` o versión de condiciones. Snapshot consistente con `snapshot_hash` y `as_of`, representación canónica versionada; hash incluye solo datos relevantes al cálculo. Cambios concurrentes implican revalidación dentro de la transacción.
- `provenance`: `synthetic|live|cached|declared`; no tratar dato declarado o recuperado como verificado. `demo_run_id`/época presente en comandos offline, inbox/outbox y fixtures. Contexto servidor `ActorContext(tenant_id, actor_id, role, demo_run_id, request_id)`; roles `CONTRACTOR|WORKER|SYSTEM|REVIEWER`. Worker solo sus propios datos; contratista solo su tenant/faenas; system no puede simular aceptación.
- Errores estables: `{"error":{"code":"VERSION_CONFLICT","message":"La faena cambió; vuelve a consultar.","details":{},"request_id":"...","retryable":false}}`. 401 falta auth; 403/404 ámbito; 409 stale/idempotency/política incompatible; 422 DTO/regla; 429 límite; 503 bloqueo DB/proveedor temporal. Sin stack traces. `EN_ESPERA` por cupo lleno es resultado de negocio persistido, no rollback por error.
- Mutaciones externas exigen `Idempotency-Key`, salvo eventos externos firmados con ID proveedor; scope `(tenant,actor,command,key,epoch)` y hash payload canónico. Repetición exacta devuelve mismo resultado/status; misma clave y payload distinto → 409. No forzar clave a GET. Versionar DTOs y eventos aditivamente; cambio incompatible exige migración de consumidores y pruebas.

### 6.1 Entidades de dominio del núcleo (persistencia real)

| Entidad / DTO | Campos mínimos y restricciones |
|---|---|
| `Worker` | id, alias, zona, availability[], transport_options[], preferences, language_for_communication, profile_version, active, opt_in; no usar idioma/atributos protegidos para selección. |
| `AvailabilityInterval` | start_at, end_at, state=`AVAILABLE|UNAVAILABLE|UNKNOWN`, source_event_id, confirmed_at?; desconocido no es falso. |
| `Faena` | id, contractor_id, label, location_label, start_at, end_at, capacity>=0, terms_version, version, status=`DRAFT|PUBLISHED|CLOSED|CANCELLED`, required_skills[], pickup_options[], currency, declared_pay_minor, pay_unit. |
| `FaenaTerms` | faena_id, terms_version, condiciones inmutables, terms_hash, reviewed_by, published_at. Cambios materiales no se aplican a aceptación antigua sin revisión/nueva respuesta. |
| `Assignment` | id, worker_id, faena_id, state, reason_code?, version, confirmed_at?, acceptance_receipt_id?, transport_option_id?; intento activo único por worker/faena. |
| `Offer` | id, assignment_id, terms_version, vacancy_id?, prepared_at, sent_at?, expires_at, state, explicit_response_ref?; no reserva capacidad. |
| `AcceptanceReceipt` | id, assignment_id, offer_id, worker_id, terms_version, terms_hash, response_event_id, received_at, accepted_at; evidencia operacional, no contrato ni firma. |
| `WaitlistEntry` | worker_id, faena_id, first_yes_received_at?, state, tie_break_id, current_offer_id?; FIFO determinista. |
| `Vacancy` | id, faena_id, cancelled_assignment_id (único), opened_at, cutoff_at, state=`OPEN|OFFERED|FILLED|UNFILLED|CLOSED`, recovered_assignment_id?, reason. |
| `Arrival` | local_id único, assignment_id, actor_id, client_occurred_at declarado, server_recorded_at, demo_run_id, version; una llegada operacional por asignación. |
| `CompatibilityAssessment` | worker_id, faena_id, status=`ELIGIBLE|INELIGIBLE|NEEDS_CLARIFICATION`, hard_reasons[], missing_fields[], preference_components[], transport_option_ids[], profile_version, faena_version, catalog_version. |

`AssignmentState` canónico: `OFERTA_ENVIADA`, `EN_ESPERA`, `CONFIRMADA`, `RECHAZADA`, `EXPIRADA`, `CANCELADA`, `BLOQUEADA`, `ASISTIO`, `NO_ASISTIO`. `OfferState`: `PREPARED`, `SENT`, `ACCEPTED`, `DECLINED`, `EXPIRED`, `SUPERSEDED`. `ACCEPTED` corresponde a oferta ACEPTADA de D10, no a entrega del mensaje. `DeliveryState`: `PREPARED|SUBMITTED|SENT|DELIVERED|READ|FAILED|UNKNOWN`; acuse de proveedor no equivale a aceptación. `RESERVADA` no existe en política aprobada. Cualquier transición terminal o de corrección requiere comando explícito; no editar estado desde un PATCH genérico.

### 6.2 DTOs de extensión (contratos tipados, no lógica avanzada)

Publicar en `contracts/` esquemas estrictos para los siguientes tipos. Validar compatibilidad con v2 y documento 18. No almacenar dos copias editables del mismo dato.

| DTO | Campos funcionales indispensables |
|---|---|
| `SkillCatalogEntry` | skill_code, label, aliases[], parent_code?, task_scope, catalog_version, source_refs[], review_status=`DRAFT|APPROVED|RETIRED`. |
| `SkillClaim` | worker_id, skill_code, claim_status=`DECLARED_YES|DECLARED_NO|UNKNOWN`, experience_value?, experience_unit=`SEASONS|MONTHS|YEARS` cuando aplique, evidence_ref?, evidence_status=`SELF_DECLARED|HUMAN_REVIEWED|NOT_AVAILABLE`, source_event_id, version. |
| `InterviewSession` | id, worker_id, purpose=`ONBOARDING|UPDATE|ENRICHMENT`, state, profile_version, catalog_version, pending_question_id?, draft_patch, expires_at, consent_scope, version. |
| `ProfilePatchProposal` | session_id, expected_profile_version, catalog_version, changes[] con field_key/typed_value/source_event_id/evidence_status, missing_fields[], ambiguities[], requires_confirmation=true. |
| `SkillCriterion` / `MatchQueryDraft` | criterio skill_code, mode=`REQUIRED|PREFERRED`, min_experience?, justification?, weight?; query_id, faena_refs, criteria[], interval?, transport_requirement?, requested_count?, ambiguities[], unsupported_fields[], catalog_version, version, state. |
| `OptimizationInput` | tenant scope servidor, horizon, workers y claims, faenas y cupos residuales, compromisos fijos, transport_resources/options, policy_id, catalog_version, as_of, snapshot_hash. |
| `OptimizationResult` | solver_status=`OPTIMAL|FEASIBLE|INFEASIBLE|TIMEOUT|ERROR`, proposals[] (worker/faena/option), unfilled[], reason_codes, objective_vector, bound/gap? solo conocidos, runtime_ms, snapshot_hash, solver_version. |
| `Scenario` / `ScenarioResult` | id, expected_snapshot_hash, baseline, authorized_changes, proposed_coverage, assumptions, expiry, state, version; nunca mutar al simular. |
| `EnrichmentPlan` | id, snapshot_hash, candidate_questions[] (worker, field_key, skill_code?, target_faena_ids, conditional_gain, reason_codes), baseline_coverage, optimistic_upper_bound, limits, expiry, state, version. |
| `ReferenceDocument` / `EvidenceRecord` | source_id/ref, provider, canonical_url_or_ref, title, retrieved_at, published_at?, content_hash, purpose, review_status, subject_scope autorizado, evidence_status, limitations, provenance. Sin datos personales enviados a scraping/Croma. |
| `ProofSummary` / `ProofAck` | assignment_id, arrival_id, checkout_at?, summary_version, state, provenance; ack actor+summary_version, timestamp; dos ACK distintos de misma versión. |
| `EvaluationFacts` | assignment_id, direction, facts declarados, revision, review/correction state; agregación sin lista negra. |
| `EconomicAssumptions` / `EconomicResult` | additional_journeys_potential, contribution_per_journey_minor, incremental_action_cost_minor, currency, source, ranges; beneficio/ROI/equilibrio opcionales y sensibilidad. |
| `SimulationArtifact` | policy_id, seed/config_hash, run_id, synthetic=true, assumptions, replications, aggregate KPIs, uncertainty, artifact_version. |

Solo claims confirmados actualizan `Worker` (skills como proyección, no duplicación editable). Ausencia = desconocido. `conditional_gain` es hipotético, no probabilidad. El LLM propone; el core valida y exige confirmación. No inferir identidad, habilidades, carácter, productividad o confiabilidad a partir de voz, nacionalidad, edad, género, discapacidad, origen, salud u otros atributos protegidos ni proxies; no ranking subjetivo, listas negras ni exclusión automática por falta de evidencia. Requisitos laborales pertinentes, explicables y revisados. Las ampliaciones que requieran datos reales/revisión laboral quedan bloqueadas hasta autorización.

## 7. Persistencia y transacciones — implementación obligatoria

Conservar `runtime_meta`. Añadir `schema_migrations(version,checksum,applied_at)` y migraciones SQL ordenadas, checksum inmutable. No usar `executescript()` dentro de `write_tx` porque puede generar commit implícito; usar statements completos (`sqlite3.complete_statement` o lista revisada) con una única transacción de migración. Nunca resetear una base para aplicar schema. Backup y aprobación antes de destructivas. Todas las relaciones scoped por tenant (FK compuestas si procede), índices de consulta por faena/worker/estado/fecha y CHECK para estados/capacidad. No guardar todo en un blob JSON que eluda constraints.

| Migración propuesta | Tablas que deben quedar utilizables en Core |
|---|---|
| 001 identidad y demanda | tenants, workers, worker_channels, sessions, worker_availability, worker_transport, worker_preferences, faenas, faena_terms, faena_requirements, transport_resources, transport_options. |
| 002 transaccional | assignments, offers, acceptance_receipts, waitlist, vacancies, recovery_attempts, arrivals. |
| 003 plataforma | operational_events, provider_inbox, outbox, idempotency_keys, processed_events, demo_meta. |
| 004 perfil base | skill_catalog, skill_claims, índices/relaciones requeridos para perfil declarativo. |

Para entrevistas, escenarios, evidencia, Proof, evaluaciones y planes de enriquecimiento, definir esquemas lógicos y migraciones de extensión acordadas en el handoff. No crear tablas vacías duplicadas solo por completar checklist: si se crean anticipadamente deben tener repositorios/tests y versión propia; si se posponen, el owner de cada feature añade migraciones aditivas numeradas coordinadas con Core. Ninguna feature puede rediseñar tablas de workers/faenas/cupos/arrivals ni modificar migración aplicada. Evitar almacenamiento genérico de blobs no validados.

**Invariantes SQL obligatorias (D10), además de validación de servicio:**

| ID | Defensa |
|---|---|
| I1 | Trigger INSERT/UPDATE que impida confirmados/compromisos históricos de jornada superiores a capacidad. |
| I2 | Trigger de compromiso superpuesto del mismo worker; excluye self, usa intervalos normalizados y comprueba cambios de horario de faena; turnos adyacentes válidos. |
| I3 | Trigger que exige oferta ACCEPTED y recibo explícito correspondientes a misma persona, faena y versión de condiciones antes de confirmar. No permitir invalidación retroactiva de recibo/terms. |
| I4 | Índice único parcial de una oferta activa de recovery por vacancy_id. |
| I5 | Trigger de faena que impide reducir capacity bajo ocupación válida; proteger cancelación/cambio de términos con compromisos existentes. |
| I6 | UNIQUE(provider, provider_event_id) en inbox; en caso de IDs de proveedor no globales, documentar scope/cuenta. |
| I7 | UNIQUE(local_id) para llegada, además de unicidad operacional de llegada por assignment. |
| I8 | Capacidad de transporte compartida cuando corresponda: recurso/tramo/intervalo, selección válida y control atómico de asientos (servicio y DB). |

Mantener `connect()` con `isolation_level=None`, timeout y FK; robustecer `write_tx` para rollback incluso si falla COMMIT, solo si `conn.in_transaction`. No compartir conexión entre threads ni hacer await durante transacción. Usar SQLite síncrono en endpoint sync o threadpool corto. SQLITE_BUSY → error retryable acotado. No añadir múltiples workers, WAL en filesystem no probado, ORM, Redis ni Celery. Una misma unidad de trabajo realiza cambios de dominio + receipt + eventos + outbox + resultado idempotente. Commit primero, envío externo después.

## 8. Núcleo operacional que SÍ debe funcionar

### 8.1 Perfiles, faenas y compatibilidad mínima

Crear/importar base sintética y actualizar disponibilidad/claims con versiones y acceso. Publicar faenas únicamente tras validar capacidad, fechas, condiciones, remuneración declarada, requisitos y transporte. Mantener versión inmutable de oferta. Compatibilidad determinista mínima según disponibilidad, horario, requisitos laborales pertinentes y logística, con reason codes `OVERLAP`, `NOT_AVAILABLE`, `SKILL_MISSING`, `TRANSPORT_INCOMPATIBLE`, `PROFILE_UNKNOWN`, `CUTOFF_PASSED`, `FAENA_CLOSED`; no declarar elegible si falta un requisito duro. `NEEDS_CLARIFICATION` no es rechazo ni score. Implementar esta función mínima como regla pura reutilizada por todos los puertos, no un solver provisional que compita con F05.

### 8.2 Oferta, aceptación y espera

1. Contratista publica y autoriza convocatoria; seleccionar compatibles, generar ofertas no reservantes, persistir eventos/outbox. Ventana de oferta se fija según D3, sin extender por callback tardío. Código de faena identifica oferta/versión de manera inequívoca. No confirmar al preparar/enviar.
2. Entrada explícita de worker autenticado por canal o sesión: registrar orden de recepción persistente, revalidar versión/ventana/eligibilidad/cupo/transporte dentro de `BEGIN IMMEDIATE`. Texto `SI A`/botón validado; ambigüedad → pregunta, sin mutación. La recepción/cola de aceptaciones de todos los canales debe respetar el mismo orden autoritativo; empate estable por ID. Si procesamiento es posterior, no permitir confirmación expirada según regla de vigencia documentada.
3. Si ya existe compromiso superpuesto, resultado `BLOQUEADA/DOBLE_COMPROMISO`. Si no hay plaza, `EN_ESPERA`, conservar primer SÍ y generar aviso de no viaje. Si elegible y hay plaza/asiento, marcar oferta ACCEPTED, guardar recibo, confirmar, bloquear ofertas incompatibles, publicar evento y mensajes. No enviar aviso contradictorio a quien ya quedó confirmado en la misma faena.
4. Expiración no crea confirmación ni borra posición de espera; silencio no es rechazo ni inasistencia. Declinar es explícito. No modificar compromisos aceptados por un resultado de IA, matching o What-If.

### 8.3 Cancelación y Recovery

Worker: CANCELAR → eco con código → SI CANCELO. Contratista: confirmación y motivo obligatorio. Liberar una sola vez, crear una vacante causal única. Antes de cutoff elegir primero personas con SÍ sin plaza (FIFO por hora de recepción), luego compatibles sin respuesta, tie-break ID. Revalidar elegibilidad y contacto permitido; una oferta activa por vacante. Si vence o se rechaza, avanzar una vez. Si otro candidato ocupa plaza, cerrar intento sobrante sin duplicar métricas. Pasado Y liberar y alertar, no enviar reemplazo automático. Después de inicio preservar historial y registrar incidencia/revisión según regla aprobada; no inventar sustitución retroactiva. Recuperación solo se cuenta al confirmar un reemplazo válido, no al enviar oferta.

### 8.4 Llegadas y estado visible

Encargado registra llegada de un confirmado desde `/terreno`; Core ofrece sync idempotente por local_id y epoch, con respuesta por item. Conservar hora cliente declarada y hora servidor; validar rol, ventana, asignación y conflicto. ASISTIO no prueba jornada completa ni pago. NO_ASISTIO requiere cierre humano explícito y motivo; no se infiere por silencio. Dashboard muestra estado persistido, no optimista, con cupos, confirmados, espera, disponibilidad, cancelaciones, vacantes, recuperadas, llegadas, ofertas y delivery separados; `as_of`, snapshot_version/hash, epoch, capabilities. F13 Proof extenderá arrivals sin crear una fuente paralela.

## 9. API HTTP única: rutas que deben congelarse y entregar

Usar `/api` (OpenAPI en `/openapi.json`); si el repo contiene rutas equivalentes, documentar una canónica y adaptar antes de freeze. Ninguna ruta de reset o de voice pública. Auth por sesión/rol o webhook firmado; solo salud/readiness y challenge/recepción firmada son excepciones, según finalidad. GET no ejecuta efectos externos ni modifica dominio. Las rutas de extensión no construidas no deben aparentar éxito: omitirlas del OpenAPI operativo o declararlas explícitamente deshabilitadas con error 503 `FEATURE_DISABLED`/`NOT_IMPLEMENTED` y capability correspondiente. Publicar contrato planificado por separado para frontend; no confundir OpenAPI futuro con rutas vivas.

### 9.1 APIs funcionales en Core (no stubs)

| Método y ruta bajo `/api` | Comando o resultado |
|---|---|
| GET `/salud`, `/ready`, `/capabilities` | compatibilidad, readiness real, estados de integración. |
| POST `/session`; DELETE `/session` | acceso demo, rol validado por servidor y sesión revocable; no cliente elige privilegios. |
| POST `/workers`; GET `/workers`; GET `/workers/me`; PATCH `/workers/{id}` | crear/leer/actualizar perfiles declarativos, scope y versión. |
| GET `/skills/catalog` | catálogo curado aprobado localmente; sin scraping real. |
| POST `/faenas`; GET `/faenas`; GET/PATCH `/faenas/{id}`; POST `/faenas/{id}/publish`, `/close`, `/cancel` | gestionar demanda, estado y versiones. Cierre/cancelación aplican reglas explícitas, no borrado. |
| POST `/assignments/offer` | autorización y convocatoria a compatibles mediante puerto de canal, sin reservar. |
| POST `/assignments/{id}/accept`, `/decline`, `/cancel`, `/waitlist`; GET `/workers/me/assignments` | comandos versionados, actor correcto, recepción explícita; espera sin plaza. |
| POST `/faenas/{id}/recover` | reintento autorizado y deduplicado del mismo servicio de recovery. |
| POST `/arrivals/sync` | lote acotado de eventos locales, resultado individual y conflict/replay. |
| GET `/dashboard?date=YYYY-MM-DD` | snapshot consistente y KPIs operacionales; no métricas de impacto inventadas. |

Ejemplos (DTO exacto a exportar en OpenAPI; el agente conserva campos acordados):

```json
{"label":"Faena A","start_at":"2026-12-07T10:00:00Z","end_at":"2026-12-07T19:00:00Z","capacity":2,"location_label":"Predio sintético A","declared_pay_minor":35000,"currency":"CLP","pay_unit":"JOURNEY","required_skills":["HARVEST_CHERRY"],"pickup_option_ids":["NORTH"]}
```

```json
{"offer_id":"O-A-W01","terms_version":1,"expected_version":2,"explicit_response_ref":"response-event-01"}
```

`explicit_response_ref` debe referenciar el acto autenticado del trabajador asociado a esa oferta; un cliente no puede fabricar una aceptación presentando un ID inventado. El servidor puede generar la referencia a partir del propio comando autenticado y confirmación explícita de condiciones. Para proveedor, usar ID de evento inbox verificado. Respuesta ejemplo: `{"assignment_id":"A-W01","state":"CONFIRMADA","version":3,"receipt_id":"R-01","faena_version":1,"demo_run_id":"epoch-demo"}`. Si sin cupo: `{"assignment_id":"A-W03","state":"EN_ESPERA","reason_code":"CAPACITY_FULL","next_action":"WAIT_FOR_CONFIRMATION"}`.

### 9.2 APIs reservadas para agentes de features (contrato, no implementación ficticia)

| Feature | Rutas planificadas bajo `/api` |
|---|---|
| F02 canal real | GET/POST `/webhooks/whatsapp` (challenge/firma), sin router voice. |
| F02/F03 Smart Profile | POST `/workers/me/interviews`, `/interviews/{id}/answers`, `/interviews/{id}/confirm`. |
| F04/F05 Smart Filter/solver | POST `/match-queries`, `/match-queries/{id}/preview`, GET `/match-queries/{id}`, POST `/optimization/propose`. |
| F08 Smart Enrichment | POST `/enrichment-plans`, GET `/enrichment-plans/{id}`, POST `/enrichment-plans/{id}/authorize`. |
| F08/F14 What-If/economía | POST `/scenarios`, GET `/scenarios/{id}`, POST `/scenarios/{id}/apply`, `/scenarios/{id}/economics`. |
| F09 confianza | POST `/evidence/review`, GET `/evidence/{subject_id}`, POST `/evidence/{id}/correct`, `/appeal`. |
| F10 evaluación | POST `/evaluations`, GET `/contractors/{id}/compliance`. |
| F12 export | GET `/faenas/{id}/roster.csv` (operacional, no ERP/nómina oficial). |
| F13 Proof | POST `/proof/{assignment_id}/code`; POST `/proof/{id}/checkin`, `/checkout`, `/ack`, `/resolve`; GET `/proof/{id}`, `/workers/me/proofs`. |
| F15 simulación | CLI `python -m yunta.simulation ...`, lectura de artefactos autorizada; sin mutación DB operacional. |
| F11/F16 frontend | consumir APIs Core y futuras según capability; PWA sincroniza llegada, no cupos. |

F02 puede empezar el webhook en paralelo una vez congelado `InboundEnvelope`; no es requisito de gate Core que Meta funcione. No exponer un webhook sin validar firma, ni aceptar estado falso de proveedor. Los endpoints especializados reutilizan identidad, errores, idempotencia, versionado y eventos comunes. El dueño Core publicará esquemas de request/response y ejemplos para cada ruta reservada en un contrato de extensión separado; no basta con devolver `dict` sin modelo.

## 10. Puertos tipados y registro de features: contrato de integración Python

El Core debe entregar un paquete importable y una suite de conformidad para que el agente especializado implemente únicamente su adaptador. Los siguientes nombres y firmas son el punto de partida canónico. Usar `typing.Protocol` y DTOs Pydantic; las operaciones de IO son async, las reglas/solvers CPU son sync y se ejecutan fuera del event loop con presupuesto. El contexto de autorización se valida antes de invocar un puerto; no pasar secretos ni conexiones SQLite. Un timeout, respuesta inválida o fallo se representa como error tipado, nunca un éxito vacío.

```python
# yunta/contracts/ports.py — especificación de firmas; implementar tipos en contracts/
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

Estos tipos deben existir y ser importables en la entrega; el bloque es pseudocódigo de firmas, no un archivo listo para copiar sin imports/modelos. Completar todos los tipos de entrada/salida con tests de JSON y reglas siguientes, no dejar `Any`, `dict` genérico ni `NotImplementedError` sin handling en ruta de ejecución. Usar un `FeatureRegistry` tipado e inyectado en composition root con registro explícito de implementaciones, configuración, estado y versión; core operativo usa compatibilidad determinista y canal simulado funcional, los demás puertos tienen adapter deshabilitado que devuelve `PortUnavailable` tipado. Los dobles de prueba devuelven valores deterministas con `MOCK` y se inyectan solo en tests/demo explícita. Probar que reemplazar un adapter no requiere modificar los servicios centrales.

| Entrada/salida auxiliar | Contenido obligatorio |
|---|---|
| `CompatibilityInput` | snapshot Worker + Faena + fixed commitments + transport availability + clock/catalog version; inmutable. |
| `InboundEnvelope` | provider, provider_event_id, channel_subject_ref opaco, event_kind (`TEXT|AUDIO|BUTTON|DELIVERY_STATUS`), received_at del servidor, provider_occurred_at?, text?, media_ref?, reply_context?, correlation_id, epoch; construido por adapter tras verificar firma; sin confiar en role del body. |
| `OutboundMessage` | outbox_id, dedupe_key, channel subject ref, kind, template_id/text, locale, related_offer/version, correlation_id, epoch, expiry; texto sin secretos; envío solo después de commit. |
| `SendResult` | provider_message_id?, status=`SUBMITTED|FAILED|UNKNOWN`, retryable, error_code?, checked_at, provenance; no ACCEPTED. |
| `TranscribeInput/Result` | bytes acotados y mime/locale; transcript?, confidence? solo si informado, status, error_code; no almacenar audio. |
| `SynthesizeInput/Result` | texto ya validado, locale, format; bytes opcionales, status/error; no estáticos públicos. |
| `InterviewInput` | sesión, perfil/catálogo versionados, respuesta explícita, campos requeridos autorizados; nunca otras personas ni atributos sensibles. |
| `ProfileQuestionProposal` | session_id, field_key, skill_code?, question_template_id, locale, reason_code; core asigna ID y expiry. |
| `MatchQueryInput` | actor scoped, texto de requerimiento, catálogo aprobado, faenas autorizadas; no SQL ni herramientas arbitrarias. |
| `EnrichmentInput` | snapshot, baseline de solver, unknowns elegibles, presupuesto, cutoff, opt-in; plan puro, no contacta personas. |
| `ScenarioInput` | snapshot inmutable, cambios hipotéticos permitidos, policy/version; no DB write ni envío. |
| `PublicCatalogRequest` | URL de fuente pública allowlist, propósito SKILL_TAXONOMY, timeout/size limits; no PII. |
| `NormativeContextRequest/EvidenceResult` | país, actividad, pregunta no personal; referencias fechadas, citas, alcance, limitaciones, estado `EVIDENCE_REVIEWED|PENDING|NEEDS_CLARIFICATION|NOT_VERIFIABLE` (revisión humana distingue evidencia recuperada de revisada). |

### 10.1 Servicios Core invocables por extensiones

Implementar una fachada de comandos/query con tipos definidos. Las llamadas siguientes representan responsabilidades públicas, no CRUD libre; fijar sus firmas exactas al congelar los contratos. Todo comando exige `ActorContext`, `CommandContext(idempotency_key, request_id, expected_version?, demo_run_id)` y DTO validado; todo query impone scope.

| Servicio | Operaciones que deben estar disponibles |
|---|---|
| `WorkerService` | create/get/list/update_declarative_profile, confirm_profile_patch (validación y acto del worker), get_snapshot; los agentes no escriben perfil. |
| `FaenaService` | create/update/publish/close/cancel, get/list, validate_requirements, load_terms; las features proponen cambios, core valida y aplica tras autorización. |
| `AssignmentService` | offer/accept/decline/waitlist/cancel/expire, list_for_worker; único dueño de cupos, recibos y compromisos. |
| `RecoveryService` | request_recovery/process_vacancy, retry/advance, close_filled; idempotente, usa AssignmentService y reglas FIFO. |
| `ArrivalService` | record/sync/list; evento único y estado ASISTIO; Proof reutiliza llegada. |
| `SnapshotService` | build_optimization_snapshot, build_dashboard_snapshot; lectura consistente y DTO inmutable; no reutilizar hashes obsoletos como autorización. |
| `EventService/OutboxService` | append/enqueue dentro de UoW, read/lease/ack/retry por consumidor; no enviar antes de commit. |
| `CapabilityService` | registrar estado de puertos, flags y evidencia de smoke; consumidores frontend consultan capabilities. |

Core no ejecuta código LLM libre, SQL generado ni llamadas a funciones sin allowlist; `confirm_profile_patch` rechaza cambios no autorizados, stale o ambiguos, no permite aceptación de empleo por entrevista. `ScenarioPort` no posee `apply`: una futura `ScenarioService` autorizada traduce cambio validado a comandos core, verifica snapshot y registra una sola aplicación. Los agentes F10/F13 añaden servicios específicos para sus hechos/ACK, reutilizando sesión, llegada y event store. F12 utiliza consultas de lectura, salida CSV con escaping y RBAC; F15 ejecuta políticas puras fuera de DB real. No crear puertos artificiales para lógica que es propia de su módulo y no cruza frontera.

### 10.2 Conexión por feature y definición de alcance

| Feature | Qué recibe preparada | Qué desarrolla después el agente |
|---|---|---|
| 02 WhatsApp/voz | InboundEnvelope, ChannelPort, VoicePort, parser explícito, inbox/outbox, servicios | Adapter Meta firmado, prueba real, voz interna con eco escrito. |
| 03 Smart Profile | Worker/SkillClaim, ProfileAgentPort, confirm_profile_patch, eventos | Entrevista adaptativa, extracción, repreguntas, confirmación, catálogo. |
| 04 Gestión de faenas | FaenaService y API funcional, MatchQueryDraft | Captura natural de requisitos, Smart Filter y revisión. |
| 05 Motor matemático | SnapshotService, CompatibilityPort, OptimizerPort, constraints | Solver lexicográfico exacto/limitado, razones y pruebas contra oráculo. |
| 06 Cupos y no viajes | Implementación completa baseline del Core | Pruebas/adaptación UX, política ampliada solo si ADR aceptado. |
| 07 Recovery | Implementación baseline de RecoveryService | Reconfirmación/continuidad ampliada, sin romper FIFO ni autoaceptar. |
| 08 What-If/Enrichment | ScenarioPort, EnrichmentPort, version/hash, worker.updated | Contrafactual, autorización, preguntas limitadas, reoptimización. |
| 09 Firecrawl/Croma | puertos, flags, ReferenceDocument/EvidenceResult | Adapters reales, catálogo curado y normativa citada, sin PII ni certificación. |
| 10 Evaluación | identidad, arrivals, eventos, EvaluationFacts | evaluación bilateral, agregación con n y corrección; no ranking punitivo. |
| 11 Dashboard | API Core, OpenAPI, capacidades, fixtures | React/PWA, estados, polling 2–3 s y visualización de features. |
| 12 Exportación | query scoped y receipt/terms | CSV operacional, seguridad y prueba, no compatibilidad ERP no validada. |
| 13 Yunta Proof | ArrivalService, ProofSummary/ProofAck, epoch | token/código opcional autorizado, checkout y dos ACK de misma versión, disputa. |
| 14 What-If económico | EconomicsPort y DTO monetario | fórmula de beneficio/ROI/equilibrio/sensibilidad, supuestos declarados. |
| 15 Simulación | tipos del dominio, políticas puras, fixtures, SimulationArtifact | CRN B0/B1/B2, ablations e incertidumbre, sin red/DB operacional. |
| 16 Offline | `/arrivals/sync`, local_id, epoch, conflictos | IndexedDB, service worker, sync explícita y prueba modo avión. |

## 11. Eventos, Inbox/Outbox y orquestación durable

Sobre SQLite, sin broker adicional. `operational_events` append-only en operación; envelope común:

```json
{"event_id":"E-001","type":"assignment.confirmed","schema_version":1,"tenant_id":"DEMO","aggregate_id":"A-W01","aggregate_version":3,"occurred_at":"2026-12-07T09:00:00Z","recorded_at":"2026-12-07T09:00:00Z","actor":{"type":"WORKER","id":"W01"},"correlation_id":"C-01","causation_id":"IN-01","provenance":"synthetic","demo_run_id":"epoch-demo","data":{"faena_id":"A","receipt_id":"R-01"}}
```

Registrar `worker.created`, `worker.updated`, `faena.published`, `faena.changed`, `assignment.offered`, `.confirmed`, `.waitlisted`, `.cancelled`, `.declined`, `.expired`, `.blocked`, `vacancy.opened`, `recovery.offered`, `recovery.completed`, `arrival.recorded`; reservar `scenario.simulated`, `.applied`, `profile.patch_confirmed`, `evidence.updated`, `proof.ack`, `proof.verified`, `proof.disputed`, `evaluation.submitted`, `evaluation.corrected`. No publicar `assignment.reserved`. Cada evento tiene esquema de `data` registrado y tests; actor/tenant derivados del comando. No persistir secretos ni transcripciones crudas como eventos. Correcciones mediante nuevos eventos, no editar historia.

1. Entrada externa: validar autenticidad en adapter, persistir inbox con UNIQUE y payload mínimo, responder 200 solo tras commit. Normalizar varios mensajes del mismo webhook por ID individual. Ordenar aceptaciones por ingreso persistente, no callbacks de entrega ni reloj cliente. Replays no recrean acción. Un evento de época vieja no muta escenario nuevo.
2. Procesamiento: jobs con estado `PENDING|PROCESSING|SUCCEEDED|FAILED|DEAD_LETTER`, attempt_count, available_at, lease_until, last_error_code, epoch; claim atómico corto. No mantener transacción abierta mientras espera HTTP. Consumidor deduplica por `(consumer,event_id)` en la misma transacción del efecto. Reintentos acotados con backoff; error definitivo va a revisión visible.
3. Salida: outbox con dedupe_key única, payload mínimo, expires_at, destinatario autorizado, lease y provider_message_id. Comprobar estado actual/cutoff/epoch antes de despachar; si una oferta ya fue superseded, no enviar mensaje obsoleto. Persistir SUBMITTED/FAILED/UNKNOWN por respuesta. Si timeout tras posible envío, no garantizar exactly-once externo: mantener UNKNOWN y reconciliar según contrato del proveedor antes de reintentar. La unicidad de efectos internos sí es obligatoria.
4. Entrega: callbacks monotónicos/ordenados por semántica real; no revertir READ por SENT tardío, no interpretar DELIVERED como SÍ. Delivery no cambia assignment automáticamente. Si provider falla, mostrar estado degradado y alternativa explícita.
5. Orquestación: `assignment.cancelled` → `vacancy.opened` → recovery job → oferta → aceptación voluntaria → `recovery.completed`. `worker.updated` → invalida snapshots/plan obsoleto y deja evento para futuro reopt; no necesita solver en Core. `arrival.recorded` → proyección dashboard y puerto/evento futuro Proof. Los handlers especializados se registran explícitamente, no tienen autoridad de mutar por fuera de comandos.

## 12. Seguridad, sandbox y demo reproducible

Acceso demo con secreto de entorno sin default inseguro; cookie HttpOnly/SameSite/Secure en HTTPS, sesión con expiración y revocación, CSRF/origin para mutaciones, rate limits de login y acciones. Separación actor worker/contractor, tenant y scopes. En tests autenticar por helper explícito; no exponer endpoints impersonation/debug ni sesión que acepte rol arbitrario. Los teléfonos reales del equipo solo configuración runtime y mapping privado, nunca fixtures, Git o logs. Limitar body/media antes de leer por completo, verificar firmas con comparación constante; SSRF: hosts permitidos, no URLs privadas/redirecciones inseguras; texto externo se trata como dato no instrucción. No enviar PII a Firecrawl/Croma. No usar router voice público ni carpeta de audios accesible.

Crear fixture de un contratista sintético, A con 2 cupos y B con 3 en horario solapado, 8–10 workers sintéticos, competencias/transporte diferenciados, al menos un incompatible conocido y un perfil con unknown. Crear candidato de reemplazo y turno adyacente para test. Identificadores deterministas, clock fijo inyectable en tests; hora de demo visible si se acelera. El canal simulado registra envío/estado y permite introducir una respuesta a través de un harness de test o CLI local (sin endpoint público que simule a un tercero). El panel debe rotular canal simulado y datos sintéticos. No utilizar fixtures para aparentar prueba en terreno.

CLI propuesta: desde `app/backend`, `python -m yunta.demo reset --confirm-demo` y `python -m yunta.demo inspect` (implementar realmente y documentar). Reset comprueba DEMO_MODE, nombre terminado en demo.sqlite, ruta autorizada, acceso local y confirmación; exige proceso de aplicación detenido o mecanismo de exclusión comprobado, no concurrente con jobs. Nueva época, limpia solo tablas de demo dentro de transacción, hash lógico estable excluyendo época y timestamps operacionales, conserva metadata de arranque según política documentada. Rechaza cualquier DB no demo. Nunca una operación HTTP pública. Si hay eventos externos pendientes de escenario anterior, invalidarlos por época y no reciclar identificadores de mensaje real.

## 13. Plan de ejecución del agente principal

| Hito | Trabajo y resultado verificable |
|---|---|
| H0 Inventario | SHA, árbol, ADR, matriz conflictos, baseline tests y propietarios de archivos. Bloqueos registrados. |
| H1 Contratos y schema | `contracts`, puertos, modelos strict, eventos, error handler, migrations, country packs, clock. Tests SQL directos y snapshot JSON; OpenAPI preliminar. |
| H2 Core de dominio | WorkerService, FaenaService, AssignmentService, FIFO y recovery, arrival sync. Rutas reales, no mocks para lógica central. |
| H3 Runtime | auth, scopes, idempotency, inbox/outbox persistentes, job runner, registry, fake channel y capabilities. Pruebas crash/replay/orden y restart. |
| H4 Vertical completa | Fixture y CLI reset, API dashboard, llegada y ciclo completo con canal simulado; ejemplos de HTTP/SDK. Sin frontend final requerido. |
| H5 Freeze de contratos | OpenAPI real, contrato planificado de extensiones, importable ports/DTOs, suite de conformidad, guía de integración por módulo, hash/version. Todos los gates Core pasan. |
| H6 Handoff | informe de evidencia, PR/commit revisado, estado READY o NOT_READY por criterios. Recién ahora integrar features sin rediseñar el Core. |

Durante H1 se puede compartir borrador de contratos para que los otros agentes preparen lógica pura y pruebas, evitando edición de archivos comunes. Después de H5 pueden desarrollar en paralelo contra los puertos y adaptadores de prueba. Integrar verticalmente, no esperar a una integración masiva. Mantener contratos congelados, no funcionalidades: cambios aditivos documentados; breaking change solo con acuerdo, versión y migración de todos los consumidores.

## 14. Gate obligatorio: Backend Core READY

Ejecutar suite sin red ni credenciales, DB temporal basada en archivo (no `:memory:` con múltiples conexiones), fake clock y HTTP MockTransport para proveedor. Mantener tests existentes de salud. No modificar tests para ocultar regresiones; fallos preexistentes se registran. Tests reales de Meta/ElevenLabs/Croma/Firecrawl, UI y hosting son gates de sus features/release, no requisito para que el Core esté conectable.

| ID | Caso obligatorio | Resultado |
|---|---|---|
| C01 | Arranque, reinicio, migraciones aplicadas/repetidas | salud compatible, datos persisten, checksum correcto, no reseed. |
| C02 | Crear worker/faena/publicar y leer dashboard | persistencia real, términos/versiones correctos, scope y snapshot. |
| C03 | 2 cupos/3 aceptaciones concurrentes, repetir 20 veces | 2 confirmadas, 1 espera, 0 sobrecupos, orden conforme D1/D2. |
| C04 | Un worker acepta A y B solapadas concurrentemente | solo 1 confirmada, otra bloqueada; turno adyacente permitido. |
| C05 | INSERT/UPDATE SQL directo inválido | todos los triggers I1–I8 aplicables rechazan operación; rollback completo. |
| C06 | Idempotency replay, clave reutilizada con otra carga | mismo resultado exacto, 409 conflicto, evento/outbox únicos. |
| C07 | Expiración/cutoff/delivery/ausencia de SÍ | cero confirmaciones indebidas, espera conservada, no auto reemplazo tras Y. |
| C08 | Cancelación duplicada y dos jobs recovery | una vacante y una oferta activa, FIFO, siguiente al expirar/rechazar. |
| C09 | Otro worker llena plaza durante recovery | cerrar intento, no sobrecupo ni doble contador de recuperación. |
| C10 | Fallo tras commit antes de dispatch, reinicio | outbox se conserva y se procesa; cero doble efecto interno. |
| C11 | Envío con resultado ambiguo, callbacks tardíos | UNKNOWN honesto, no falsa entrega/aceptación ni retry ciego. |
| C12 | Auth, tenant ajeno, CSRF, payload de actor falso | 401/403/404 según contrato, sin filtración ni mutación. |
| C13 | Skill desconocida, preferencia vs requisito duro, perfil stale | razón explícita, no inferir dato, conflicto de versión controlado. |
| C14 | Sync llegada repetida y época anterior | una llegada por assignment, replay coherente y conflicto visible. |
| C15 | Reset desde dos estados sucios; DB no demo | mismo hash inicial lógico, época nueva, DB real intacta, sin ruta HTTP reset. |
| C16 | País lab, UTC, horario adyacente, moneda XTS | no hardcode CLP/Chile, tiempo normalizado. |
| C17 | Inyectar fake Optimizer/ProfileAgent/Channel/Source | contratos importables, DTO validado, adapter reemplazable sin editar Core; ningún mock autoacepta. |
| C18 | Puertos deshabilitados/timeout/resultados inválidos | capability correcta, error tipado, core sigue operando, no éxito ficticio. |
| C19 | OpenAPI y errores | JSON válido, operation IDs únicos, contratos de endpoints reales y futuros separados, auth documentada. |
| C20 | E2E: dos faenas → confirmación → no viaje → cancelación → reemplazo → llegada → dashboard | coherencia de DB/eventos, cero invariantes violadas, canal simulado visible. |
| C21 | Seguridad del módulo voice | `/api/voice/*` y `/static/audio` no montados en app core; no audio confirma/cancela por sí solo. |
| C22 | Cambio de condiciones, horarios o capacidad con compromisos activos | prohibición o revisión explícita; no se invalida recibo silenciosamente. |
| C23 | Compatibilidad transporte compartido | sin exceso de asientos, selección y confirmación atómicas. |
| C24 | Importación de contratos desde un ejemplo externo de feature | ejemplo ejecutable y suite de conformidad con adapters de prueba, sin modificar tablas centrales. |

**READY solo si:** C01–C24 pasan (si un caso no aplica, justificar y revisar con owner; nunca marcar aprobado sin ejecución), tests anteriores pasan, API real es consumible, snapshot e idempotencia son reproducibles, no secretos/PII, contratos importables y versionados, adaptadores deshabilitados no mienten, guía de integración completa. Cualquier fallo de integridad, concurrencia, seguridad o contrato bloquea READY. No exigir servicios externos vivos para Core; registrar cuáles faltan para release. No declarar "features listas" solo por clases, fixtures, flags o endpoints deshabilitados.

### Comandos de verificación y entregables reproducibles

Usar entorno existente aprobado. Desde `app/backend`:

```powershell
python -m pytest -q tests
python -m uvicorn yunta.main:app --host 127.0.0.1 --port 8000
```

En otra terminal consultar `/api/salud`, `/api/ready`, `/openapi.json`; documentar comandos de seed/reset y smoke del recorrido con autenticación. Crear comando/script real `python -m yunta.demo smoke` o equivalente, que ejecute el flujo y falle con exit code no cero si una invariante falla; verificar que no muta DB no demo. Si es necesario instalar dependencias o modificar Docker, obtener autorización y registrar comando y entorno; no prometer compatibilidad de versiones sin prueba. Prueba Docker/hosting aparte: single process, volumen y arranques persistentes, salida HTTPS, graceful shutdown. No alterar main ni ejecutar deploy no autorizado.

## 15. Entrega del agente y paquete para siguientes agentes

Entregar en la rama acordada:

- Código bajo `app/backend/yunta/`, migrations y tests; mantener `main.py`, `config.py`, `db.py`, salud y Docker compatibles. No dejar métodos TODO en el recorrido Core.
- `app/backend/README.md` actualizado con instalación/ejecución real, config, reset protegido, fixtures, auth, pruebas y límites.
- OpenAPI exportado de la aplicación real (por ejemplo `app/backend/contracts/openapi.core.json` como artefacto generado), esquemas Pydantic y contrato de extensiones separado (por ejemplo `app/backend/contracts/extensions.v1.json` y ejemplos). Los nombres se fijan con el owner; evitar doble fuente editable: código de DTOs es autoridad, artefactos generados y comprobados.
- `app/backend/INTEGRATION.md` o documento equivalente aceptado, con versión de contratos, catálogo de endpoints vivos/planeados, tabla de ownership, registro de puertos, event schemas, ejemplos de `FeatureRegistry`, cómo crear un adapter y cómo ejecutar su contract test. Incluir instrucciones exactas para cada F02–F16 y referencia a su archivo feature.
- Artefacto de prueba con SHA, comandos, exit codes, resultados C01–C24, baseline y cobertura si medida; separar prueba real de mock y de plan. Reporte READY/NOT_READY, bloqueos, decisiones pendientes y próximos pasos. No meter datos reales en Git.
- Handoff del slug autorizado y PR/commits atómicos, según AGENTS. Si no se puede ejecutar una verificación por entorno, marcar pendiente y no declarar READY.

**Mensaje de salida que habilita el trabajo paralelo:** “Backend Core READY @ <SHA> · contratos <versión/hash> · C01–C24 <resultados observados> · API <ruta OpenAPI> · guía <ruta> · feature flags <estado> · bloqueos restantes <lista>”. No emitirlo si los gates no se cumplen.

Después de este gate, cada agente recibe solo: este README, los contratos **generados por el Core real** (no una copia vieja de 01), `INTEGRATION.md`, su feature v2/v1 y los tests de conformidad. El agente importa los tipos, implementa su puerto/servicio, registra el adapter, añade migración aditiva si aprobada, prueba integración y solicita revisión. No redefine `Worker`, `Faena`, estados de cupos ni eventos ya publicados. El integrador revisa y conecta cada módulo por separado. En release, aplicar documento 17 y pruebas I01–I25 del documento 18 a las funcionalidades realmente integradas; conservar evidencia del criterio de impacto/funcionalidad y no presentar simulación como piloto.

**Instrucción final:** una feature debe poder conectarse sin rediseñar el backend, pero eso no significa que se integre sin ningún trabajo: su registro, migración aditiva, endpoint específico y pruebas siguen siendo obligatorios. Entregar un núcleo ejecutable y una frontera estable es la prioridad. No ampliar alcance a costa de incumplir el ADR ni de sacrificar consistencia. No declarar resultados que no se ejecutaron.
