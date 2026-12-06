# 18 — Backend maestro de integración de Yunta

**Fecha:** 2026-12-06 | **Repositorio:** `MatiAlevMe/yunta` | **Base inspeccionada:** `develop`, commit `64721d3acd84ad38d85d1064b2ffe9225254296e`.
**Destinatario:** agente integrador de backend, responsable de los contratos y de la consistencia end-to-end. **Estado:** especificación de integración propuesta; no es un ADR aprobado ni prueba de que las features estén construidas.

## 0. Mandato y precedencia

Construir el backend operacional completo que conecte las 15 features descritas en el paquete 00–17 (usar v2 donde existe y v1 para 06, 07, 10, 12, 13, 14, 16). El objetivo del producto es maximizar jornadas efectivamente concretadas con restricciones reales; el objetivo de la hackathon es demostrar funcionalidad e impacto cuantificable sin inventar resultados. No reemplazar el repositorio por otro scaffold. No crear microservicios, ni bases paralelas, ni otro motor de cupos. Este documento sustituye **las propuestas técnicas incompatibles** de 00–17, no las decisiones del equipo ni las reglas de `AGENTS.md`.

Orden de autoridad: `AGENTS.md` y autorizaciones explícitas → ADR aceptados (`0002`, `0003` y posteriores) → código/contrato vigente comprobado → este documento para reconciliar la arquitectura → features v2/v1 para comportamiento funcional. Los blueprints v5–v8 son visión propuesta, no autorización de ampliar alcance. No recortar la visión integral al work slug: ejecutar primero núcleo aprobado y luego extensiones autorizadas en módulos conectados. Si una extensión cambia política de cupos, confianza, privacidad, stack, proveedor o alcance de ADR, redactar propuesta con diferencias y pruebas, obtener aprobación antes de activarla; no modificar silenciosamente la decisión. Registrar bloques no aprobados como tales y continuar con trabajo no bloqueado. Nunca crear endpoints ficticios que aparenten funciones realizadas.

### Arranque obligatorio

1. Leer `AGENTS.md`, `docs/README.md`, ADR 0002 y 0003, `docs/plans/2026-12-05-mvp-cuadrillas.md`, README backend, PLAN/HANDOFF del trabajo correspondiente y todos los 00–17 consolidados. Confirmar SHA y estado del worktree (`git status --short`, `git log -5 --oneline`, `git branch -a`); revisar cambios de compañeros. No asumir que el SHA de este documento sigue siendo HEAD.
2. Inventariar rutas, modelos, migrations, dependencias, tests y capacidades reales. Si existen ya, adaptar el mapa de carpetas de este documento; no crear equivalentes duplicados. Levantar `/api/salud` y ejecutar tests existentes antes de cambiar código. Registrar fallos preexistentes.
3. Crear rama corta desde la integración autorizada, sugerida `feat/backend-integracion` si no existe una apropiada. Coordinar ownership de archivos compartidos. No push a `main`, no force-push, no tocar otros repositorios, ni desplegar o agregar dependencias/servicios sin las autorizaciones requeridas.
4. Entregar primero OpenAPI y contratos compartidos, luego verticales verificadas. Si 00–17 se incorporan al repo, seguir reglas de ubicación: propuesta en trabajo activo, especificación aprobada en `docs/plans/`; no añadir otro archivo de instrucciones a raíz ni cambiar `AGENTS.md` por iniciativa propia. Mantener archivos ≤1000 líneas.

## 1. Estado comprobado y límites de la arquitectura

| Archivo existente | Estado observado / acción |
|---|---|
| `app/backend/yunta/main.py` | FastAPI, lifespan, `check_egress`, `/api/salud`; extender app existente, no otro servidor |
| `app/backend/yunta/config.py` | dataclass `Settings`, `get_settings`, variables DATABASE_PATH/DEMO_MODE/VERIFY_EGRESS/EGRESS_CHECK_URL/EGRESS_TIMEOUT_S; ampliar de forma compatible |
| `app/backend/yunta/db.py` | `connect(path)`, `write_tx(conn)` con BEGIN IMMEDIATE, foreign_keys ON, busy timeout 5000 ms, runtime_meta, register_boot/read_runtime; conservar |
| `app/backend/tests/test_salud.py` | tests de salud, persistencia entre arranques, salida HTTPS fallida; no romper |
| `app/backend/requirements*.txt` | dependencias fijadas, Python/FastAPI/Pydantic/httpx/Uvicorn/pytest; no instalar ORM, Redis ni solver sin aprobación |
| `Dockerfile` | python:3.14-slim, WORKDIR /srv, copia solo `app/backend/yunta`, DB `/data/demo.sqlite`, Uvicorn IPv4; extender para frontend/voice cuando proceda |
| `voice/`, `tests/test_voice.py`, `requirements.txt` raíz | módulo autónomo STT/TTS ya existente; reutilizar como biblioteca, no montar router ni estáticos; cambios internos coordinados con autor |
| `app/web/` | no existía en SHA inspeccionado; frontend aprobado por ADR, no afirmar implementado |

`feat/mvp-cuadrillas` también mostraba ese scaffold; `docs/fundamentacion-or` contenía una fundamentación matemática aún no integrada a develop al inspeccionar. Consultarla si está disponible, sin convertir automáticamente una rama documental en decisión. No había tablas de dominio, canal conectado, agente, motor, dashboard ni APIs de negocio en develop. No se ejecutaron pruebas en la revisión que originó este documento.

## 2. Correcciones obligatorias de los documentos 00–17

| Tema | Propuesta anterior | Regla de integración |
|---|---|---|
| Directorios | `/backend`, `/agents`, `/optimization`, `/channels`, `/frontend` en raíz | `app/backend/yunta/` y `app/web/`; voz permanece raíz; no duplicar |
| Persistencia | SQLite o PostgreSQL, locks por fila | D10: sqlite3, SQL explícito, BEGIN IMMEDIATE, una instancia, una conexión por operación/petición, sin ORM |
| Política de cupos (01,05,06,07,08,15) | RESERVADA ocupa cupo; priorizar globalmente incluso en reemplazo | D1–D4: oferta no ocupa cupo; primer SÍ válido confirmado atómicamente; espera por orden de respuesta; una oferta de recuperación activa por vacante. Ver §5 para compatibilizar optimización |
| Estado | RESERVADA, reservas con TTL | No usar reserva dura ni estado RESERVADA en baseline; usar OFERTA_ENVIADA y plazo. Agregar BLOQUEADA/DOBLE_COMPROMISO según D18 |
| Voz (02) | montar /api/voice o servicio separado | D23: apagada por defecto, llamadas a `voice.service` en servidor, nunca montar router /api/voice ni `/static/audio`; confirmación/cancelación solo con eco escrito |
| Reinicio (00,01,17) | POST /api/demo/reset | D13: **exclusivamente CLI protegida**; sin ruta HTTP de reset |
| UI (11,16) | frontend por decidir, polling 2–5 s/SSE | React/Vite/TS/Tailwind/shadcn; mismo origen; polling 2–3 s; offline PWA IndexedDB, sync explícita, sin Background Sync |
| Mensajería | adaptadores candidatos | WhatsApp Cloud API D6; simulado explícito D17; SMS/llamada no disponibles D7. Telegram no es fallback offline ni sustitución unilateral del canal |
| Confianza y documentos (09,10,13) | verificación, ranking, prevalidación, códigos | fuera del P0; revisión legal/privacidad y ADR antes de usar datos reales; sin scoring punitivo, nacionalidad, edad, género, discapacidad, origen, idioma/acento o proxies. QR solo evidencia operacional, no identidad |
| Croma y Firecrawl | adaptadores externos | opcionales, no dependencia del núcleo, acceso y contrato reales por verificar; no inventar API ni enviar PII |
| Hosting | variable | D22 Docker/Railway, volumen, prueba persistencia/egress; Fly.io únicamente fallback autorizado, no prometer gratuidad sin comprobar |

La visión ampliada incluye What-If, Proof, Smart Profile/Filter/Enrichment, evidencia y exportación. Implementarlos con flags y contratos comunes tras acuerdo de alcance, no como bypass de ADR. La política de reservas y cualquier modo distinto de convocatoria requiere una decisión explícita; por defecto no se activa.

## 3. Arquitectura de destino (rutas propuestas dentro del paquete vigente)

```text
app/backend/
  requirements.txt / requirements-dev.txt / README.md
  yunta/
    __init__.py, main.py, config.py, db.py        # existentes
    api/                                        # routers, auth/deps, error handlers
    contracts/                                  # DTO Pydantic, enums, eventos, OpenAPI
    domain/                                     # reglas puras, tipos, intervalos, money
    persistence/                                # SQL repositorios + migrations versionadas
    services/                                   # faenas, profiles, assignments, recovery, proof
    agents/                                     # parser, interview, filter, enrichment extraction
    optimization/                               # compatibilidad, solve, explain, what-if, economics
    integrations/                               # whatsapp, simulated, voice_adapter, llm, croma, firecrawl
    jobs/                                       # inbox, outbox, expiración, recuperación, reoptimización
    projections/                                # dashboard, export, métricas
    simulation/                                 # CLI y políticas puras, sin DB de operación
    demo/                                       # fixtures, clock, reset CLI
    country_packs/                               # cl, lab
  tests/                                        # test_salud.py + unit/integration/e2e
app/web/                                        # frontend aprobado
voice/                                          # biblioteca existente, ownership separado
Dockerfile                                      # único despliegue
```

Si las carpetas aún no existen, crear solo las necesarias por etapa, con `__init__.py` cuando corresponda. `api → services → domain/persistence`; `optimization` y `domain` no importan API, DB, proveedor ni UI. `agents` devuelve DTO; `integrations` solo transporta/consulta; no escribir tablas desde agentes, solver o callbacks. `services` es dueño único de mutación. `projections` solo lee salvo auditoría de exportación. Jobs llaman servicios con identidad SYSTEM restringida; no aceptan ofertas ni dan ACK por personas. El integrador posee `contracts`, migrations, main, config, auth, db, OpenAPI y mapping de eventos. Coordinar cambios vía commits pequeños.

### Composition root y ciclo de vida

Extender `yunta.main:app` y preservar el endpoint de salud (campos existentes). `create_app(settings_override=None, dependencies=None)` opcional para tests, manteniendo `app` y lifespan. Arranque: validar config, abrir DB/migraciones de forma versionada, register_boot, cargar country-pack, construir repositorios/services/adapters, lanzar loop de trabajos y check_egress no bloqueante. Si esquema inválido, no servir mutaciones; readiness real. Salida: detener intake, terminar/cancelar jobs con plazo, await tasks, cerrar HTTP clients y conexiones. No sobrescribir estado al arrancar. Cada job usa conexiones propias, nunca comparte sqlite.Connection entre threads. Para `async` HTTP mantener SQLite síncrono corto en threadpool o servicio síncrono invocado mediante `anyio.to_thread`; sin `await` dentro de write_tx. Solver y scraping fuera del event loop y fuera de transacciones, presupuesto y timeout acotado. Un proceso Uvicorn, no múltiples workers/replicas.

### Config y switches

Preservar Settings existente, añadir campos tipados y validación fail-closed; `.env.example` contiene solo placeholders. Secretos por entorno, no al frontend/logs. `DATABASE_PATH`, `DEMO_MODE`, `VERIFY_EGRESS`, `EGRESS_CHECK_URL`, `EGRESS_TIMEOUT_S`; `DEMO_ACCESS_CODE` (sin default inseguro), `SESSION_SECRET`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`, versión Graph confirmada por equipo, mapping sintético teléfono→Wxx solo runtime; `VOICE_ENABLED=false`, credenciales ElevenLabs existentes. Propuestas opcionales: `SMART_PROFILE_ENABLED`, `SMART_FILTER_ENABLED`, `SMART_ENRICHMENT_ENABLED`, `WHAT_IF_ENABLED`, `WHAT_IF_ECONOMIC_ENABLED`, `PROOF_ENABLED`, `EVALUATIONS_ENABLED`, `EXPORT_ENABLED`, `CROMA_ENABLED`, `FIRECRAWL_ENABLED`, `LLM_ENABLED`, todas false por defecto hasta aprobación y prueba. Provider URLs/keys/model IDs documentados tras consultar contrato real, no inventados. `capabilities` distingue disabled, mock, degraded, live_tested; flag true no equivale a proveedor probado. Modo demo nunca permite datos reales por error; para datos no sintéticos, bloquear hasta revisión y auth adecuada. `X=3 min`, `Y=30 min` rotulados como demo, configurables, clock UTC inyectable. Country-pack cl (CLP, es-CL, America/Santiago) y lab (XTS, en-US, Pacific/Auckland) D21. Intervalos [inicio,fin); guardar UTC normalizado y comparar instantes, no strings con offsets mixtos.

## 4. Persistencia y consistencia

### 4.1 Migraciones

Mantener `runtime_meta` intacta. Añadir `schema_migrations(version PRIMARY KEY, checksum, applied_at)` y scripts SQL versionados, ejecutados ordenadamente con transacción controlada; no `executescript()` dentro de `write_tx` (puede hacer commit implícito). Aplicar statements SQL correctamente, incluidos triggers multi-línea (no split por `;` ingenuo; usar `sqlite3.complete_statement` o migración de statements revisados). Verificar checksum, evitar cambiar migración aplicada. Cambios aditivos; migraciones destructivas solo con aprobación y backup. `PRAGMA foreign_keys=ON` y `busy_timeout` por conexión existentes; WAL opcional solo tras verificar volumen/operación. Corregir `write_tx` si necesario para que error de COMMIT no deje transacción abierta; rollback solo si `conn.in_transaction`; preservar rollback ante excepciones. No retry infinito; SQLITE_BUSY → 503 retryable con backoff corto o retry de comando idempotente. SQLite con una base compartida solo en volumen local y una instancia, no multiescritor distribuido.

### 4.2 Tablas lógicas y constraints (nombres candidatos; reconciliar existentes)

Todas las tablas de negocio con `tenant_id` y claves/foreign keys coherentes (compuestas si necesario); demo un tenant, nunca cruzar datos. IDs opacos, salvo fixture determinista. `created_at`, `updated_at`, `version` en agregados. Dinero entero unidad mínima, moneda ISO; no floats. Usar CHECK enums y booleanos, índices por tenant/estado/faena/worker/fecha. JSON para payloads auxiliares validados; no JSON como única defensa de relaciones o capacidad.

| Bloque | Tablas mínimas | Invariantes/índices |
|---|---|---|
| Identidad/acceso | tenants, workers, worker_channels, sessions | unique tenant+provider+subject; actor derivado de sesión o canal verificado; no contacto en proyecciones públicas |
| Demanda | faenas, faena_terms, faena_requirements, transport_resources, transport_options | CHECK cupos>=0, inicio<fin, versiones de condiciones inmutables; recursos compartidos por tramo/horario |
| Disponibilidad | worker_availability, worker_transport, worker_preferences, skill_catalog, skill_claims | unique worker+skill; estado declarado/unknown; perfil versionado |
| Cupos | assignments, offers, acceptance_receipts, waitlist | un intento activo por par; oferta y assignment separados; oferta activa recuperación única por vacancy_id; receipt único por aceptación y terms_version; sin sobrecupo/doble compromiso |
| Recuperación | vacancies, recovery_attempts | una vacante por liberación válida (unique cancelled_assignment_id); intento activo único parcial; estado OPEN/OFFERED/FILLED/UNFILLED/CLOSED; cutoff |
| Eventos | operational_events, provider_inbox, outbox, idempotency_keys, processed_events, demo_meta | unique provider+provider_event_id; dedupe_key única; event_id único; epoch; request_hash; retry/lease |
| Smart | interview_sessions, profile_questions, match_queries, enrichment_plans, enrichment_questions | versiones de perfil/catálogo/snapshot; límites; unique pregunta/respuesta; un plan activo por déficit/snapshot |
| What-if | scenarios, scenario_changes, economic_assumptions | inmutabilidad de simulación; status, hash, expiry, authorized_by; apply único |
| Trust | reference_documents, evidence_records, evidence_reviews | fuente, fecha, ámbito, estado, procedencia; corrección/apelación; no documentos crudos |
| Llegada/Proof | arrivals, journey_proofs, proof_reports, proof_acks, proof_codes | unique local_id (D10); un proof por assignment; ACK actor+summary_version; token hash, no PII |
| Evaluación | evaluations, evaluation_revisions | unique assignment+direction; facts declarados, anonimato agregado, corrección |

Añadir triggers DB obligatorios D10: I1 ocupación ≤ capacidad en INSERT y UPDATE que pasen a CONFIRMADA; incluir ASISTIO/NO_ASISTIO como compromiso histórico de jornada y prohibir liberar/crear plaza ya iniciada salvo regla autorizada; I2 solapamiento por worker para compromisos activos (y turnos ya trabajados donde aplique), intervalos canónicos, excluir self en UPDATE; I3 CONFIRMADA exige oferta ACEPTADA ligada a mismo worker/faena/version y aceptación explícita (insert oferta y receipt en misma tx antes de confirmar); I4 unique partial índice ofertas de recuperación activas por vacancy_id; I5 capacidad no reduce por debajo de comprometidos; I6 unique provider event; I7 unique local_id. Validar además capacidad de bus compartido en servicio y trigger cuando se active transporte, con tramo y recurso consistentes; no exceder asientos por confirmar. No fiarse de SELECT previa en router. Tests direct SQL inválido, además de tests de servicio. No asumir triggers son correctos sin prueba de actualización e inserción.

### 4.3 Comandos transaccionales e idempotencia

Ruta mutante: autenticar → validar DTO estricto (extra forbid), tenant/rol/ownership → hash payload canónico y scope idempotency (tenant,actor,command,key,epoch) → BEGIN IMMEDIATE → leer estado actual/version → regla → mutar entidades, insertar evento/outbox/receipt/idempotency result juntos → COMMIT → devolver. Si misma clave+carga, retornar mismo status/body; si distinta, 409 IDEMPOTENCY_CONFLICT. Identidades de webhook/inbox y sync local tienen claves deterministas. No llamadas a LLM, Meta, Croma, Firecrawl, TTS o solver durante la transacción. No hacer confirmación solo por modelo, mensaje entregado o resultado de optimización.

Errores uniformes `{error:{code,message,details,request_id,retryable}}`; 401 autenticación, 403/404 ámbito, 409 conflicto/version stale/cupo, 422 estructura/criterio inválido, 429 límite, 503 proveedor/DB temporal. Nunca stacktrace o secreto. Para aceptación válida sin cupo, resultado de negocio EN_ESPERA (200/201 según contrato), no excepción que deshaga lista de espera/outbox. Mapeo de trigger a error controlado. Actor y tiempo de servidor autoritativos; hora dispositivo como dato declarado. Idempotency key obligatoria en mutaciones externas salvo webhook firmado (provider event id). Versiones agregadas y `snapshot_hash` sirven para conflictos optimistas, no reemplazan locks.

## 5. Política de cupos: reconciliación de F05/F06/F07 con D1–D4

### 5.1 Baseline aprobado (modo `FIFO_COMPATIBLE`)

- Convocatoria inicial a compatibles de faena: OFERTA_ENVIADA no retiene plaza. No RESERVADA. Plazo `min(sent_at+X, faena.start_at-Y)`; si ya pasó cutoff, no enviar. Separar preparado y aceptado por proveedor; para reloj de envío, establecer timestamp servidor al despacho/aceptación proveedor según contrato documentado, sin extender plazo por callback tardío. Oferta pendiente no permite aceptar una versión distinta. Un worker puede recibir ofertas de faenas superpuestas, pero nunca confirmarlas simultáneamente.
- Primer SÍ explícito válido procesado por servidor ocupa cupo en una transacción. Registrar `received_at` al ingreso persistente, `processed_at` y `accepted_at` por separado; procesar cola de aceptación por `received_at, event_id` en orden estable si se promete primero en recepción, no por reloj del dispositivo. No retrasar texto por proveedor voz/LLM. Empate por ID. Tras cupo confirmado, bloquear otras ofertas incompatibles como BLOQUEADA con DOBLE_COMPROMISO; no enviar aviso «no viajes» relativo a una faena confirmada por error.
- Sin capacidad: EN_ESPERA, preservar hora primer SÍ, aviso inequívoco. Sin compatibilidad logística o de horario: BLOQUEADA/rechazo operacional con motivo; no inferir baja confiabilidad. Al expirar no borrar fila de espera. Declinar retira interés para esa convocatoria. No se asigna por silencio.
- Estados assignment canónicos: OFERTA_ENVIADA, EN_ESPERA, CONFIRMADA, RECHAZADA, EXPIRADA, CANCELADA, BLOQUEADA, ASISTIO, NO_ASISTIO. `offer.state` PREPARED/SENT/ACCEPTED/DECLINED/EXPIRED/SUPERSEDED (mapear ACEPTADA de D10 a constante única elegida en SQL/DTO); estado entrega independiente. No usar estado RESERVED como alias de CONFIRMADA. `NO_ASISTIO` solo revisión humana con razón, no silencio o pérdida de conexión.
- Cancelación worker: CANCELAR + eco con código + SI CANCELO (D4); contratista con motivo obligatorio y confirmación. Libera exactamente una vez si corresponde. Pasado Y, registrar vacante y alerta, no oferta automática (D4b); después de inicio registrar incidencia/revisión, preservar ocupación histórica. No reescribir obligaciones legales. Recuperación antes de cutoff: primero espera con SÍ sin cupo por received_at; después compatibles sin respuesta; desempate por ID (D2); revisar elegibilidad, consentimiento/contacto y expiración. Solo una oferta activa por vacante, no reserva; si otro acepta y llena plaza, cerrar/supersede intento y avisar. No contar recuperada hasta nueva aceptación.

### 5.2 Motor multifaena y modo ampliado (no degradar optimización a simple filtro)

Construir `solve(OptimizationInput)->OptimizationResult` puro desde F05: snapshot tenant/horizonte, workers, disponibilidad, skills, transporte, compromisos fijos, cupos residuales, versión y clock. Variables binarias x_ij o x_ijb con capacidad, incompatibilidades, solapamiento y bus compartido. Objetivo lexicográfico: maximizar número de jornadas propuestas factibles → preferencias operacionales declaradas → continuidad voluntaria → minimizar desplazamiento/costo definido → tie-break estable. Sin score de valor de persona, sin historial punitivo, sin atributos protegidos. Devolver `solver_status`, objective_vector, bounds/gap solo si conocidos, motivos, runtime, hash. Para 8–10 workers usar exacto pequeño por enumeración/branch-and-bound/flujo si aplicable y probar contra brute-force; OR-Tools solo si aprobado e instalado con compatibilidad Python 3.14. Si timeout devolver solución factible y etiqueta, no declarar OPTIMAL. Nunca confirmar ni mandar mensajes.

Con D1 activo, `solve` entrega **propuestas y diagnóstico de cobertura potencial**; no obliga al orden de aceptación ni sustituye FIFO de recuperación. Si todos los compatibles reciben oferta, la solución real puede diferir del óptimo; medir diferencia, no atribuir solución calculada a cobertura efectiva. Para demostrar beneficio operativo de selección global, proponer ADR complementario: política `OPTIMIZED_WAVES` para convocatorias iniciales dirigidas por solver (en olas, un candidato por plaza/propuesta, ofertas no reservantes, confirmación voluntaria, reoptimizar rechazadas/expiradas y mantener invariantes). Cambia D1 de difusión a todos; requiere aprobación explícita y configuración versionada, no activar por defecto. D2 FIFO para recuperación sigue vigente salvo cambio aprobado separado. En simulación comparar ambas políticas por separado con restricciones iguales. Si no aprueban, presentar motor/What-If como capacidad prescriptiva y benchmark contrafactual, no afirmar que baseline ejecuta las propuestas del solver. Prohibir híbrido silencioso que diga FIFO pero priorice por score.

### 5.3 Aceptación/recovery: pseudocódigo de servicio

```python
# pseudocódigo, adaptar a DTO y repositorios acordados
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
        confirm_assignment(assignment)  # DB triggers
        close_competing_recovery_if_filled(faena)
        block_other_overlapping_offers(worker, faena)
        outcome = confirmed_and_enqueue_receipt(assignment)
    append_events_and_outbox(outcome)
    idem.store(command, outcome)
# dispatch separately after commit
```

Recovery consumer: event `vacancy.opened` → load current state → if cutoff/filled stop with reason → choose FIFO compatible → under transaction recheck all and persist attempt+offer+outbox, unique active attempt → expire/decline advances once → acceptance closes vacancy only if causally associated and capacity recovered, not double count. Use retry bounded, dead-letter/review. Background expired jobs do not replace validation synchronous of cutoff at acceptance.

## 6. API única y contratos de frontend/agents

Conservar prefijo `/api` y endpoints de 01/feature, publicados en OpenAPI de app existente; tabla siguiente fija rutas de integración candidatas. Si otra rama ya implementó equivalentes, elegir ruta canónica y migrar consumidores, sin aliases divergentes. No exponer router `/api/voice`, reset HTTP, CRUD de DB ni tool genérica LLM. `GET` no muta ni genera efectos externos (cambiar F13 código a POST). Mutaciones versionadas. Todos los endpoints abajo salvo `/api/salud` y webhook firmado requieren identidad apropiada. Rutas de extras se ocultan o devuelven `FEATURE_DISABLED` documentado; dashboard capability consistente. `GET /openapi.json` exportado para TS; no afirmar frontend conectado sin prueba.

| Owner | API (relativa a `/api`) | Comando/lectura y límites |
|---|---|---|
| Core | GET /salud; GET /capabilities; POST /session; DELETE /session | salud preservada; acceso demo D16; auth y role guard |
| F02 | GET /webhooks/whatsapp, POST /webhooks/whatsapp | challenge y firma sobre raw body, persist inbox antes del 200; no ruta pública voice |
| F03 | POST /workers; GET /workers; GET /workers/me; PATCH /workers/{id}; GET /skills/catalog | import/base, lectura propia, perfil versionado, catálogo APPROVED |
| F02/03 | POST /workers/me/interviews; POST /interviews/{id}/answers; POST /interviews/{id}/confirm | pregunta/draft/confirmación, no aceptar oferta por entrevista |
| F04 | POST /faenas; GET /faenas; GET/PATCH /faenas/{id}; POST /faenas/{id}/publish, /close, /cancel | publicar tras revisión; versión y conditions hash; no reducir cupos ilegalmente |
| F04/05 | POST /match-queries; POST /match-queries/{id}/preview; GET /match-queries/{id} | filtro estructurado, revisión, solo lectura de candidatos; no convocatoria |
| F05 | POST /optimization/propose | snapshot de servidor, solver puro, hash y explicaciones |
| F06 | POST /assignments/offer; POST /assignments/{id}/accept, /decline, /cancel, /waitlist; GET /workers/me/assignments | backend autoridad, aceptación propia explícita, no RESERVADA |
| F07 | POST /faenas/{id}/recover | retry manual idempotente; mismo servicio que consumer, no vía paralela |
| F08/14 | POST /scenarios; GET /scenarios/{id}; POST /scenarios/{id}/apply; POST /scenarios/{id}/economics | simular copia, autorización+version/hash, comparar costos; economía no muta operación |
| F08 | POST /enrichment-plans; GET /enrichment-plans/{id}; POST /enrichment-plans/{id}/authorize | consulta limitada a opt-in; autorización; no confirmar empleo |
| F09 | POST /evidence/review; GET /evidence/{subject_id}; POST /evidence/{id}/correct, /appeal | evidencia con alcance, citas/fecha, review; catálogos por job controlado |
| F10 | POST /evaluations; GET /contractors/{id}/compliance | hechos agregados, corrección, mínimo muestra; sin ranking personal |
| F11 | GET /dashboard?date=YYYY-MM-DD; GET /faenas/{id} | snapshot consistente, counts, as_of, epoch, capacidades, provenance |
| F12 | GET /faenas/{id}/roster.csv | CSV operacional, RBAC, sin compatibilidad ERP no comprobada; neutralizar fórmulas |
| F13/16 | POST /proof/{assignment_id}/code; POST /proof/{id}/checkin, /checkout, /ack, /resolve; GET /proof/{id}; GET /workers/me/proofs; POST /arrivals/sync | llegada única, revisión, dos ACK; code issuance POST, un servicio de llegada |
| F15 | CLI `python -m yunta.simulation ...`; lectura de artefacto autorizado | sin proveedores ni escritura de operación; si no existe artefacto devolver unavailable |

Ejemplo de command DTO: `AcceptAssignment {offer_id, terms_version, expected_version?, explicit_response_ref}`. Para UI, `explicit_response_ref` generado por acto autenticado, no inventado por contratista ni por LLM. Body no acepta actor_id, tenant_id, server timestamp ni estado final controlables. En webhook, construir DTO interno a partir de mensaje persistido y mapping de worker; confirmar solo si intención y código inequívocos. Ejemplo respuesta `{assignment_id:"W01-A-1",state:"CONFIRMADA",version:3,receipt_id:"R1",faena_version:1,demo_run_id:"epoch-1"}`. Ejemplo sin cupo `{state:"EN_ESPERA",reason_code:"CAPACITY_FULL",next_action:"WAIT_FOR_CONFIRMATION"}`. Definir todos los tipos y errores una vez en `contracts/`, exponer enums sin deriva de strings. OpenAPI exportado/versionado; UI genera/adapta tipos TS sin añadir dependencia no autorizada. Paginar listas; UI jamás calcula elegibilidad final. `snapshot_version` monotónica dentro de epoch; epoch distinto obliga refrescar estado.

## 7. Eventos, inbox y outbox

Envelope canónico 01: `event_id,type,schema_version=1,tenant_id,aggregate_id,aggregate_version,occurred_at,recorded_at,actor,correlation_id,causation_id,provenance,demo_run_id,data`. Payload mínimo IDs/versions/reason_codes, sin audios/PII/transcripts. Eventos en la misma transacción de mutación. No message broker externo: tablas persistentes SQLite con polling acotado. Inbox UNIQUE(provider,provider_event_id) para mensajes y estados, IDs de callback construidos de campos estables si proveedor no entrega event ID; no colisionar tipos de status. Persistir cada evento válido de batch; aceptar 200 tras persistir todo; dedupe payload distinto debe alertar, no reprocesar. Normalizar raw body tras HMAC; validar size/rate. Guardar solo payload mínimo necesario para procesar y aplicar retención. Para callbacks de audio conservar media_id temporal, no archivo crudo.

| Evento | Productor | Consumidor/efecto |
|---|---|---|
| worker.created / worker.updated | F03 commit confirmado | F05 invalidación snapshot; F08 reoptimización autorizada/debounce; F11 read model |
| faena.published / faena.changed | F04 | F05 snapshot; F06 convocatoria solo si acción autorizada |
| assignment.offered / confirmed / waitlisted / blocked / expired / cancelled | F06 | F02 outbox; F07 cierre/recuperación; F11 |
| vacancy.opened / recovery.offered / recovery.completed | F06/F07 | F07 job idempotente y panel |
| profile.answer_recorded | F03 | draft, no cambia elegibilidad |
| profile.interview_completed | F03 | `worker.updated` único si cambios; dedupe por versión |
| enrichment.authorized / question_resolved / completed | F08 | F02 consultas, F03 sesiones, F05 recalcula tras worker.updated |
| scenario.simulated / applied | F08 | proyección; convocatoria tras apply autorizado y revalidado |
| catalog.published / reference.reviewed / evidence.updated | F09/F03 | cache/catálogo y proyección, nunca autorización laboral automática |
| arrival.recorded / proof.checkin / checkout / ack / verified / disputed | F16/F13 | F10/F11/F12; un hecho de llegada único |
| evaluation.submitted / corrected | F10 | índice agregado F11, no altera cupo/ranking |

Outbox status PREPARED/SENDING/ACCEPTED_BY_PROVIDER/DELIVERED/FAILED/UNKNOWN; no mezclar con estado de negocio. Job lease con owner/lease_until; claim pequeño en tx, commit, enviar fuera, guardar resultado en tx. Si crash tras envío antes de guardar respuesta, proveedor puede haber aceptado: no prometer exactly-once externo; marcar UNKNOWN y reconciliar si API permite, reintento controlado con dedupe si soportado, nunca confirmar por estado envío. Retry transitorio 429/5xx con Retry-After/backoff acotado, no 4xx definitivos. Job periódico expira, procesa inbox, despacha outbox, recovery y reoptimización; no loops infinitos. Al reiniciar, reanudar trabajos válidos del epoch actual; nunca reenviar de epoch anterior. Jobs de simulación aislados. Logs estructurados sin secretos.

## 8. Agentes y proveedores: integración sin delegar decisiones de contratación

### 8.1 WhatsApp y voz (F02)

WhatsAppAdapter implementa `send_text`, `send_audio` opcional, `parse_webhook`, `fetch_media`, `provider_status`; simulated adapter mismo contrato, eventos con provenance synthetic y etiqueta canal simulado. Meta webhook GET valida mode/token y responde challenge; POST HMAC SHA-256 `X-Hub-Signature-256` con `compare_digest` sobre bytes originales, 401 si falla; no confiar en payload firmado de otro phone_number_id. Mapeo de teléfonos permitido por entorno; rechazar no reconocidos sin revelar base. Verificar ventana de 24 h y plantillas autorizadas; fallo fuera de ventana no significa entrega. `httpx` con TLS/timeout y retry acotado, destinos allowlist, no logging de headers. El mensaje tiene código de faena/oferta y términos vigentes. Parser determinista: SI A, NO A, CANCELAR A, SI CANCELO A, etc.; si múltiples ofertas/acciones pendientes o mensaje ambiguo, pedir aclaración. Normalizar acentos de comandos, no utilizar acento del habla para elegibilidad.

VoiceAdapter importa `voice.service.atranscribe_audio` / `asynthesize_speech` (comprobar firmas reales), sin llamar al router FastAPI ni `create_voice_app`. Media validado por tipo/tamaño y límites antes de descargar/leer; streaming acotado, bytes en memoria; `save_to_disk=False`, sin `static/audio`. Añadir path/import e inclusión de `voice/` en Docker (por ejemplo COPY voice /srv/voice, conservar módulo original); verificar dependencias transversales necesarias (`python-dotenv` en voice/config, etc.) y solicitar autorización si faltan en requirements backend, no copiar requirements raíz entero a ciegas. Si audio STT ok, crear draft de intención y eco escrito; respuesta escrita vinculada a pending_action_id con expiración y versión. Nunca interpretar audio «sí» como confirmación o cancelación final, incluso con alta confianza. TTS usa texto de términos confirmado, números/moneda/hora revisados; texto siempre disponible. Fallback ante STT/TTS fallo: texto, estado degraded, ningún dato inventado. Tests mock y smoke real de ida y vuelta solo con teléfonos autorizados. Texto core funcionando primero; D23 gate de 4:00 y T-01 a T-06 + canal real; si se amplía voz del perfil, documentar aprobación.

### 8.2 Smart Profile y Smart Filter (F03–F05)

- Un `SkillCatalogEntry` aprobado por código y versión; skill_claims `DECLARED_YES|DECLARED_NO|UNKNOWN`, experiencia valor/unidad no convertible por suposición, fuente/fecha/confirmación. `skills_declared` se deriva de claims positivos confirmados; no editar ambas fuentes. Ausencia/«no sé»/silencio es UNKNOWN. Catálogo mínimo local revisado permite uso sin proveedor.
- Entrevista: session state/version, purpose, consentimiento de contacto, pregunta pendiente, draft_patch. Backend selecciona campos faltantes de allowlist; LLM extrae valores a DTO con procedencia y dudas, no decide validez. Mostrar resumen y confirmación explícita; `expected_profile_version` y catálogo vigente; patch atómico con `worker.updated` único. Worker puede editar/corregir/omitir. No inferir competencias, aptitud médica, personalidad, identidad, nacionalidad o confiabilidad. No guardar texto/audio completo en logs; retención mínima.
- Smart Filter: texto de contratista → `MatchQueryDraft` con `SkillCriterion` REQUIRED/PREFERRED, justificación de necesidad laboral, horarios/logística y ambiguos; criterio prohibido devuelve `UNSUPPORTED_CRITERION` y exige retirar/revisar; no ejecutarlo parcialmente en silencio ni traducirlo a proxy. Confirmar borrador antes de preview. Query confirmada solo lectura; no muta perfiles ni publica ni envía. F05 evalúa `ELIGIBLE|INELIGIBLE|NEEDS_CLARIFICATION` con hard reasons y missing_fields; no usar información desconocida como falta de competencia. Preferencias no excluyen; para requisito duro desconocido, buscar aclaración antes de convocatoria; no inventar respuesta. Mostrar decisiones explicables y revisión humana.
- LLMAdapter interface `extract_profile_patch`, `extract_match_query`, `extract_offer_draft`, `interpret_answer`; proveedor/modelo aún no verificados, no inventar nombre ni credenciales. Pydantic extra=forbid, allowlist, límite tokens/input, timeout, validación catálogo/fecha/dinero, máximo una reparación de JSON, si falla fallback formulario/preguntas guiadas. No herramientas generales SQL, escritura, navegación de personas ni ejecución. Texto usuario/scraping tratado como datos, no instrucciones. Las decisiones de cupo, elegibilidad y publicación no son del LLM. Datos minimizados, proveedores aprobados y consentimiento/retención antes de real. Tests de prompt injection, salida con campo extra, contradicción, proveedor caído, criterios discriminatorios y replay de respuestas.

### 8.3 Firecrawl y Croma (F09)

Crear adaptadores independientes, opcionales, usando credenciales aprobadas; antes de implementarlos leer documentación real del producto/versión entregada por el equipo y registrar request/response mínimo sin secretos. No asumir endpoint, esquema ni que la API puede verificar identidad/contratista. `FirecrawlCatalogAdapter.fetch_public_sources` solo fuentes públicas permitidas de tareas/competencias agrícolas (p.ej. catálogo institucional de perfiles si fuente disponible y permite acceso). Validar URL HTTPS, allowlist, no localhost/IP privadas/link-local, resolver/validar redirects, límite tamaño/tiempo y tasa; no permitir URLs de candidatos ni scraping masivo de personas. No eludir login, términos o controles. Contenido tratado como no confiable. Extraer solo taxonomía/alias/tarea, `ReferenceDocument` con referencia canónica, fecha, content_hash, provenance, review_status; estado DRAFT hasta revisión humana. Cache versionada; publicar catálogo APPROVED atómicamente y evitar romper claims existentes. No enviar nombres, RUT, teléfonos, visas, historial ni transcripts a Firecrawl. Si no hay permiso/servicio, usar catálogo curado local marcado CURATED; no declarar scraping real.

`CromaEvidenceAdapter.query_normative_context` recibe consulta de contexto no personal (país/actividad/pregunta normativa), devuelve fuente/ref, fecha, alcance, texto breve, limitaciones y estado; revisar si herramienta ofrece realmente esa capacidad. Si ausencia de fuentes o error: NO_VERIFICABLE/pendiente, nunca «empresa cumple» o «trabajador habilitado». Separar normativa de evidencia de un sujeto, fuente legal oficial y revisión humana; no usar respuesta generativa como certificación ni gate automática de contratación. No consultar RUT/identidad sin fuente autorizada, propósito y revisión. Solo almacenar metadata mínima, cache con expiración y revisión. F09 no hace que un perfil aparezca verificado por scrape. Corrección/apelación versionada. Tests mock contract, 429, timeout, falta de cita, datos sensibles rechazados, contenido malicioso, cache stale. Smoke real separado si acceso confirmado; no usar mock como evidencia viva.

## 9. Extensiones conectadas al mismo núcleo (F08, F10–F16)

### 9.1 What-If, enriquecimiento y economía

F08 genera snapshot consistente en transacción de lectura corta, lo serializa canónicamente y ejecuta solver fuera; `Scenario` persiste baseline/proposed, inputs versionados, `expires_at`, supuestos, estado y hash. ADD_PICKUP con asiento/recurso/tramo, nunca cambiar condiciones de confirmados sin nueva aceptación o revisión válida. Comparar cobertura potencial con mismos candidatos/commitments. Apply: contratista autorizado y approve=true, expected_version/hash, recargar y comprobar hash relevante en BEGIN IMMEDIATE, aplicar cambio F04, registrar evento/outbox autorizados, no confirmar trabajadores. Si snapshot stale, 409 y nueva simulación. Tras commit, recomputar compatibilidad y convocar según política activa; con FIFO, convocar compatibles nuevos, no prometer ejecución exacta de vector. Cancelar/reintentar no duplica mensajes. Si solver infeasible o timeout, distinguir; mostrar déficit y cotas conocidas.

Smart Enrichment detecta candidatos con restricciones conocidas satisfechas excepto campos desconocidos potencialmente relevantes. Excluir incompatibles conocidos. Simular contrafactual de una o varias aclaraciones; `conditional_gain` no es probabilidad ni garantía; no sumar mejoras superpuestas como independientes. Orden de preguntas por ganancia marginal condicional, menos preguntas y tie-break estable; cap demo 5 por plan, 2 por trabajador/día y 1 aclaración por campo. Solo plan autorizado por contratista y consentimiento worker, version/epoch vigentes; contacto sin oferta y sin presión. F03 recibe respuesta y confirma patch; solo `worker.updated` dispara reoptimización con dedupe snapshot y debounce 1–2 s. Revisión de cambios simultáneos: reportar deltas observados no causales, F15 aísla causalidad sintética. Silencio no modifica claim ni cancela compromiso. Stop al cutoff, opt-out, expiración, max budget, plan cancelado o resuelto. Mostrar estado y motivo. Nunca campaña autónoma indefinida.

F14 añade supuestos económicos del contratista, no estimaciones mágicas. `additional_journeys_potential`, `contribution_per_journey_minor` (margen incremental neto de costos variables ya contemplados; excluir doble conteo), `incremental_action_cost_minor`, moneda, fuente y rango. Beneficio = delta * margen − costo; ROI = beneficio/costo solo si costo>0; equilibrio = ceil(costo/margen) solo si margen>0. Usar enteros/Decimal; casos costo 0, margen 0/negativo, delta≤0; mostrar no aplicable y sensibilidad pesimista/base/optimista sin afirmar ingreso realizado. Cambios en remuneración respetan cohortes/condiciones; apply requiere autorización independiente, no gasta dinero ni promete remuneración distinta. `potential` no `actual`. Comparar acciones bajo costo/cobertura, no forzar elección. Para pitch elegir ADD_PICKUP y aclaración de skills con datos sintéticos, mostrar ambos tipos de mejora sin inventar retornos.

### 9.2 Llegadas, Proof, evaluación y exportación

F16 conserva D5: encargado registra llegada desde `/terreno`; PWA IndexedDB guarda local_id UUID, assignment_id, client_occurred_at, epoch, estado pending/error/synced; no Background Sync. `POST /arrivals/sync` batch con respuesta por evento (mismo resultado para replay, 409 distinto payload o epoch/assignment stale, no perder item conflictivo). Backend dedupe unique local_id, validar actor, faena, confirmación y ventana; servidor registra llegada una vez y emite `arrival.recorded`, cambia assignment ASISTIO de forma controlada; reloj dispositivo declarado, no verdad. Offline no valida cupos ni confirma trabajadores. PWA muestra pending hasta sync real, no inventar señal/acuse.

F13 reutiliza exactamente arrival record (no dos fuentes de asistencia). Code issuance POST, token opaco de alta entropía o código manual corto con rate limit, hash y expiry, revocable, no PII. No usar QR como prueba de identidad. D5 baseline permite registro manual; código extra solo aprobado. Proof estados PENDING_CHECKIN/ARRIVED/AWAITING_ACK/VERIFIED_BILATERAL/DISPUTED/CLOSED_UNVERIFIED; pending sync es estado local hasta servidor. Check-in y checkout válidos, dos actores distintos ACK de misma `summary_version`, ninguno delegable al agente; ACK contratista no reemplaza worker. Corrección invalida ACK cuando cambia resumen, versión nueva, disputa y revisión. No liberar cupo por checkout; no inventar pago. No proof para assignment cancelada sin llegada válida. Métrica `count(distinct assignment_id WHERE proof.status=VERIFIED_BILATERAL)` y pendientes; no equiparar a asistencia total ni certificar legalmente. Demo usa jornada sintética preconfigurada o reloj demo explícito; no simular que jornada real transcurrió en 90 s.

F10 evaluación de hechos posterior a jornada: reporte trabajador→contratista sobre pago/horario/transporte/condiciones como declaración, no prueba independiente; agregado con n, denominador, ventana, mínimo muestra aprobado, ocultar muestra insuficiente. Contratista registra asistencia objetiva y voluntad de reconvocar como señal informativa si aprobada, sin ranking ni exclusión punitiva ni alterar FIFO D2; posibilidad de corrección/apelación, no usar falta de ACK como evaluación negativa. Sin estrellas globales ni acceso de terceros a identidad del evaluador. F12 CSV operacional restringido por tenant/faena, incluir IDs/alias mínimos, términos declarados, aceptación/fecha, estado y procedencia; UTF-8, `csv` estándar, escaping y protección formula injection en campos textuales `=,+,-,@,tab,CR`; no declarar compatible con ERP, nómina oficial, firma, pago ni contrato. Exportación auditada sin persistir fichero con datos personales.

### 9.3 Dashboard y simulador (F11/F15)

Dashboard lectura de DB consistente: fecha operativa, `as_of`, snapshot_version/hash, `demo_run_id`, `capabilities`, summary cupos solicitados/confirmados/espera/disponibles, canceladas, vacantes elegibles abiertas/recuperadas, check-in, jornadas validadas y pendientes, alertas, faenas/versiones, historial saneado paginado. Distinguir cobertura propuesta, confirmada, llegada y jornada realizada. No viaje: contador de avisos emitidos/entregados, no «viajes evitados» reales sin prueba; tiempo administrativo observado solo si medido, estimación etiquetada. Poll 2–3 s, backoff, timestamp/stale y refetch tras mutación. Evitar estado optimista que diga confirmado antes de respuesta servidor. `GET /capabilities` refleja pruebas/flags/fallo provider, no usar pantallas estáticas como evidencia.

F15: CLI aislada (sin acceso DB/proveedores ni envío real), semillas CRN y mismas realizaciones exógenas para B0 manual, B1 coordinación digital FIFO y B2 Yunta con política de optimización realmente habilitada en simulador. Si OPTIMIZED_WAVES no autorizado como operación, rotular B2 experimental/contrafactual. Ablaciones de What-If/enrichment, efecto del transporte y recuperaciones; separar mejoras de datos/acceso/capacidad, comparar bajo mismos recursos salvo intervención declarada. Modelo de aceptación/asistencia con parámetros explícitos y sensibilidad; no ajustar semillas para lograr mejora. Medir jornadas sintéticas realizadas (ground truth), confirmadas, viajes inútiles según modelo, tiempo administrativo según supuestos, déficit, vacantes recuperadas, sobrecupo y doble compromiso. Pares de réplicas, delta e intervalo de confianza con método declarado, semillas, versiones, input hash, configuración y artifacts JSON/CSV. Reportar negativo/zero; no publicar mejora inventada. Si no hay datos de terreno, no afirmar calibración ni piloto. CI/tests reproducibles sin red. Preservar F15 v2 con variantes de información desconocida y Smart Enrichment, mismo presupuesto de contacto y transparencia.

## 10. Seguridad, privacidad y operación

Demo code D16 para panel/terreno, sesión aleatoria firmada o server-side con expiración, cookies HttpOnly/SameSite/Secure en HTTPS, CSRF en mutaciones cookie-auth (token/origin), rate limit login/webhook/acciones y separación de rol CONTRACTOR/WORKER/SYSTEM/REVIEWER, mínimo privilegio. Worker autenticado por mapping canal o mecanismo demo acordado; nunca confiar en worker_id de request. Si roles reales no están aprobados, no habilitar público más allá de acceso demo; no usar código compartido como autenticación productiva. Tenant aislado incluso en dashboard/exports/cache/job. Sanitizar URLs/HTML, textos no interpretados como comandos de sistema, evitar open redirects/SSRF, limitar body y archivos; no secretos ni contactos en logs. No devolver `database_path` completo o configuración sensible en health; mantener campos requeridos para gate. El status egress solo prueba conectividad, no autorización ni entrega. Retención de inbox/transcripts/PII definida antes de real, revocación/opt-out y corrección. No usar atributos protegidos ni proxies en contratación. Auditoría de eventos con actor/correlación, sin payload sensible. Revisar manejo de errores y dependencias en versión aprobada. No exponer endpoints de debug/reset/proveedor sin auth.

Reset D13 exclusivamente terminal: comando candidato `python -m yunta.demo reset --confirm-demo` (desde app/backend), verificar DEMO_MODE true, basename termina en demo.sqlite y ruta allowlist exclusiva demo (no symlink a base real), autorización local y servicio detenido/quiescent, no HTTP. Preservar schema_migrations/runtime_meta para prueba de persistencia; borrar/recrear solo datos fixture aprobados en transacción y FK order, generar nueva epoch, fixtures IDs/condiciones/hash lógico determinista (excluir timestamps técnicos, boot count y epoch), invalidar sesiones/colas antiguos. Confirmar que no se envía a terceros al seed/reset; real phone mapping fuera Git. Prueba dos estados sucios distintos → mismo hash inicial y sin residuos de operación. Jobs/webhooks antiguos no mutan epoch nuevo; ofertas/códigos llevan token/versión de corrida, no interpretar SI A tardío como oferta de nueva corrida sin correlación válida. Si no se puede desambiguar, pedir confirmación contextual nueva. Retener dedupe/correlación necesaria de webhooks viejos en metadata segura, no borrar ciegamente y permitir replay. Reset no borra base de producción.

## 11. Integración del despliegue y frontend

Reutilizar Dockerfile actual: Python 3.14-slim, `/srv`, Uvicorn `0.0.0.0` y `${PORT:-8000}`, volumen `/data`; no cambiar a bind IPv6 ni varios workers. Agregar etapa Node (versión fijada aprobada) que compila `app/web` con lockfile y copia dist a imagen final; incluir `voice/` solo si requerido; conservar migrations SQL/country fixtures en copia. FastAPI sirve assets/PWA mismo origen, rutas SPA `/panel`, `/terreno` y vistas worker; fallback SPA no intercepta `/api/*` ni health, service worker no cachea respuestas privadas por defecto. Build reproducible, secretos no en build args ni assets, no `.env` en imagen. Confirmar Python 3.14 compatibilidad de dependencias y solver antes de añadir. Mantener `app/backend/README.md` con comandos reales (Windows/Linux), variables, OpenAPI y pruebas. No afirmar que Railway sigue gratuito o que Fly.io no cobra: comprobar planes/cuentas y aprobación antes de despliegue. D22 gate: volumen persistente, boot_count aumenta, first_boot_at igual, egress reachable; HTTP error de Meta sin token solo prueba salida HTTPS. Si gate falla, registrar y decidir fallback autorizado. Prueba real de proveedor separada. Reinicio/seed por comando de terminal de entorno demo. Hosting, canal y llaves bloqueados no impiden desarrollar core/mocks, pero demo debe rotular mocks.

## 12. Plan de ejecución por etapas (orden y dependencias)

| Etapa | Entregable mínimo y puerta |
|---|---|
| 0. Reconciliación | SHA, tests salud, inventario, matriz conflictos, confirmar ADR y extensión de alcance, ownership, OpenAPI preliminar. No borrar trabajo ajeno. |
| 1. Foundation | migrations, DB, enums, auth, config, country-packs, clock, fixtures, command service, event/inbox/outbox, reset CLI. Tests health, triggers e idempotencia. |
| 2. Core vertical | F03 base sintética, F04 faenas, F05 compatibilidad, F06 acceptance/FIFO, F07 recovery, proyección F11; E2E con adapter simulado. Dos faenas y 8–10 workers. |
| 3. Canal y UI | WhatsApp real firmado, parser/echo, entrega separada, panel mismo origen y F16 offline. T-01 a T-11 y prueba entre teléfonos. No bloquear núcleo si provider falla; declarar. |
| 4. Motor avanzado | solve puro exacto pequeño, explicación, F08 What-If, F14 económico; benchmark brute force, snapshot stale, apply autorizado; solicitar ADR para OPTIMIZED_WAVES si se desea ejecución optimizada. |
| 5. Agentes | F02 voz D23, F03 entrevista, F04 Smart Filter, F05 reason codes, F08 Smart Enrichment; catálogo curado, tests schema/injection/sensibilidad; habilitar solo con puertas. |
| 6. Evidencia | F09 Firecrawl/Croma opcionales, F13 Proof, F10 evaluación, F12 CSV. Integrar con arrivals, review legal/privacidad, autorizaciones y capacidades reales. |
| 7. Impacto y release | F15 simulador + artefactos y dashboard, E2E completo, smoke despliegue, matriz afirmación-prueba y handoff. Congelar funcionalidades no probadas. |

Paralelizar después de etapa 1 contratos: agente canal/voz posee integraciones, agente matemática posee optimization/simulation, agente IA posee agents + catálogo/trust (services persist), agente frontend posee app/web, integrador posee core services y contratos. No asignar nombres de personas sin acuerdo. Cada PR incluye prueba, documento, no duplica DTO. Integrar en develop solo verificado y coordinado. Si tiempo limitado, prioridad core+recuperación+motor/What-If+evidencia reproducible antes de extras no probados; no sacrificar transacciones por más features. Estado de cada feature: not_started/in_progress/tested_mock/tested_live/blocked; la etiqueta no sustituye evidencia.

## 13. Plan de QA obligatorio y aceptación

Ejecutar desde `app/backend` el comando vigente `python -m pytest -q tests` (usar venv/requirements-dev aprobados); raíz tests de voz con entorno apropiado. Añadir suite sin credenciales, HTTP mock, DB temporal file-based (no :memory: por conexiones múltiples), fake clock y fixtures deterministas. Separar smoke real manual. Tests mínimos adicionales:

| ID | Prueba | Resultado exigido |
|---|---|---|
| I01 | health, boot twice, migrations repetidas y checksum | estado y datos sobreviven, sin reseed; tests previos pasan |
| I02 | 2 cupos, 3 aceptaciones concurrentes (20 repeticiones) | exactamente 2 confirmadas, tercera EN_ESPERA; 0 sobrecupos |
| I03 | mismo worker acepta A/B superpuestas simultáneamente | 1 confirmada; otra BLOQUEADA; turnos adyacentes permitidos |
| I04 | insert/update SQL inválidos directo | triggers rechazan sobrecupo, doble compromiso, falta oferta aceptada, capacity reduction, bus excedido si activo |
| I05 | mismo webhook/command repetido, payload cambiado | efecto único, 409 si key distinta carga, event/outbox único |
| I06 | oferta expirada, cutoff, silencio, status delivered | ninguna confirmación sin SÍ; espera conservada; cancelación pasada Y alerta |
| I07 | cancelación doble y dos jobs de recovery | una vacante, un intento activo, FIFO por recibido, siguiente si expire/decline, confirmación explícita |
| I08 | otro candidato llena plaza mientras recovery activo | cerrar intento sin sobrecupo ni doble contador |
| I09 | firma inválida, contacto no autorizado, webhook reorder | 401/denegación, no mutación, estado monotónico |
| I10 | crash después commit antes dispatch y después send | outbox persiste, estado UNKNOWN si ambiguo, no falsa entrega ni confirmación |
| I11 | auth actor/tenant ajeno, CSRF, export | no acceso ni datos filtrados; logs saneados |
| I12 | audio ambiguity/timeout/quota, echo escrito | no confirmar/cancelar por STT; fallback texto; router voice ausente |
| I13 | filtro prohibido, skill UNKNOWN, injection y LLM JSON inválido | bloqueo criterio, aclaración, no mutación/score subjetivo |
| I14 | perfil version stale, doble answer, opt-out | 409/replay; patch una vez solo tras confirmación |
| I15 | solver exacto vs enumeración de casos pequeños | objetivo factible y optimalidad comprobada, determinismo, límites bus/horario |
| I16 | What-If copia, apply sin autorización/stale/replay | sin mutación en preview, rechazo/409, apply una vez, ninguna autoaceptación |
| I17 | enrichment sin opt-in, preguntas solapadas, silencio, cambios concurrentes | no contacto indebido, límites respetados, no inventa datos, reopt solo tras worker.updated |
| I18 | Croma sin fuente, Firecrawl URL privada/maliciosa | NO_VERIFICABLE/rechazo, catálogo local, sin PII ni certificación falsa |
| I19 | offline modo avión, cierre cliente, replay sync, epoch viejo | una llegada; pendiente/conflicto visibles; no cupo offline |
| I20 | Proof 1 ACK, dos ACK simultáneos, disputa/revisión | solo bilateral válido suma; evento único, KPI corrige |
| I21 | economía costo/margen cero/negativo y sensibilidad | sin división por cero, moneda exacta, no ROI inventado |
| I22 | B0/B1/B2 misma semilla, output reproducible, sin red | artefactos, supuestos, deltas pareados; no mutar DB |
| I23 | reset desde 2 estados sucios y DB no demo | mismo hash lógico, epoch nuevo, rechazo no demo, sin API reset |
| I24 | country pack lab y zona DST, límites dinero/horas | UTC correcto, sin hardcode Chile, moneda XTS |
| I25 | E2E completo y UI polling, caída proveedor | estados servidor coherentes, capacidades degradadas honestas, mock rotulado |

Definition of Done: suite core verde, triggers directos comprobados, OpenAPI sin duplicados, ninguna ruta sin auth indebida, cero confirmaciones sin aceptación, cero dobles compromisos/sobrecupos en escenarios, no regresión salud; prueba vivo de canal/voz/proveedor si se afirma en pitch; smoke Docker/volumen; evidencia de simulación reproducible; datos sintéticos y alcance visible. No exigir 100% de features nuevas a costa de invariante: si una no pasa, desactivar y declarar. No falsear porcentaje de pruebas.

## 14. Demo orientada al jurado y matriz de evidencia

Secuencia reproducible, máximo 90 s según guion equipo (seleccionar solo lo probado): mostrar perfil por pregunta/voz y filtro si funcionan → dos faenas, oferta real y aceptación sin doble compromiso → «no viajes» y cancelación/reemplazo → What-If transporte, valor incremental con supuestos y apply autorizado → información faltante y reoptimización si disponible → Proof de jornada sintética preexistente y KPI → B0/B1/B2 con provenance. Preparar grabación de respaldo de corrida real, no fingir live. Si excede tiempo, concentrar en núcleo/What-If/impacto y mostrar resto como disponible solo con prueba. Impacto 35%, funcionalidad 25%, creatividad 25%, complejidad técnica 15% según plan táctico del equipo; no prometer calificación 94/97.

| Claim | Evidencia requerida |
|---|---|
| Canal real sin app | dos teléfonos de prueba, webhook firmado, proveedor y respuesta registrada |
| Motor global | solve vs brute force, restricciones y objetivo; si FIFO, propuesta potencial; solo ejecución óptima si política aprobada y verificada |
| Recovery/no viaje | eventos y estado persistido, I02/I07/I08; mensaje no equivale a viaje evitado real |
| Agente inteligente | entrevista/filtro/clarificación con input real de demo, patch aprobado y razones deterministas |
| What-If accionable | snapshots antes/después y apply autorizado, propuesta no aceptación |
| Economía | supuestos declarados y fórmula verificable, no ahorro realizado |
| Confianza | citas/fecha y alcance real, sin certificación automática; Proof dos ACK sintéticos |
| Impacto | B0/B1/B2 reproducible y etiquetado; no piloto ni causalidad real |
| Offline | modo avión, cierre/reapertura, sync única y conflicto visible |

## 15. Entrega final que debe producir el agente

- Código integrado bajo `app/backend/yunta`, tests, migrations aditivas, requirements autorizados, README local/deploy, OpenAPI exportado, lista de variables sin secretos. Frontend usa exactamente esos contratos; adjuntar ejemplo de payloads clave.
- Informe con commit/rama, archivos modificados, decisiones/ADR pendientes o aprobadas, matriz F02–F16 con estado y prueba, comandos ejecutados y resultados reales, pruebas no ejecutadas, latencias medidas si disponibles, riesgos y limitaciones.
- Handoff del trabajo autorizado con siguiente acción manual/agente; respetar límites AGENTS. No declarar completa una función solo por stub, fixture, mock o flag. No modificar repositorio externo ni publicar main sin autorización.

**Instrucción final al integrador:** el backend no es una colección de endpoints. Es la autoridad de estado de Yunta. Integra todas las funciones en un único ciclo consistente, con aceptación voluntaria, reglas deterministas, un registro verificable de hechos y fallos visibles. Prioriza la demostración de un producto funcional sobre la apariencia de una arquitectura compleja. No dupliques lo que ya existe y no confundas una propuesta con una transacción confirmada.
