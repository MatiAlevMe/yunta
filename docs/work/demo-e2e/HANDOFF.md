# HANDOFF — demo-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `demo-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** T2+T3 · sesión D16 y read model HTTP
**Rama / base:** `feat/demo-e2e-http` desde `develop` (`22890d7`) · **Repositorio:** `yunta`

## Objetivo

Servir la UI y la API en un solo origen y convertir el prototipo mock en una demo navegable con datos
del Core, fixtures reiniciables y recorrido repetible. No reabre el P0 ni integra canal, voz, Croma,
Firecrawl o scraping.

## Estado actual

- **Git:** rama local `feat/demo-e2e-http`, creada desde `develop` (`22890d7`); no publicada. El
  contenedor UI+API de `feat/demo-e2e` ya está integrado en `develop`.
- **Docker:** `Dockerfile` multi-stage. `node:22-slim` compila `app/web`; `python:3.14-slim` sirve la
  API y copia `dist` a `/srv/web` con `WEB_DIST=/srv/web`.
- **API de lectura:** `/api/demo/dashboard`, `/api/demo/faenas`, `/api/demo/faenas/{id}`,
  `/api/demo/workers/{id}/assignments` y `/api/demo/capabilities`. Solo lectura, tenant-scoped y con
  `X-Demo-Access`; no cambia el contrato `/api/*` ni calcula cupos.
- **Acceso demo:** códigos derivados de `DEMO_ACCESS_CODE` (`<secreto>-C`, `<secreto>-W01`…). La UI
  pide el código de contratista para leer y el del trabajador para acciones; los guarda en
  `sessionStorage`.
- **Frontend:** `HttpYuntaApiClient` envía `X-Demo-Access` y usa `/api/demo/*` para lecturas. El modo
  `mock` sigue siendo el default. El panel de acceso aparece en `VITE_API_MODE=http` sin código.
- **Pruebas:** 102 pasan; 3 nuevas cubren read model, D16 y roles.
- **Archivo relacionado:** `optimization-engine`, `smart-recovery-engine`, `motor-confianza`,
  `what-if-descriptivo-economico`, `channels-voice` y `whatsapp-core-e2e` quedaron archivados; su
  integración o prueba live está en `BACKLOG.md` (B-119 a B-124).

## Completado en esta sesión

- `app/backend/yunta/api/demo_projections.py`: proyección de `DashboardSnapshot`, `FaenaDetail`,
  `WorkerAssignmentsResponse` y eventos desde SQLite, sin duplicar verdad operacional.
- `app/backend/yunta/api/demo_routes.py`: rutas de lectura con roles y tenant; `main.py` las monta.
- `app/backend/tests/test_demo_read_model.py`: oferta + aceptación reales, dashboard, trabajador,
  capacidades, 401 y 403.
- `app/web/src/api/client.ts` e `index.ts`: `X-Demo-Access`, rutas `/api/demo/*` y código por rol.
- `app/web/src/components/DemoAccessPanel.tsx` y `App.tsx`: entrada de códigos, `sessionStorage` y
  botón “Acceso demo”.
- `contracts/types.ts` y `ContractorView.tsx`: `first_yes_received_at` nulo y estados de espera.
- README de frontend/backend, índice, `BACKLOG.md` y `CHANGELOG.md`.

**No se tocó:** dominio, migraciones, invariantes, `voice/`, canal live, `optimization/`, Railway,
Meta, `main` ni datos reales.

## Verificación real

| Verificación | Resultado |
|---|---|
| `.venv/bin/python -m pytest -q tests` | **102 pasan**, 1 aviso de obsolescencia de Starlette |
| `test_demo_read_model.py` | 3 pasan: lectura, roles y dashboard vacío |
| `npm run typecheck` | Exit 0 |
| `npm run build` (mock) | Exit 0 |
| `VITE_API_MODE=http npm run build` | Exit 0 |
| Uvicorn con DB sembrada y `WEB_DIST` | `/` 200; `/api/demo/dashboard` 200; sin código 401; con código worker 403; oferta 201; aceptación 200; dashboard con `confirmed_total=1`; vista W01 200; capacidades 200 |
| `test_web_static.py` | 2 pasan |
| Build Docker local | **No verificado**: daemon apagado |
| Navegador real con `VITE_API_MODE=http` | **No verificado**: solo build y API |
| Railway | **No verificado** |

## Problemas conocidos y bloqueos

1. **Mutaciones sin reconciliar (T4):** la aceptación devuelve el DTO del Core (`receipt`), no
   `acceptance_receipt_id`/`faena_code`; el cliente envía `expected_version`, que `AcceptRequest`
   rechaza; `decline`/`cancel` tienen payloads distintos; no hay cancelación por contratista ni
   `/api/faenas/{id}/recover`.
2. **Transporte:** la UI no elige `transport_option_id`; una aceptación puede quedar con
   “Sin transporte asignado” hasta T4.
3. **Código del trabajador:** está atado al trabajador seleccionado; cambiar de worker exige cambiar
   el código en el panel.
4. **Llegadas:** `/api/arrivals/sync` no existe todavía (T5); `offline_arrivals` se declara `MOCK`.
5. **Reset:** sigue siendo CLI (`yunta.demo`), no endpoint HTTP (T6).
6. **Despliegue:** falta verificar Docker/Railway y el recorrido en navegador con la URL pública.
7. **Railway:** el plan gratis no admite dominio propio y mostró “Sleeping” (no confirmado).

## Siguiente acción

`[manual: usuario]` — Servir el build `VITE_API_MODE=http` con `WEB_DIST`, `DEMO_ACCESS_CODE` de 16+
caracteres y una base sembrada; abrir la URL, ingresar el código de contratista y recorrer contratista
y trabajador. Probar también un código inválido y la ausencia de código.

`[agente]` — T4: alinear payloads y respuestas de aceptar/rechazar/cancelar, agregar cancelación por
contratista y `/api/faenas/{id}/recover`; después T5 (llegadas) y T6 (fixtures/reset de demo).

## Criterios de aceptación pendientes

- [x] Contenedor declarado con UI + API en el mismo origen.
- [x] Fallback de SPA sin capturar `/api/*`.
- [x] T2: sesión D16 en el cliente y panel de acceso.
- [x] T3: read model `/api/demo/*` para dashboard, faenas, trabajador y capacidades.
- [ ] T4: aceptar, rechazar, cancelar y recuperar desde la UI, sin doble confirmación.
- [ ] T5: llegadas offline contra `/api/arrivals/sync`.
- [ ] T6: fixtures/reset determinista de demo.
- [ ] Build Docker y despliegue en Railway verificados.
- [ ] Recorrido E2E en navegador registrado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/demo-e2e/PLAN.md y HANDOFF.md.
Acción manual: servir VITE_API_MODE=http con WEB_DIST y DEMO_ACCESS_CODE, y recorrer la UI con códigos.
Acción de agente: implementar T4 (mutaciones y recuperación), luego T5 (arrivals) y T6 (fixtures/reset).
No declares E2E, canal real ni impacto sin evidencia. Mantén el P0 congelado y no toques main.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Read model: `app/backend/yunta/api/demo_projections.py` · rutas: `app/backend/yunta/api/demo_routes.py`
- Pruebas: `app/backend/tests/test_demo_read_model.py`
- P0 y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Stack y despliegue: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Core: `docs/archive/backend-core/HANDOFF.md`
- Integración: `docs/guides/integracion-backend.md`
- Deuda: `BACKLOG.md` B-116, B-117, B-119 a B-124
