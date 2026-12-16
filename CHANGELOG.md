# Changelog

## Publicado en `develop` — 2026-12-15 · Sincronización documental post-MVP

- `AGENTS.md`, `SECURITY.md` y `CONTRIBUTING.md` describen el stack, la superficie de seguridad y las
  puertas de integración vigentes.
- `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md` y `docs/README.md` separan arquitectura estable, trabajo
  futuro y slugs activos, sin duplicar conteos ni estados puntuales.
- `BACKLOG.md` reconcilia IDs duplicados y estados con evidencia; B-153 y B-154 conservan Proof y C15.
- Los handoffs de `backend-final-release` y `frontend-inicial` reflejan la integración en `develop`;
  la validación desplegada, `smart_profile.v4` y la persistencia entre redespliegues siguen abiertas.
- No se modificó código, ADR, especificaciones aprobadas ni `docs/archive/`.
- `main` no se modificó en esta sesión; la promoción queda para otra decisión.
- `gitleaks dir`: 3 hallazgos de `generic-api-key` en fixtures de pruebas y placeholders `<secreto>`
  de un documento archivado; no son credenciales reales y no se alteró su contenido.

## Publicado en `develop` — 2026-12-06 · Cierre del backend final y web V4

- Backend final integrado en `develop` (`3de3002`): transporte en faenas, Proof QR/OTP, dashboard
  transaccional, outbox y migraciones 012 y 013.
- Web V4 integrada en `develop` (`6d565b1`): design system, navegación por rol y pantallas conectadas
  al backend real, con E2E local.
- `main` recibió el squash del PR #11 (`08ed3d5`) con el árbol de código de `develop`; el delta
  posterior es documental.
- Deuda residual: B-135/B-136, B-153/B-154, validación de la revisión desplegada y ratificación del
  ADR 0007 (B-137).

## Publicado en `develop` — 2026-12-06 · Cierre del MVP de cuadrillas

- `mvp-cuadrillas` cerrado en su mínimo crítico y archivado en `docs/archive/mvp-cuadrillas/`.
- Evidencia confirmada: canal real de ida y vuelta con dos teléfonos; demo de 90 s y pitch de 1:30
  ensayados con grabación de respaldo; reset y persistencia verificados en local/Docker.
- Deuda aceptada y trasladada a `BACKLOG.md`: B-150 (T-01..T-11 y matriz), B-151 (comparación
  tradicional vs Yunta) y B-152 (comprensión con contratista y trabajador). B-135/B-136 siguen abiertas.
- El código, la demo y el despliegue viven en `develop`; `main` no se tocó.

## Candidato local pendiente de publicación

- Gestión HTTP de transporte en faenas nuevas con términos versionados, revalidación y recuperación F07.
- QR/OTP de un uso para Proof, dashboard transaccional, control de concurrencia del outbox y alcance por tenant.
- Solución inicial factible para F05 dentro del presupuesto existente y benchmark sintético reproducible.
- Guía de integración y estado de verificación. [Candidato de cierre del backend](docs/BACKEND_FINAL_RELEASE.md)

## Publicado en `develop` — 2026-12-06 · Cierre del Pasaporte Inteligente y archivo de slugs

- Validación live del Pasaporte Inteligente con Mistral real en Railway (`088a27e`): **61/61 casos**,
  F1 de actividades **1.00**, 0 alucinaciones, 0 accesos cross-tenant, persistencia **100%** y Playwright
  Chromium **9/9**. Costo medido de la campaña: **US$0.28** (tope US$5); 11 migraciones aplicadas.
- Correcciones: tarifas verificadas de Mistral Small 4, preferencias de jornada, reintento ante
  truncamiento, normalización de horas, negaciones, correcciones vs contradicciones, disponibilidad sin
  horas inventadas, alias de cultivo/lugar y guardia de inyección.
- Contratos y arnés reproducibles: `app/backend/tools/live_eval/` (61 casos es/ht) y
  `app/web/scripts/e2e-passport-live.cjs`.
- Slugs cerrados y archivados en `docs/archive/`: `release-passport-llm`, `croma-live-validation`,
  `release-core-or`, `agentes-dev` y `release-ui-qa`. Solo queda activo `mvp-cuadrillas`.
- Deuda trasladada a `BACKLOG.md`: B-138 cerrado; B-139..B-149 cubren web/contratos, Agente 3,
  disponibilidad semanal negativa, delegación, DEF-01..05, créditos Croma y tiempos de traslado.
- Verificación: **300+ pruebas backend**, **77 optimización + 29 subtests**, typecheck/build web, Docker
  y Playwright aprobados. `main` no se tocó.

## Publicado en `develop` — 2026-12-06 · Confianza, verificación, Yunta Proof y evaluación bilateral

- Evidencia tipada (identidad, habilitación laboral, documental, competencia, historial operacional,
  evaluación bilateral, normativa y registro autorizado) con fuente, alcance, fecha, vigencia,
  procedencia, responsable, limitaciones e historial; flujo solicitud→revisión→corrección→apelación→
  revocación versionado. Identidad en revisión manual con `ACREDITACION_EXTERNA_PENDIENTE`.
- Alertas de vencimiento 30/14/7 días deduplicadas por evidencia/versión/umbral; no cancelan cupos.
- Yunta Proof: código opaco con hash, expiración, replay idempotente vs conflicto por payload distinto,
  check-in/check-out, ACK bilateral de la misma versión, disputa, corrección/resolución, historial
  inmutable e invalidación de ACK por cambio material. Sin Proof para asignaciones no confirmadas.
- Evaluación bilateral en ambas direcciones tras cierre Proof; rectificación, retiro, apelación,
  resolución, versionado y agregados con denominador verificable. Integra propuestas del agente como
  borrador confirmado; sin ranking ni puntaje individual.
- Sincronización offline backend (`POST /api/sync/proof-events`) con idempotencia, orden causal,
  conflictos, validación de reloj y aislamiento; el servidor conserva la autoridad.
- Migración aditiva `011_trust_proof_offline.sql`. Contratos para frontend en `CONTRATOS.md` del slug.
- Verificación: **298 pruebas backend**, **77 optimización / 29 subtests**, OpenAPI con 100 operation IDs
  únicos y `reset`/`smoke`/`inspect` OK con 9 migraciones (última 11).
- Bloqueos no simulados: acreditación externa de identidad, Croma live y revisión legal (`B-123`).

## Publicado en `develop` — 2026-12-06 · QA de integración del Pasaporte

- Eliminadas ventanas `WEEKLY` materializadas como fuente de verdad; el snapshot renueva reglas activas
  y excluye materializaciones obsoletas.
- `allows_contact` consume consentimiento real (`workers.opt_in` o opt-in explícito de espera); se
  aplican remuneración mínima, transporte, zona, traslado máximo y continuidad en elegibilidad.
- Retirado el asistente conversacional de `WorkerView`; la entrevista queda en WhatsApp y la web conserva
  edición estructurada, rectificación, disputa y retiro de evaluaciones.
- Verificación: **158 pruebas backend**, **65 optimización / 29 subtests**, `npm run typecheck` y `npm run build` OK.
- Bloqueos no simulados: Mistral/WhatsApp live, Playwright independiente y Docker requieren credenciales,
  servidor y herramientas autorizadas.

## Publicado en `develop` â€” 2026-12-06 Â· Pasaporte Laboral y cierre de integraciÃ³n

### Estado y verificaciÃ³n

- Pasaporte Laboral accesible desde WORKER y consulta restringida desde CONTRACTOR.
- Proof aislado por tenant, rol y participaciÃ³n; evaluaciones condicionadas a cierre Proof.
- Disponibilidad `WEEKLY` renovada al construir snapshots; excepciones y eliminaciÃ³n aplicadas.
- Shares con expiraciÃ³n, revocaciÃ³n y aislamiento por tenant; agentes Mistral estructurados y fail-closed.
- Backend **148 passed**; optimizaciÃ³n **65 passed, 29 subtests**; `npm run typecheck` y `npm run build` OK.
- No se declara smoke live Mistral/WhatsApp, Playwright independiente ni Docker sin credenciales/herramientas autorizadas.

Registra cambios publicados o pendientes de publicación. No es un tablero de trabajo: el estado vive
en los handoffs de los slugs activos y lo histórico en este archivo.

## Publicado en `develop` — 2026-12-06 · verificación del núcleo y cierre de slugs

### Fixed

- Arranque en Docker: el cargador de `.env` ya no asume la profundidad del paquete. Con el paquete en
  `/srv/yunta`, el acceso a `parents[3]` lanzaba `IndexError` y el servicio respondía `502`.
- `GET /api/demo/faenas` y su detalle acotan asignaciones y lista de espera al trabajador autenticado,
  conservando los agregados de la faena.
- Proof y evaluaciones exigen tenant y participación efectiva; el ACK del trabajador solo lo registra
  una sesión de trabajador.
- `X-Demo-Access` deja de autenticar cuando `DEMO_MODE=false` (ADR 0006 D5).
- Una oferta de recuperación vencida, bloqueada o declinada libera la vacante y conserva a la persona en
  la espera (`EN_ESPERA`, o `RETIRADA` si declina), según ADR 0003 D3.

### Changed

- `ROADMAP.md` deja de describir progreso: conserva fases y criterios, y exige ADR para cerrar una fase
  sin su criterio.
- `app/backend/README.md`, `.env.example` y `.gitignore` reconciliados con el código; comando único de
  pruebas documentado.
- `docs/guides/demo.md` documenta la URL pública, sus límites y el reinicio por CLI.
- `ADR 0008` registra la voz habilitada en el entorno de demo y precisa el alcance de D23.

### Moved

- `acceso-demo`, `competitive-release-90`, `verificacion-core` y `worker-intelligence-passport` pasan de
  `docs/work/` a `docs/archive/`, cerrados el 2026-12-06. La deuda residual queda en `BACKLOG.md`:
  B-132 pendiente; B-136, B-137 y B-138 nuevos.

### Verification

- `pytest -q app/backend/tests optimization/tests tests/test_voice.py -k "not live"`: **224 pasan**,
  6 deseleccionadas, 29 subtests, desde un entorno recién creado con `requirements.txt` de la raíz.
- Despliegue: `/`, `/api/salud` y `/api/ready` en 200; 8 migraciones; `auth_demo: OK`.


## Publicado en `develop` — 2026-12-06 · cierre de T0, archivo de slugs y ADR 0007

### Changed

- `docs/work/mvp-cuadrillas/HANDOFF.md` declara T0 cerrada con vacíos explícitos, actualiza el estado de
  la demo, el canal delegado y los criterios de aceptación.
- `docs/work/mvp-cuadrillas/PLAN.md` registra T0 y ADR 0007 como cerrados.
- `docs/decisions/0007-extensiones-operacionales-por-bandera.md` pasa de propuesta a aceptada; todas las
  banderas siguen en `false` y ninguna extensión se activa.
- `docs/README.md` retira los cuatro slugs cerrados del índice activo y conserva solo
  `mvp-cuadrillas`; la deuda residual queda en `BACKLOG.md`.
- `BACKLOG.md` agrega B-136 para dejar la demo pública limpia, conserva B-129–B-135 de
  `origin/develop` y actualiza B-119/B-122/B-123 al ADR 0007 aceptado.
- Se integra `origin/develop` (30 commits) conservando ADR 0008, las correcciones de
  `verificacion-core` y las 8 migraciones; `verificacion-core` y `worker-intelligence-passport` se
  archivan en este mismo cierre.

### Archived

- `docs/work/acceso-demo/` → `docs/archive/acceso-demo/`.
- `docs/work/competitive-release-90/` → `docs/archive/competitive-release-90/`.
- `docs/work/verificacion-core/` → `docs/archive/verificacion-core/`.
- `docs/work/worker-intelligence-passport/` → `docs/archive/worker-intelligence-passport/`.

### Verification

- Cambio documental: no se ejecutaron pruebas de código en esta sesión.
- Los números de suite citados provienen del CHANGELOG de Twilio (148 backend + 65 optimization + 6 voice).
- La verificación de las correcciones de código está en la sección anterior: 224 pruebas en verde.

## Pendiente de publicación — 2026-12-06 · Twilio Sandbox, botones WhatsApp es/ht y WorkerView bilingüe

### Added

- `app/backend/yunta/integrations/twilio_whatsapp.py`: `TwilioWhatsAppAdapter` (`ChannelPort`),
  validación `X-Twilio-Signature` (HMAC-SHA1 en Base64), parseo de texto, botones, notas de voz y
  `MessageStatus`, descarga en memoria con redirects seguros sin filtrar Basic Auth, y envío por
  Twilio REST API.
- `POST /api/webhooks/twilio` en `webhook_router.py`: recepción form-urlencoded detrás de proxy
  HTTPS (`X-Forwarded-Proto`/`X-Forwarded-Host`), deduplicación I6 y ejecución completa contra Core +
  Voz `es` ↔ `ht` (D23).
- `app/backend/yunta/integrations/translation.py`: botones interactivos bilingües `es`/`ht` (`<= 20`
  caracteres) para ofertas, eco escrito de notas de voz y confirmación de cancelación D4.
- Auto-despacho en segundo plano (`BackgroundTasks`) al convocar y recuperar vacantes cuando
  `WHATSAPP_AUTO_DISPATCH=true`, más asignación automática de transporte disponible (`_pick_available_transport`).
- `app/web/src/views/WorkerView.tsx`: soporte bilingüe completo **`Español (es)` ↔ `Kreyòl Ayisyen (ht)`**
  con selector manual y detección automática por perfil.
- `app/web/src/views/ContractorView.tsx`: botón «Despachar WhatsApp» conectado a `/api/jobs/dispatch` y
  etiqueta legible para `twilio_whatsapp`.
- `app/backend/tests/test_whatsapp_live_ux.py` y `test_twilio_whatsapp.py`: 6 pruebas E2E nuevas.
- `docs/guides/whatsapp-prueba-en-vivo.md`: guía paso a paso para Twilio Sandbox y Meta Cloud API.

### Verification

- `pytest -q app/backend/tests`: **148 pasan**, 0 fallos.
- `pytest -q tests/test_voice.py -k "not live"`: **6 pasan**, 1 deseleccionada.
- `pytest -q optimization/tests`: **65 pasan**, 29 subtests pasan.
- `npm run typecheck`, `npm run build` (`mock`) y `VITE_API_MODE=http npm run build`: exit 0.

## Pendiente de publicación — 2026-12-06 · login demo: rate limiting y recuperación demostrable

### Added

- `app/backend/yunta/auth/rate_limit.py`: limitador de intentos de login en memoria por
  IP+usuario y por IP, con ventana deslizante y limpieza al autenticar correctamente. Reemplaza el
  limitador inline que traía `competitive-release-90`; `LOGIN_RATE_LIMIT_MAX` se conserva como alias
  legado de `LOGIN_RATE_LIMIT_MAX_FAILURES`.
- `POST /api/auth/login` responde `429 RATE_LIMITED` con `Retry-After` y
  `details.retry_after_seconds`; se configura con `LOGIN_RATE_LIMIT_MAX_FAILURES`,
  `LOGIN_RATE_LIMIT_WINDOW_SECONDS`, `LOGIN_RATE_LIMIT_IP_MAX_FAILURES` y `TRUST_PROXY_HEADERS`.
- `app/backend/tests/test_auth_rate_limit.py`: fuerza bruta por usuario, aislamiento entre
  identidades, limpieza tras login válido, límite por IP y manejo de `X-Forwarded-For`.
- Dos usuarios demo nuevos, `trabajador3` (W02) y `trabajador4` (W04), para que la recuperación
  (3 confirmados → W04 en espera → cancelación → oferta → aceptación) se pueda demostrar con la UI.
- Botón «Actualizar estado» en la vista del trabajador para refrescar ofertas sin recargar.
- `app/web/scripts/e2e-demo.cjs` y `npm run e2e:demo` (Playwright como devDependency): recorrido
  reproducible por la UI con credenciales solo desde el entorno y artefactos ignorados por Git.

### Fixed

- Un asset ausente bajo `/assets/*` devuelve `404`; antes el fallback de SPA devolvía `index.html`
  con `200`.
- El panel muestra el canal real de la oferta y del evento (`channel_mode` del servidor) en lugar de
  rotular siempre «canal simulado».

### Changed

- ADR 0006, `app/backend/README.md`, `.env.example`, la guía de demo, la guía de integración y el
  handoff de `acceso-demo` documentan los seis usuarios, el límite de login y sus límites.
- `tests/test_auth.py` verifica que los seis usuarios inician sesión y que una base con cuatro
  usuarios gana W02/W04 sin borrar faenas ni trabajadores.
- `tests/test_web_static.py` cubre el 404 de assets ausentes.

### Verification

- `pytest -q app/backend/tests`: **142 pasan** (Python 3.14.6).
- `pytest -q optimization/tests`: **65 pasan**, 29 subtests passed.
- `pytest -q --ignore=tests/test_voice.py` desde la raíz: **207 pasan**, 29 subtests passed.
- `npm run typecheck`, `VITE_API_MODE=http npm run build`: exit 0.
- `docker build --build-arg VITE_API_MODE=http`: exit 0; contenedor con volumen `/data` sirve `/` y
  `/api/salud` 200, `/assets/no-existe.js` 404 y `/api/demo/reset` 404.
- `npm run e2e:demo` contra el contenedor (`BASE_URL=http://127.0.0.1:8792`): **15 pasos OK**.
- Repetibilidad: dos corridas E2E desde bases sucias distintas; `reset` converge al hash
  `104b22b4…` y ambas terminan OK (16 s y 14 s de automatización).
- E2E de 15 pasos contra el contenedor Docker del merge (`competitive-release-90` + hardening):
  OK, con 7 migraciones.
- Playwright local con Chrome y la build HTTP servida por Uvicorn (`npm run e2e:demo`): **15 pasos
  OK** (login, dos faenas, cuatro ofertas, tres confirmaciones, W04 en espera, cancelación con motivo,
  recuperación, aceptación de W04, offline con IndexedDB y recarga, sincronización única, revisor y
  `429`).
- Smoke del deploy público: `/` 200 con formulario, `/api/salud` y `/api/ready` 200,
  `/api/auth/me` y `/api/demo/dashboard` 401, `/api/demo/reset` y `/api/voice/health` 404.
- **Pendiente manual:** cargar `DEMO_PASSWORD_TRABAJADOR3/4`, redesplegar `develop` y reiniciar la
  base del deploy antes de la demo; el build público actual aún no incluye este cambio.

## Pendiente de publicación — 2026-12-06 · correcciones HTTP demo-e2e

### Fixed

- `app/web/src/api/client.ts`: `cancelAssignment` selecciona el código de contratista (`contractor`)
  cuando `actor_role === 'CONTRACTOR'`, evitando `403`/`401` al cancelar desde `ContractorView`.
- `app/web/src/views/WorkerView.tsx`: opción explícita `opt_in_waitlist` (con aviso `NO VIAJES`) en
  el diálogo de aceptación para permitir pasar a `EN_ESPERA` cuando la faena está completa.
- `app/backend/yunta/api/demo_routes.py`: `/api/demo/capabilities` reporta `offline_arrivals` como
  `LIVE_UNVERIFIED` (`sqlite-sync-http`) en lugar de `MOCK`.
- `app/backend/yunta/api/routes.py`: `POST /api/arrivals/sync` devuelve el `demo_run_id` real del
  servidor (`demo_meta`) y evita exponer estado/versión de asignaciones de otro tenant o trabajador.
- `app/web/src/views/FieldOfflineView.tsx`: mensaje explícito cuando aún no hay cupos confirmados.

### Added

- `app/backend/tests/test_demo_e2e_http.py`: pruebas complementarias de cancelación por rol,
  aislamiento multi-tenant en `/api/arrivals/sync`, capacidades, OpenAPI y guardas D13/D23 con SPA.

### Verification

- `pytest -q app/backend/tests`: **111 pasan**; `tests/test_voice.py -k "not live"`: **6 pasan**;
  `optimization/tests`: **52 pasan** (29 subtests).
- `npm run typecheck`, `npm run build` (`mock`) y `VITE_API_MODE=http npm run build`: exit 0.
- Smoke mismo origen con Uvicorn (`WEB_DIST=app/web/dist`, `DEMO_SEED_IF_EMPTY=true`): `SMOKE_OK`
  (incluyendo cancelación de contratista, recuperación, `/api/arrivals/sync` y `404` en D13/D23).
- `docs/archive/demo-e2e/` permanece archivado y congelado; `docs/work/demo-e2e/` no existe.

## Pendiente de publicación — 2026-12-06 · convocatoria desde la UI

### Added

- `ContractorView`: botón y selector “Convocar trabajador” por faena. Llama a
  `POST /api/assignments/offer` con la sesión de contratista; la oferta no reserva cupo y el servidor
  valida compatibilidad, transporte y doble compromiso.
- `MockYuntaApiClient`: `offerAssignment` para que el modo mock también permita crear ofertas.

### Changed

- `HttpYuntaApiClient` y el contrato `YuntaApiClient`: nueva operación `offerAssignment`.
- `app/web/README.md`, `BACKLOG.md` (B-126) y `docs/README.md`: convocatoria y estado del recorrido.

### Verification

- `npm run typecheck`, `npm run build` y `VITE_API_MODE=http npm run build`: exit 0.
- `pytest -q tests` en `app/backend`: **105 pasan**.
- No verificado: clic real en la URL pública con códigos válidos; queda en B-126.

## Pendiente de publicación — 2026-12-06 · archivo de demo-e2e y build HTTP

### Changed

- `docs/work/demo-e2e/` → `docs/archive/demo-e2e/`: T1–T6 verificados; el recorrido interactivo y el
  despliegue de la UI HTTP quedan en `BACKLOG.md` (B-125, B-126).
- `Dockerfile`: la UI compila `VITE_API_MODE=http` por defecto; `--build-arg VITE_API_MODE=mock`
  conserva el prototipo mock. Una variable de servicio `VITE_API_MODE` de Railway se inyecta como
  build arg porque el Dockerfile la declara.
- `docs/README.md` y `BACKLOG.md`: `demo-e2e` sale del índice activo; B-117 se cierra y B-125/B-126
  registran despliegue y recorrido pendientes.
- `app/backend/README.md` y `app/web/README.md`: build HTTP por defecto y modo mock explícito.

### Verification

- `pytest -q tests` en `app/backend`: **105 pasan**; `npm run typecheck` y `npm run build`: exit 0.
- `https://yunta-production.up.railway.app/` y `/api/salud`: 200; `siembra_demo: SEMBRADA`.
- Bundle público en modo HTTP: contiene `/api/demo` y ya no contiene `fixtures-locales`;
  `/api/demo/dashboard` responde 401 sin código.
- El handoff archivado registra build Docker con `VITE_API_MODE=http`, E2E por API en contenedor,
  Chrome headless y reset T6; no se re-ejecutaron en esta sesión.
- Pendiente: login con códigos válidos y recorrido interactivo en navegador (B-126).

## Pendiente de publicación — 2026-12-06 · demo-e2e T4+T5 y URL pública

### Added

- `app/backend/yunta/api/demo_routes.py`: aceptar, rechazar, cancelar y recuperar bajo `/api/demo/*`,
  con versión esperada, idempotencia, roles y DTO de la UI.
- `app/backend/yunta/api/routes.py`: `POST /api/arrivals/sync` con resultado por ítem e idempotencia
  por `local_id`.
- `app/backend/yunta/services/assignments.py`: versión esperada y cancelación por contratista con
  actor y motivo.
- `app/backend/yunta/services/arrivals.py`: actor configurable para registrar la llegada.
- `app/backend/tests/test_demo_http_mutations.py`: mutaciones, cancelación por rol, recuperación y
  sincronización con conflicto.
- `app/web/src/views/WorkerView.tsx`: elección de `transport_option_id` al aceptar.

### Changed

- `HttpYuntaApiClient`: usa `/api/demo/*` para mutaciones y envía solo los campos del contrato de
  llegadas.
- `ContractorView.tsx`: textos de recuperación coherentes con la acción manual.
- `docs/README.md`, `BACKLOG.md` (B-116), `docs/work/demo-e2e/`, `app/web/README.md`,
  `app/backend/README.md` y este changelog: estado de T4/T5 y de la URL pública.

### Verification

- `pytest -q tests` en `app/backend`: **105 pasan**.
- `npm run typecheck` y `npm run build`: exit 0.
- `https://yunta-production.up.railway.app/`: `/` 200 y `/api/salud` 200 (Python 3.14.10, SQLite
  3.46.1, 4 migraciones).
- No verificado: recorrido en navegador con IndexedDB, build Docker local, UI de Railway conectada al
  Core y reset determinista.

## Pendiente de publicación — 2026-12-06 · demo-e2e T2+T3

### Added

- `app/backend/yunta/api/demo_projections.py` y `demo_routes.py`: read model de solo lectura
  `/api/demo/dashboard`, `/api/demo/faenas`, `/api/demo/faenas/{id}`,
  `/api/demo/workers/{id}/assignments` y `/api/demo/capabilities`, con roles, tenant y D16.
- `app/backend/tests/test_demo_read_model.py`: oferta + aceptación reales, dashboard, trabajador,
  capacidades, 401 y 403.
- `app/web/src/components/DemoAccessPanel.tsx`: entrada de códigos de contratista y trabajador.

### Changed

- `HttpYuntaApiClient`: envía `X-Demo-Access` y usa `/api/demo/*` para lecturas.
- `App.tsx`, `api/index.ts`, `contracts/types.ts`, `ContractorView.tsx` y `mockAdapter.ts`: sesión por
  rol, panel de acceso y espera con hora nula.
- README de frontend/backend, `docs/README.md`, `BACKLOG.md` (B-116) y `docs/work/demo-e2e/`.

### Verification

- `pytest -q tests` en `app/backend`: **102 pasan**.
- `npm run typecheck`, `npm run build` y `VITE_API_MODE=http npm run build`: exit 0.
- Uvicorn con DB sembrada: `/` 200; dashboard 200; sin código 401; código worker 403; oferta 201;
  aceptación 200; dashboard con `confirmed_total=1`; vista W01 200; capacidades 200.
- No verificado: build Docker, navegador real con HTTP y despliegue en Railway.

## Pendiente de publicación — 2026-12-06 · archivo de motor de confianza y canal/voz

### Changed

- `docs/work/motor-confianza/` → `docs/archive/motor-confianza/`: BUILD verificado; integración al Core
  y verificación Croma diferidas a `BACKLOG.md` (B-123, B-107).
- `docs/work/channels-voice/` → `docs/archive/channels-voice/`: integrado en `develop`; variables en
  Railway dev y prueba live `es`/`ht` diferidas a `BACKLOG.md` (B-124, B-010).
- `docs/work/whatsapp-core-e2e/` → `docs/archive/whatsapp-core-e2e/`: integrado en `develop`; prueba
  live T2 diferida a `BACKLOG.md` (B-124, B-010).
- `docs/README.md`, `BACKLOG.md` y `docs/work/demo-e2e/HANDOFF.md`: índice, deuda y estado de
  integración actualizados.

### Verification

- Slugs activos revisados: quedan `mvp-cuadrillas` y `demo-e2e`.
- No aplica build ni pruebas de software: cambio documental; los paquetes de confianza, voz y WhatsApp
  ya estaban integrados en `develop`.
- No verificado: prueba live de canal, precisión de criollo haitiano, integración de confianza al Core
  y consulta autenticada a Croma.

## Pendiente de publicación — 2026-12-06 · demo-e2e y archivo de motores

### Added

- `Dockerfile` multi-stage: `node:22-slim` compila `app/web` y `python:3.14-slim` sirve la UI en
  `/srv/web` junto a la API (`WEB_DIST`).
- `app/backend/yunta/main.py`: estáticos, index y fallback de SPA al final, sin capturar `/api/*`.
- `app/backend/yunta/config.py`: `Settings.web_dist` opcional desde `WEB_DIST`.
- `app/backend/tests/test_web_static.py`: 2 pruebas de mismo origen y ausencia de `WEB_DIST`.
- `docs/work/demo-e2e/`: `PLAN.md` y `HANDOFF.md` con la brecha de integración HTTP y su secuencia.

### Changed

- `docs/work/optimization-engine/` → `docs/archive/optimization-engine/`: BUILD verificado; integración
  y F15 diferidas a `BACKLOG.md` (B-119, B-121).
- `docs/work/smart-recovery-engine/` → `docs/archive/smart-recovery-engine/`: BUILD verificado;
  integración con H2 y F15 diferidas a `BACKLOG.md` (B-120, B-121).
- `docs/work/what-if-descriptivo-economico/` → `docs/archive/what-if-descriptivo-economico/`:
  BUILD verificado; integración al Core diferida a `BACKLOG.md` (B-122).
- `docs/README.md`, `BACKLOG.md`, `app/web/README.md` y `app/backend/README.md`: índices, deuda y
  estado real de la UI/Docker.
- Rama actualizada con `origin/develop` (WhatsApp E2E, acceso demo D16 y What-If); conflictos de
  `config.py`, `main.py`, README e índice resueltos conservando ambos lados.

### Verification

- `npm run build` en `app/web` (Node 22.23.2): exit 0.
- `pytest -q tests` en `app/backend` (Python 3.14.6) tras integrar `origin/develop`: **99 pasan**.
- Uvicorn con `WEB_DIST=app/web/dist`: `/` 200, `/api/salud` 200, `/api/noexiste` 404, `/docs` 200,
  `/openapi.json` 200, `/assets/*` 200 y fallback de SPA 200.
- No verificado: build Docker (daemon apagado), despliegue en Railway y E2E HTTP de la UI.

## Pendiente de publicación — 2026-12-06 · archivo de backend-core

### Added

- `app/backend/yunta/`: contratos, migraciones con checksum e invariantes I1–I8, dominio, API demo con
  roles y tenant, idempotencia, outbox, jobs, puertos, *country packs*, fixtures, reset protegido y smoke.
- `app/backend/INFORME_CORE_READY.md`: cierre READY con límites, SHA, entorno, comandos y matriz C01–C24.
- `docs/work/backend-core/` → `docs/archive/backend-core/`: archivar el slug tras integrar H1–H6 en
  `develop`; no se declara canal real, build Docker ni frontend HTTP.
- `docs/guides/integracion-backend.md`: procedimiento para conectar frontend, funciones y extensiones.

### Changed

- `docs/README.md` y `docs/work/mvp-cuadrillas/HANDOFF.md`: retirar `backend-core` del índice activo y
  apuntar el núcleo al archivo congelado.
- `app/backend/README.md`: API demo, OpenAPI, extensiones, reset y pruebas del Core.

### Verification

- `pytest -q tests`: 65 pasan en Python 3.14.6 y SQLite 3.50.4.
- `python -m yunta.demo smoke`: código 0 con fixtures; código 1 tras forzar una violación.
- `gitleaks detect --no-git --source app/backend`: sin hallazgos.
- No verificado: canal real de WhatsApp, build Docker de esta rama y conexión HTTP del frontend.

## Pendiente de publicación — 2026-12-06 · archivo de frontend-mvp

### Changed

- `docs/work/frontend-mvp/` → `docs/archive/frontend-mvp/`: archivar el slug del prototipo P0 tras
  integrar `app/web/` en `develop`; no se declara recorrido manual ni conexión HTTP real.
- `docs/README.md` y `docs/work/backend-core/HANDOFF.md`: retirar el slug del índice activo y actualizar
  la ruta de referencia.
- `BACKLOG.md`: B-115 y B-116 registran el recorrido manual pendiente y la integración HTTP real.

### Verification

- `app/web/` sin cambios: se archiva el slug documental, no el código.
- `git diff --check`: OK.
- No aplica build ni pruebas de software: cambio documental.

## Publicado — 2026-12-06 · motor matemático experimental

### Added

- `optimization/yunta_opt/`: contratos inmutables, elegibilidad, snapshots con hash canónico,
  política lexicográfica YOE, solver exacto con ramificación y acotación, validador independiente,
  costo de oportunidad y What-If de solo lectura.
- `optimization/tests/test_engine.py`: 27 pruebas sintéticas con fixture F05, enumeración exhaustiva,
  recursos compartidos, conflictos, timeout, cotas y determinismo.

### Changed

- `README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`, `docs/README.md` y los documentos de
  los slugs `optimization-engine` y `mvp-cuadrillas` reflejan el estado verificado y separan el módulo
  puro de la integración con Core y la simulación dinámica F15.

### Verification

- 27 pruebas pasaron en Python 3.10.11 y Python 3.14.5.
- Commit publicado en `develop`: `aff5889`.
- No se instalaron dependencias ni se habilitaron OR-Tools, HTTP, persistencia o convocatorias optimizadas.

## Publicado — 2026-12-06 · motor matemático experimental

### Added

- `optimization/yunta_opt/`: contratos inmutables, elegibilidad, snapshots con hash canónico,
  política lexicográfica YOE, solver exacto con ramificación y acotación, validador independiente,
  costo de oportunidad y What-If de solo lectura.
- `optimization/tests/test_engine.py`: 27 pruebas sintéticas con fixture F05, enumeración exhaustiva,
  recursos compartidos, conflictos, timeout, cotas y determinismo.

### Changed

- `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`, `docs/README.md` y los documentos del slug
  `optimization-engine`: reflejar el estado verificado y separar el módulo puro de la integración
  con Core y la simulación dinámica F15.

### Verification

- 27 pruebas pasaron en Python 3.10.11 y Python 3.14.5.
- Commit publicado en `develop`: `aff5889`.
- No se instalaron dependencias ni se habilitaron OR-Tools, HTTP, persistencia o convocatorias optimizadas.

## Pendiente de publicación — 2026-12-06 · cierre de selección

### Added

- `docs/decisions/0005-cierre-seleccion-sin-evidencia.md`: cierre administrativo de la selección sin
  evidencia consolidada y deuda de validación abierta.

### Changed

- `docs/work/seleccion-proyecto/` → `docs/archive/seleccion-proyecto/`: mover el slug cerrado con aviso de
  archivo; no se declara validación.
- `docs/README.md`, `docs/decisions/README.md`, `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`,
  `docs/knowledge/track-4.md`, `docs/knowledge/estrategia-comercial.md` y
  `docs/work/mvp-cuadrillas/{PLAN,HANDOFF,ROLES}.md`: retirar el slug del índice activo y actualizar rutas
  y estado.
- `BACKLOG.md`: B-002 y B-010 siguen abiertos y registran el cierre sin evidencia.

### Verificación

- Enlaces relativos: 0 destinos rotos fuera de `docs/archive/`.
- `git diff --check`: OK.
- No aplica build ni pruebas de software: cambio documental.

## Pendiente de publicación — 2026-12-06 · archivo de antecedentes

### Changed

- `docs/archive/hackathon-2026-12/`: mover los blueprints v5–v8, el plan táctico de puntaje y la ficha
  «Cuadrilla AI» desde `docs/work/`. Se conservan congelados como antecedentes del hackathon y dejan de
  estar en el nivel de trabajos activos.
- `docs/work/README.md`: retirar la excepción para documentos sueltos; `docs/work/` queda solo con slugs.
- `docs/work/mvp-cuadrillas/features/00_LEEME.md`: apuntar a las rutas archivadas de los antecedentes.

### Verificación

- Referencias a las rutas movidas revisadas en documentos Markdown; sin destinos rotos fuera del
  material congelado.
- `git diff --check`: OK.
- No aplica build ni pruebas de software: cambio documental.

## Publicado — 2026-12-05 · selección de coordinación de cuadrillas

### Added

- `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`: dirección elegida, alcance acotado,
  descartes, puertas de validación y fallback AgroRecovery.
- `docs/plans/2026-12-05-mvp-cuadrillas.md`: flujo, requisitos, estados, arquitectura candidata,
  escenario sintético, pruebas, demo y métricas operacionales del P0.

### Changed

- `docs/knowledge/competencia.md`: contrastar el pitch con MiEst, AgroJob, Ganaz, Crew Check, Agrik y
  SWARM; retirar afirmaciones sin evidencia sobre precios, canales únicos y compatibilidad de ERP.
- `docs/knowledge/coordinacion-cuadrillas.md`: convertir la hipótesis en dirección elegida y alinear el
  corte vertical con el P0.
- `docs/knowledge/candidatos.md`: registrar la elección, el fallback y el estado de las puertas.
- `docs/PROJECT_CONTEXT.md`, `README.md`, `docs/README.md`, `docs/ROADMAP.md`, índices y `BACKLOG.md`:
  reflejar dirección, MVP, deuda de canal y límites.
- `docs/work/seleccion-proyecto/PLAN.md` y `HANDOFF.md`: nuevo estado, alcance, verificación y siguiente
  acción manual y de agente.
- `docs/work/blueprint_maestro_completo_yunta_cuadrilla_ai_v5_0.md`: marcar como propuesta no vigente y
  reemplazar nombres por roles para evitar datos personales en el repositorio público.

### Verificación

- Enlaces relativos: 40 documentos Markdown revisados, 0 destinos rotos.
- `PLAN.md` y `HANDOFF.md`: 162 y 122 líneas, dentro de sus límites.
- Nuevos ADR, MVP y blueprint: 106, 286 y 177 líneas, dentro del límite de 1000.
- Sin correos, teléfonos ni RUT en los documentos del cambio.
- `gitleaks detect --no-git`: sin hallazgos.
- `git diff --check`: OK.
- No aplica build ni pruebas de software: cambio documental.

## Publicado — 2026-12-05 · evaluación de empleo

### Added

- `docs/knowledge/coordinacion-cuadrillas.md`: problema, ciclo de cupos, reglas mínimas, competencia,
  corte vertical, límite de WhatsApp y revisión de evidencia para empleo estacional.

### Changed

- `docs/work/seleccion-proyecto/PLAN.md`: agregar T4 de evaluación, conservar la comparación abierta y
  fijar el corte vertical, el límite de WhatsApp y el uso probatorio de Croma.
- `docs/work/seleccion-proyecto/HANDOFF.md`: actualizar estado y siguiente acción hacia la evaluación
  de coordinación de cuadrillas.
- `docs/knowledge/competencia.md`: actualizar AgroJob con su beta Android declarada el 2026-03-28 y
  agregar la evaluación aportada de MiEst, Agrik, Yadag y SWARM Engineering.
- `docs/knowledge/coordinacion-cuadrillas.md`: corregir la diferenciación para reconocer competidores
  chilenos e internacionales con WhatsApp, matching y optimización.
- `docs/knowledge/candidatos.md`, índices y README: enlazar la nueva hipótesis de empleo sin elegirla.

### Verificación

- Enlaces relativos: 37 documentos Markdown revisados, 0 destinos rotos.
- `docs/knowledge/coordinacion-cuadrillas.md`: 178 líneas.
- `PLAN.md` y `HANDOFF.md`: 148 y 124 líneas, dentro de sus límites.
- Sin nombres del equipo, precios, clientes ni cifras internas en el nuevo documento.
- `git diff --check`: OK.
- No aplica build ni pruebas de software: cambio documental.

## Publicado — 2026-12-05 · workflow de equipo

### Added

- Rama `develop` como integración del equipo, con push directo sin aprobación previa y sin revisión
  obligatoria. Force-push y borrado quedan bloqueados, también para administradores.
- Varios slugs activos simultáneos, cada uno con responsable de rol, alcance y `HANDOFF.md` propios.

### Changed

- `AGENTS.md`: reemplazar el supuesto de un slug activo único y separar las reglas de push entre
  `develop`, ramas de trabajo y `main`.
- `CONTRIBUTING.md`, `README.md`, `docs/README.md`, `docs/work/README.md`, `docs/PROJECT_CONTEXT.md` y
  plantillas: documentar trabajo paralelo y el flujo `develop` → `main`.
- `docs/README.md`: indexar todos los slugs activos y exigir que los cerrados salgan del índice.

### Verificación

- `develop` creado desde `main` y publicado en `origin`.
- Protección de `develop` verificada: sin revisión obligatoria, force-push y borrado bloqueados.
- Sin PR abiertos antes de crear `develop`.
- Enlaces relativos: 36 documentos Markdown revisados, 0 destinos rotos.
- `git diff --check`: OK.
- Sin aplicación, dependencias ni build: el cambio es documental y de configuración Git.

## Publicado — 2026-12-05 · track 4

### Added

- `docs/knowledge/track-4.md`: definición del Track 04 — Industrias Olvidadas, sus seis focos, la
  rúbrica completa y criterios de aplicación.
- README, mapa documental, candidatos, demo y plan de selección: referencias al track y a la rúbrica
  canónica.

### Changed

- `docs/knowledge/investigacion-chile.md`: reemplazar la transcripción local de la rúbrica por un
  enlace al documento canónico del track.
- La rúbrica deja de estar enterrada en la investigación de Chile y pasa a ser documentación de
  primer nivel para comparar candidatos y preparar la demo.

### Verificación

- Enlaces relativos: 36 documentos Markdown revisados, 0 destinos rotos.
- `docs/knowledge/track-4.md`: 111 líneas, dentro del límite de 1000.
- `git diff --check`: OK.
- Sin datos personales, secretos ni aplicación ejecutable: el cambio es documental.

## Publicado — 2026-12-05 · patrones documentales

### Added

- `docs/knowledge/procesamiento-documental.md`: ingesta, procedencia por campo, estados, revisión
  guiada, persistencia, entrega y pruebas.
- `docs/knowledge/agentes-confiables.md`: alcance de datos, modos, costo, observabilidad, degradación,
  fuentes, alertas y evaluación.
- `docs/guides/publicacion-segura.md`: puerta final de licencia, privacidad, secretos, promesas y
  reproducibilidad antes de publicar un repositorio o artefacto.
- `docs/guides/pruebas-agentes.md`: matriz de pruebas para caminos de error, permisos, inyección,
  offline, canales y operación programada.

### Changed

- `docs/ROADMAP.md`: corregir “seis candidatos” por “ocho candidatos” e incorporar los patrones
  nuevos al alcance de la base.
- `docs/knowledge/offline-internacional.md`: documentar enlaces y tokens de propósito acotado como
  canal complementario, con revocación, expiración y límites de identidad.
- `README.md` y `CONTRIBUTING.md`: incorporar los patrones al resumen y enlazar la guía de
  publicación desde el flujo de pull requests.
- `docs/README.md`, `docs/knowledge/README.md` y `docs/guides/README.md`: incorporar los nuevos
  documentos a los índices y recorridos.
- `docs/knowledge/investigacion-chile.md` y `docs/guides/demo.md`: transcribir la rúbrica del track
  con sus preguntas orientadoras y enlazarla desde la guía de demo.

### Verificación

- Enlaces relativos: 35 documentos Markdown revisados, 0 destinos rotos.
- Documentos nuevos: 104–219 líneas, dentro del límite de 1000.
- Patrones de correo, teléfono y placeholders: sin hallazgos en los documentos nuevos.
- `git diff --check`: OK.
- Sin aplicación, dependencias ni build: el cambio es documental.

## Publicado — 2026-12-05 · base inicial

### Added

- Base pública de investigación y workflow para Yunta en <https://github.com/MatiAlevMe/yunta>.
- Contexto, roadmap, mapa documental, decisiones, backlog y política de seguridad.
- Investigación de Chile, comparación de ocho candidatos, competencia, requisitos offline e
  internacionalización y cross-check de FireGuard.
- Capa de ejecución rural, propuestas AgroReserve, HarvestGuard y AgroRecovery, y NFC como interfaz
  física con límites y fallback.
- Guiones de validación con usuarios y criterios de demo verificable.
- Workflow con plantillas, plan y handoff del slug de selección de proyecto.

### Verificación

- Sin aplicación, dependencias ni build: el cambio es documental.
- Enlaces relativos: 0 destinos rotos.
- Sin nombres del equipo, datos personales, rutas locales ni credenciales.
- `git diff --check` y `gitleaks` ejecutados antes de la publicación.
