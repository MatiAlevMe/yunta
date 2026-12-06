# HANDOFF — release-ui-qa

**Slug:** `release-ui-qa` · **Actualizado:** 2026-12-06 · **Rama local:** `feat/release-ui-qa`
**Worktree:** `C:\Users\migue\OneDrive\Desktop\yunta-release-ui-qa` · **Base integrada:** `origin/develop` (`810ac52`)

## Estado actual

- **Git:** 5 commits atómicos locales sobre `origin/develop` (`810ac52`), sin merge a `develop`/`main` y sin push (requiere autorización explícita). Worktree principal en `ultimos-fixes` intacto.
- **Frontend (`app/web/`):** Conectado 100% a endpoints HTTP reales; sin mocks productivos, sin métricas inventadas y sin chat/conversación/audio en la web (`App.tsx`).
- **Offline (`B-134` / F16):** IndexedDB v2 (`yunta_terreno_offline_v2`) aislado por `(tenant_id, user_id, demo_run_id)`, captura `CHECKIN` + `CHECKOUT`, recuperación de `SENDING` interrumpidos, reintentos acotados, orden `CHECKIN -> CHECKOUT`, conflictos sin sobrescritura, pausa segura ante `401` sin perder cola, caché aislada del trabajador y logout seguro con aviso de pendientes y purga. Verificado con Playwright real (`set_offline(True)` + `page.reload()` sin red + reconexión).
- **Infraestructura (`B-135` / `B-136`):** `Dockerfile` endurecido (`mkdir -p /data`, `HEALTHCHECK` sobre `/api/ready`, `DATABASE_PATH=/data/demo.sqlite`, flags ADR 0007 en `false`). Persistencia entre reinicios verificada localmente (`test_sqlite_restart_and_persistence_b135`). Lectura GET a Railway (`https://yunta-production.up.railway.app/api/salud` y `/api/ready`) confirmó volumen activo (`arranques: 2`, `primer_arranque: 2026-12-06T12:39:28+00:00`, `siembra_demo: BASE_CON_DATOS`, `auth_demo: OK`, 9 migraciones aplicadas hasta v10); no se ejecutó redespliegue remoto ni reset sin autorización.

## Verificación real ejecutada (HEAD `aca2796`)

| Verificación | Comando | Resultado |
|---|---|---|
| Regresión backend + optimización + QA HTTP | `pytest -q app/backend/tests optimization/tests` | **308 passed, 29 subtests passed** (13 warnings Starlette TestClient) |
| Gate QA HTTP independiente | `pytest -v app/backend/tests/test_release_qa_gate.py` | **4/4 passed** (E2E ciclo completo, concurrencia cap=1, RBAC/CSRF/429/CSV, reinicio SQLite B-135) |
| Typecheck + Build HTTP producción | `npm run typecheck` + `VITE_API_MODE=http npm run build` | **Aprobado** (`tsc` 0 errores, `dist/` compilado en 3.76 s) |
| E2E Navegador + Offline real B-134 (Edge) | `python app/web/scripts/e2e-release-qa.py` | **13/13 gates PASS** (0 `pageerrors`, 0 `5xx`, recarga real sin red en Terreno y Trabajador, `/passport/s/{token}` anónimo y revocación 404) |
| Higiene de archivos y diff | `git diff --check origin/develop HEAD` + conteo líneas | Sin errores; todos los archivos ≤ 1000 líneas (`mockAdapter.ts`: 987, `types.ts`: 987, `PLAN.md`: 69) |

**No verificado localmente:** `docker build` (Docker Desktop daemon detenido en el host Windows: `//./pipe/dockerDesktopLinuxEngine` no disponible) ni redespliegue/reset en Railway (requiere autorización explícita).

## Defectos y brechas entregados a agentes propietarios (sin modificar sus servicios)

| ID | Propietario | Descripción verificada | Evidencia / Mitigación UI |
|---|---|---|---|
| **DEF-01** | Agente 1 / ADR 0006 | No existe endpoint de autorregistro autónomo (`POST /api/auth/register`); ADR 0006 lo prohíbe explícitamente. | `LoginPanel` informa el límite real sin botón falso; contratistas registran trabajadores vía `POST /api/workers`. |
| **DEF-02** | Agente 3 | `POST /api/proof/{assignment_id}/event` no emite ni valida OTP/QR criptográfico en servidor. | `TrustProofView` y `WorkerView` muestran QR SVG escaneable y código operacional (`YUNTA:PROOF:<asg>:<receipt>`) sin reclamar validación criptográfica. |
| **DEF-03** | Agentes 1 y 3 | `/api/dashboard` y `/api/demo/dashboard` no proyectan en una lectura atómica `proof_counts`, `recovery_time_seconds`, `transport_constraints` ni `documentary_alerts`. | `OperationalDashboardPanel` compone indicadores reales desde endpoints existentes (secuenciando solver F05/What-If) y separa F15. |
| **DEF-04** | Agente 1 | `POST /api/faenas` (`FaenaCreate`) no acepta `transport_options` ni crea opción `SELF` por defecto; `snapshot_builder` marca `UNKNOWN_TRANSPORT` / `TERMS_NOT_ALLOWED` al recuperar o optimizar faenas recién creadas. | Reproducido en `test_release_qa_gate.py`; flujo de recuperación verificado sobre Faena `A` (con `transport_options` sembradas). |
| **DEF-05** | Coordinación | `origin/develop` (`04a95d7`) agregó `LiveChatView.tsx`; este carril mantuvo el chat fuera de `App.tsx` por mandato ("No implementes chat, conversación ni audio en la web") sin borrar el archivo. | Decidir en integración si `LiveChatView` se retira o queda bajo bandera. |

## Matriz de trazabilidad final

| Requisito | Código | Endpoint real | Consumidor | Prueba | Resultado | SHA |
|---|---|---|---|---|---|---|
| Auth + Alta trabajadores | `LoginPanel.tsx`, `ContractorAgentsPanel.tsx`, `App.tsx` | `POST /api/auth/login`, `/logout`, `GET /api/auth/me`, `POST /api/workers` | Contratista / Trabajador | `test_release_qa_gate.py`, `e2e-release-qa.py` (PASS 1–2, 10) | PASS (autorregistro: DEF-01) | `67bf6c5` |
| Gestión faenas + Convocatorias | `ContractorAgentsPanel.tsx`, `ContractorView.tsx` | `POST/PATCH /api/faenas`, `/publish`, `POST /api/assignments/offer[-batch]` | Contratista | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 3–4) | PASS (transporte al crear: DEF-04) | `67bf6c5` |
| Optimización F05 + What-If F08/F14 + Enrichment | `IntelligenceView.tsx`, `client.ts` | `POST /api/optimization/propose`, `/scenarios/*`, `/agents/enrichment/*` | Contratista | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 6) | PASS | `67bf6c5` |
| Smart Recovery F07 + Continuidad | `ContractorView.tsx`, `WorkerPassportView.tsx` | `GET /api/faenas/{id}/recovery-plan`, `POST /api/demo/faenas/{id}/recover`, `GET /api/workers/me/continuity` | Contratista / Trabajador | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 5) | PASS | `67bf6c5` |
| Pasaporte editable + Share `/passport/s/{token}` | `WorkerPassportView.tsx`, `Passport*Panel.tsx`, `SharedPassportView.tsx` | `/api/passport/me/*`, `GET /api/passport/shared/{token}` | Trabajador / Público anónimo | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 12–13) | PASS | `67bf6c5` |
| Confianza, Proof QR SVG y Evaluaciones F10 | `TrustProofView.tsx`, `QrCodeSvg.tsx`, `WorkerView.tsx`, `PassportEvaluationsProofPanel.tsx` | `/api/evidence/*`, `/api/trust-card/*`, `/api/proof/*`, `/api/evaluations*`, `/api/agents/evaluations/questions` | Contratista / Trabajador | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 4, 7) | PASS (OTP servidor: DEF-02) | `67bf6c5` |
| Dashboard operacional + F15 separado | `OperationalDashboardPanel.tsx`, `SimulationView.tsx` | `/api/demo/dashboard`, `/api/proof/{id}`, `/api/workers`, `/api/scenarios/diagnose`, `/api/simulation/latest` | Contratista / Revisor | `test_full_e2e_lifecycle_http`, `e2e-release-qa.py` (PASS 1) | PASS (proyección única: DEF-03) | `aca2796` |
| Exportación CSV F12 | `ContractorAgentsPanel.tsx`, `client.ts` | `GET /api/faenas/{id}/roster.csv` | Contratista | `test_full_e2e_lifecycle_http`, `test_rbac_permissions_csrf_ratelimit_and_csv_injection` | PASS | `67bf6c5` |
| Offline aislado IndexedDB v2 (`B-134`) | `arrivalQueue.ts`, `FieldOfflineView.tsx`, `WorkerView.tsx`, `App.tsx`, `sw.js` | `POST /api/arrivals/sync`, `POST /api/proof/{id}/event` | Contratista / Trabajador | `e2e-release-qa.py` (PASS 8–11), `test_full_e2e_lifecycle_http` | PASS | `f1ea519` |
| Concurrencia + RBAC + Seguridad | `test_release_qa_gate.py` | `/api/demo/assignments/{id}/accept`, `/api/auth/login`, rutas privadas | Gate QA | `test_concurrency_last_slot_zero_overbooking`, `test_rbac_*` | PASS | `aca2796` |
| Persistencia + Infra (`B-135`/`B-136`) | `Dockerfile`, `test_release_qa_gate.py` | `GET /api/salud`, `GET /api/ready` | Release / QA | `test_sqlite_restart_and_persistence_b135` + GET Railway | PASS local; Docker/deploy remoto pendiente | `7f704a4` |

## Siguiente acción

`[manual: usuario]` — Autorizar integración local/push de `feat/release-ui-qa` en `develop`, arrancar Docker Desktop si se desea `docker build` local y autorizar el redespliegue de `develop` en Railway con `DEMO_PASSWORD_TRABAJADOR3/4` para cerrar `B-136`.
`[agente]` — Tras recibir autorización, integrar `feat/release-ui-qa` en `develop`, correr `docker build` local y verificar `/api/salud` y `/api/ready` tras el despliegue autorizado en Railway (sin borrar la base `/data/demo.sqlite`).
