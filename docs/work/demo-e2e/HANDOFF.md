# HANDOFF — demo-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `demo-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** T4+T5 · mutaciones y llegadas HTTP
**Rama / base:** `develop` local; T2/T3 en `b1597b9` y T4/T5 en `c44a7fa` · **Repositorio:** `yunta`

## Objetivo

Servir la UI y la API en un solo origen y convertir el prototipo mock en una demo navegable con datos
del Core, fixtures reiniciables y recorrido repetible. No reabre el P0 ni integra canal, voz, Croma,
Firecrawl o scraping.

## Estado actual

- **Git:** T2/T3 integrados en `develop` (`63abcc3`, merge `b1597b9`). T4/T5 en `c44a7fa`, local y
  sin push.
- **Docker:** `Dockerfile` multi-stage. `node:22-slim` compila `app/web`; `python:3.14-slim` sirve la
  API y copia `dist` a `/srv/web` con `WEB_DIST=/srv/web`.
- **API de lectura:** `/api/demo/dashboard`, `/api/demo/faenas`, `/api/demo/faenas/{id}`,
  `/api/demo/workers/{id}/assignments` y `/api/demo/capabilities`. Solo lectura, tenant-scoped y con
  `X-Demo-Access`; no cambia el contrato `/api/*` ni calcula cupos.
- **API de mutaciones:** `/api/demo/assignments/{id}/accept|decline|cancel` y
  `/api/demo/faenas/{id}/recover` aceptan los payloads del cliente, exigen versión esperada y devuelven
  el DTO de la UI. La cancelación de contratista exige motivo; la del trabajador exige `SI CANCELO`.
- **Llegadas:** `POST /api/arrivals/sync` procesa la cola por ítem, es idempotente por `local_id` y
  devuelve `SYNCED`/`CONFLICT`/`FAILED` sin descartar los demás eventos.
- **Acceso demo:** códigos derivados de `DEMO_ACCESS_CODE` (`<secreto>-C`, `<secreto>-W01`…). La UI
  pide el código de contratista para leer y el del trabajador para acciones; los guarda en
  `sessionStorage`.
- **Frontend:** `HttpYuntaApiClient` envía `X-Demo-Access`, usa `/api/demo/*` y permite elegir
  `transport_option_id` al aceptar. El modo `mock` sigue siendo el default. El panel de acceso aparece
  en `VITE_API_MODE=http` sin código.
- **Pruebas:** 105 pasan; 3 nuevas cubren mutaciones HTTP, cancelación por rol y sync de llegadas.
- **URL pública:** `https://yunta-production.up.railway.app/` responde 200 y `/api/salud` responde 200
  (Python 3.14.10, SQLite 3.46.1, 4 migraciones). La UI publicada sigue en modo `mock`: el backend
  existe, pero la demo del navegador todavía no consume el Core.
- **Archivo relacionado:** `optimization-engine`, `smart-recovery-engine`, `motor-confianza`,
  `what-if-descriptivo-economico`, `channels-voice` y `whatsapp-core-e2e` quedaron archivados; su
  integración o prueba live está en `BACKLOG.md` (B-119 a B-124).

## Completado en esta sesión

- `app/backend/yunta/api/demo_projections.py`: proyección de `DashboardSnapshot`, `FaenaDetail`,
  `WorkerAssignmentsResponse`, eventos y DTO de asignación para mutaciones.
- `app/backend/yunta/api/demo_routes.py`: rutas de lectura y mutaciones con roles, tenant e
  idempotencia; `main.py` las monta.
- `app/backend/yunta/api/routes.py`: `POST /api/arrivals/sync` con resultado por ítem.
- `app/backend/yunta/services/assignments.py`: versión esperada en aceptar/rechazar/cancelar y
  cancelación por contratista con actor y motivo.
- `app/backend/yunta/services/arrivals.py`: actor configurable para registrar la llegada.
- `app/backend/tests/test_demo_read_model.py` y `test_demo_http_mutations.py`: lectura, roles,
  mutaciones, recuperación y sync idempotente.
- `app/web/src/api/client.ts`, `index.ts`, `DemoAccessPanel.tsx` y `App.tsx`: `X-Demo-Access`, rutas
  `/api/demo/*`, entrada de códigos y `sessionStorage`.
- `app/web/src/views/WorkerView.tsx` y `ContractorView.tsx`: transporte al aceptar y textos de
  recuperación coherentes con la acción manual.

**No se tocó:** dominio, migraciones, invariantes, `voice/`, canal live, `optimization/`, Railway,
Meta, `main` ni datos reales.

## Verificación real

| Verificación | Resultado |
|---|---|
| `.venv/bin/python -m pytest -q tests` | **105 pasan**, 1 aviso de obsolescencia de Starlette |
| `test_demo_read_model.py` | 3 pasan: lectura, roles y dashboard vacío |
| `test_demo_http_mutations.py` | 3 pasan: DTO, cancelación por rol, recuperación y sync idempotente |
| `npm run typecheck` | Exit 0 |
| `npm run build` (mock) | Exit 0 |
| `VITE_API_MODE=http npm run build` | Exit 0 |
| Uvicorn con DB sembrada y `WEB_DIST` | `/` 200; `/api/demo/dashboard` 200; sin código 401; con código worker 403; oferta 201; aceptación 200; dashboard con `confirmed_total=1`; vista W01 200; capacidades 200 |
| `test_web_static.py` | 2 pasan |
| `curl https://yunta-production.up.railway.app/` | 200; `/api/salud` 200, Python 3.14.10, SQLite 3.46.1, 4 migraciones |
| Build Docker local | **No verificado**: daemon apagado |
| Navegador real con `VITE_API_MODE=http` | **No verificado**: solo build y API |
| UI de Railway conectada al Core | **No verificado**: la build publicada sigue en `mock` |

## Problemas conocidos y bloqueos

1. **Código del trabajador:** está atado al trabajador seleccionado; cambiar de worker exige cambiar
   el código en el panel.
2. **Recorrido real:** T4/T5 se probaron por API con `TestClient`, no en navegador con IndexedDB y
   recarga; la cola offline y el modo avión siguen sin evidencia de navegador.
3. **Reset:** sigue siendo CLI (`yunta.demo`), no endpoint HTTP (T6).
4. **Despliegue:** falta verificar Docker local, reconstruir con `VITE_API_MODE=http` y conectar la UI
   publicada al Core. La URL actual sirve la build `mock`.
5. **Railway:** el plan gratis no admite dominio propio y mostró “Sleeping” (no confirmado).

## Siguiente acción

`[manual: usuario]` — Reconstruir la imagen con `VITE_API_MODE=http`, `DEMO_ACCESS_CODE` de 16+
caracteres y una base sembrada; desplegar en Railway y abrir la URL con el código de contratista y el
del trabajador. Probar también un código inválido y la ausencia de código.

`[agente]` — T6: verificar el reset determinista desde dos estados sucios; después T7/T8: recorrido
E2E en navegador, Docker y despliegue conectado, registrando límites.

## Criterios de aceptación pendientes

- [x] Contenedor declarado con UI + API en el mismo origen.
- [x] Fallback de SPA sin capturar `/api/*`.
- [x] T2: sesión D16 en el cliente y panel de acceso.
- [x] T3: read model `/api/demo/*` para dashboard, faenas, trabajador y capacidades.
- [x] T4: aceptar, rechazar, cancelar y recuperar con versión, roles y DTO probados por HTTP.
- [x] T5: `/api/arrivals/sync` por ítem, idempotente por `local_id` y con conflicto visible.
- [ ] T4/T5: recorrido en navegador con IndexedDB, modo avión y recarga.
- [ ] T6: fixtures/reset determinista de demo.
- [ ] Build Docker y despliegue en Railway con `VITE_API_MODE=http`.
- [ ] Recorrido E2E en navegador registrado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/demo-e2e/PLAN.md y HANDOFF.md.
Acción manual: reconstruir con VITE_API_MODE=http, desplegar en Railway y recorrer la UI con códigos.
Acción de agente: T6 (reset determinista) y T7/T8 (recorrido E2E, Docker y despliegue conectado).
No declares E2E, canal real ni impacto sin evidencia. Mantén el P0 congelado y no toques main.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Read model: `app/backend/yunta/api/demo_projections.py` · rutas: `app/backend/yunta/api/demo_routes.py`
- Pruebas: `app/backend/tests/test_demo_read_model.py`,
  `app/backend/tests/test_demo_http_mutations.py`
- Demo publicada: <https://yunta-production.up.railway.app/>
- P0 y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Stack y despliegue: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Core: `docs/archive/backend-core/HANDOFF.md`
- Integración: `docs/guides/integracion-backend.md`
- Deuda: `BACKLOG.md` B-116, B-117, B-119 a B-124
