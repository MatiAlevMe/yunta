# HANDOFF — demo-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `demo-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** T4+T5 · mutaciones HTTP y llegadas offline
**Rama / base:** `feat/demo-e2e-http` desde `origin/develop` (`b1597b9`) · **Repositorio:** `yunta`

## Objetivo

Servir la UI y la API en un solo origen y convertir el prototipo mock en una demo navegable con datos
del Core, fixtures reiniciables y recorrido repetible. No reabre el P0 ni integra canal, voz, Croma,
Firecrawl o scraping.

## Estado actual

- **Git:** rama local `feat/demo-e2e-http`, creada desde `origin/develop` (`b1597b9`); sin merge a
  `develop` ni publicación en `origin`.
- **Docker:** `Dockerfile` multi-stage. `node:22-slim` compila `app/web`; `python:3.14-slim` sirve la
  API y copia `dist` a `/srv/web` con `WEB_DIST=/srv/web` (`VITE_API_MODE=mock` por defecto hasta T8;
  usar `--build-arg VITE_API_MODE=http` para modo HTTP).
- **API de lectura (T3):** `/api/demo/dashboard`, `/api/demo/faenas`, `/api/demo/faenas/{id}`,
  `/api/demo/workers/{id}/assignments` y `/api/demo/capabilities` (`offline_arrivals` actualizado a
  `LIVE_UNVERIFIED` / `sqlite-sync-http`).
- **Mutaciones alineadas (T4):** `POST /api/assignments/{id}/{accept,decline,cancel,waitlist}` y
  `POST /api/faenas/{id}/recover` con `expected_version` / `expected_faena_version`, idempotencia,
  cancelación por contratista (motivo >= 3 chars + confirmación explícita) y por trabajador (`SI CANCELO`),
  respetando `extra="forbid"` y derivación de actor solo desde `X-Demo-Access` (C12).
- **Llegadas offline (T5):** `POST /api/arrivals/sync` sobre `arrivals.sync_batch` con replay
  idempotente por `local_id`, aislamiento por ítem, rechazo de época antigua (`demo_run_id`) y
  reporte de `CONFLICT` sin sobrescribir asignaciones canceladas ni duplicadas.
- **Frontend:** `HttpYuntaApiClient` alinea payloads estrictos, corrige el rol de acceso en cancelación
  de contratista, normaliza `AssignmentRecord`, permite enviar ofertas desde `ContractorView` en HTTP,
  elegir transporte y opt-in a lista de espera en `WorkerView`, y sincronizar `/terreno` contra
  `/api/arrivals/sync`.
- **Guarda D23 bajo `WEB_DIST`:** el fallback SPA de `main.py` devuelve `404` también en
  `/static/audio` y `/static/audio/*`.
- **Pruebas:** 106 pasan en `app/backend/tests`, 6 en `tests/test_voice.py -k "not live"` y 52 (+29
  subtests) en `optimization/tests`.

## Completado en esta sesión

- `app/backend/yunta/services/assignments.py`: `expected_version` e idempotencia en `accept`/`decline`/`cancel`,
  cancelación por `CONTRACTOR`/`SYSTEM` con motivo obligatorio y `join_waitlist`.
- `app/backend/yunta/services/arrivals.py`: `actor_type` opcional en `checkin` y lote `sync_batch`.
- `app/backend/yunta/api/{schemas,routes,demo_routes}.py` y `main.py`: rutas `/waitlist`, `/recover`,
  `/arrivals/sync`, capacidad `offline_arrivals` honesta y guarda `404` de `/static/audio/*` con `WEB_DIST`.
- `app/web/src/api/client.ts` y vistas `ContractorView.tsx`, `WorkerView.tsx`, `FieldOfflineView.tsx`:
  payloads estrictos, acceso por rol en cancelación, oferta en UI HTTP, selector de transporte y opt-in
  a lista de espera.
- `app/backend/tests/test_demo_e2e_http.py`: 4 pruebas E2E HTTP cubriendo T4, T5, OpenAPI y D13/D23.

**No se tocó:** migraciones `001`–`004`, invariantes SQL, `voice/`, canal live, `optimization/`,
`Dockerfile`, Railway, Meta, `develop`, `main` ni datos reales.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q app/backend/tests` | **106 pasan**, 1 aviso de Starlette |
| `pytest -q tests/test_voice.py -k "not live"` | **6 pasan**, 1 deseleccionada |
| `pytest -q optimization/tests` | **52 pasan**, 29 subtests pasan |
| `npm run typecheck` (`app/web`) | Exit 0 |
| `npm run build` (`mock`) y `VITE_API_MODE=http npm run build` | Exit 0 en ambos |
| Smoke mismo origen Uvicorn (`WEB_DIST=app/web/dist`, `DEMO_SEED_IF_EMPTY=true`) | `/` y `/terreno` 200; `/api/salud` 200 (`SEMBRADA`, sin secretos); `/api/demo/dashboard` 401 sin código / 200 con `<secreto>-C`; oferta 201; aceptación 200; espera 200; cancelación contratista 200; recover 200 (`W04`); `/api/arrivals/sync` (`SYNCED` + `CONFLICT`); `/api/voice/health`, `/static/audio/demo.mp3` y `GET /api/demo/reset` 404 |
| Build Docker local | **No verificado** |
| Navegador real con `VITE_API_MODE=http` | **No verificado** (solo build y smoke HTTP) |
| Railway | **No verificado** |

## Problemas conocidos y bloqueos

1. **Código del trabajador:** sigue atado al worker seleccionado; cambiar de trabajador en `WorkerView`
   exige actualizar el código de trabajador en “Acceso demo”.
2. **Reset de demo (T6):** sigue siendo CLI protegido (`yunta.demo`), sin endpoint HTTP (D13).
3. **Recorrido en navegador (T7) y despliegue (T8):** falta probar el recorrido interactivo en
   navegador real (incluyendo IndexedDB offline + recarga) y verificar Docker/Railway.

## Siguiente acción

`[manual: usuario]` — Revisar y aprobar el merge de `feat/demo-e2e-http` a `develop`, o ejecutar el
build `VITE_API_MODE=http` en navegador real (`WEB_DIST=app/web/dist`, `DEMO_ACCESS_CODE` de 16+
caracteres y `DEMO_SEED_IF_EMPTY=true`) para verificar visualmente ofertas, mutaciones y `/terreno`.

`[agente]` — Tras autorización de merge a `develop`, abordar T6 (evidencia de reset determinista desde
dos estados sucios), T7 (guion E2E en navegador) y T8 (Docker + despliegue autorizado en Railway).

## Criterios de aceptación pendientes

- [x] Contenedor declarado con UI + API en el mismo origen.
- [x] Fallback de SPA sin capturar `/api/*` ni `/static/audio/*`.
- [x] T2: sesión D16 en el cliente y panel de acceso.
- [x] T3: read model `/api/demo/*` para dashboard, faenas, trabajador y capacidades.
- [x] T4: aceptar, rechazar, cancelar (trabajador y contratista), espera y recuperar vía HTTP.
- [x] T5: llegadas offline contra `/api/arrivals/sync` con idempotencia y conflictos visibles.
- [ ] T6: fixtures/reset determinista de demo verificado en entorno de demo.
- [ ] Build Docker y despliegue en Railway verificados (T8).
- [ ] Recorrido E2E en navegador registrado (T7).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/demo-e2e/PLAN.md y HANDOFF.md.
Estado: T1–T5 completos y verificados en rama local feat/demo-e2e-http (sin merge a develop).
Acción manual: aprobar integración en develop y/o probar VITE_API_MODE=http en navegador real.
Acción de agente: completar T6 (reset determinista), T7 (E2E navegador) y T8 (Docker/Railway).
No declares E2E en navegador, canal real ni despliegue sin evidencia. Mantén P0 congelado y no toques main.
```

## Referencias

- Plan: `PLAN.md`
- Mutaciones y sync: `app/backend/yunta/api/routes.py`, `schemas.py`, `services/{assignments,arrivals}.py`
- Cliente web: `app/web/src/api/client.ts` y vistas `ContractorView`, `WorkerView`, `FieldOfflineView`
- Pruebas: `app/backend/tests/test_demo_e2e_http.py`, `test_demo_read_model.py`, `test_web_static.py`
- P0 y arquitectura: `docs/plans/2026-12-05-mvp-cuadrillas.md`, `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Deuda: `BACKLOG.md` B-116, B-117, B-119 a B-124
