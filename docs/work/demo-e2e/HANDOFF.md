# HANDOFF — demo-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `demo-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** contenedor único con UI + API
**Rama / base:** `feat/demo-e2e` desde `develop` · **Repositorio:** `yunta`

## Objetivo

Servir la UI y la API en un solo origen y convertir el prototipo mock en una demo navegable con datos
del Core, fixtures reiniciables y recorrido repetible. No reabre el P0 ni integra canal, voz, Croma,
Firecrawl o scraping.

## Estado actual

- **Git:** `feat/demo-e2e` integrada en `develop` (`58e05c7`); `develop` local sincronizado con
  `origin/develop` (`3173257`). La rama no se publica.
- **Docker:** `Dockerfile` multi-stage. `node:22-slim` compila `app/web`; `python:3.14-slim` sirve la
  API y copia `dist` a `/srv/web` con `WEB_DIST=/srv/web`.
- **API:** `create_app` monta `/assets`, `/` y un fallback de SPA al final, después de `/api/salud`.
  Las rutas `/api/*` y `/docs` conservan prioridad; un `/api/*` desconocido devuelve 404.
- **Configuración:** `Settings.web_dist` se lee de `WEB_DIST`; vacío en local/tests, por lo que la UI
  no se monta y las pruebas no cambian de comportamiento.
- **Acceso demo:** `origin/develop` incorporó D16; los códigos se derivan de `DEMO_ACCESS_CODE`
  (`<secreto>-C`, `<secreto>-W01`…) y `DEMO_SEED_IF_EMPTY` siembra una base vacía. La UI todavía no
  tiene dónde ingresar el código.
- **Pruebas:** 99 pasan tras integrar `origin/develop`; dos nuevas cubren UI + API en el mismo origen
  y la ausencia de `WEB_DIST`.
- **Frontend:** sigue en modo `mock` por defecto. `VITE_API_MODE=http` no está verificado contra el
  Core; la brecha está en `PLAN.md`, no oculta.
- **Archivo relacionado:** `optimization-engine`, `smart-recovery-engine`, `motor-confianza`,
  `what-if-descriptivo-economico`, `channels-voice` y `whatsapp-core-e2e` se archivaron el mismo día;
  su integración o prueba live quedó en `BACKLOG.md` (B-119 a B-124).

## Completado en esta sesión

- `Dockerfile` reemplazado por build multi-stage con `VITE_API_MODE` como build arg (default `mock`).
- `app/backend/yunta/config.py`: `web_dist` opcional desde `WEB_DIST`.
- `app/backend/yunta/main.py`: estáticos, index y fallback de SPA sin capturar la API.
- `app/backend/tests/test_web_static.py`: contrato de mismo origen y fallback.
- `app/web/README.md` y `app/backend/README.md`: estado real, requisitos y variables.
- `BACKLOG.md`, `docs/README.md` y `docs/work/demo-e2e/`: índice y deuda actualizados.

**No se tocó:** `app/web/src/`, `voice/`, dominio, migraciones, `optimization/`, canal real, Railway,
Meta, `main` ni datos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `npm run build` en `app/web` (Node v22.23.2, npm 10.9.8) | Exit 0; `dist/index.html` 0.49 kB, CSS 24.20 kB, JS 329.11 kB |
| Uvicorn con `WEB_DIST=app/web/dist`, Python 3.14.6 | `/` 200 HTML con título Yunta; `/api/salud` 200 JSON; `/api/noexiste` 404; `/docs` 200; `/openapi.json` 200; `/assets/index-BFnxtLaL.js` 200; `/cualquier/ruta` 200 HTML |
| `.venv/bin/python -m pytest -q tests` tras integrar `origin/develop` | **99 pasan**, 1 aviso de obsolescencia de Starlette |
| `test_web_static.py` | 2 pasan: mismo origen y `WEB_DIST` vacío |
| Build Docker local | **No verificado**: Docker Desktop con daemon apagado (`docker info` falla) |
| UI en `VITE_API_MODE=http` | **No verificado**: faltan sesión, DTO y rutas de escritura |
| Railway | **No verificado**: no se desplegó esta rama |

## Problemas conocidos y bloqueos

1. El cliente HTTP no envía `X-Demo-Access`; sin eso toda ruta autenticada responde 401. Los códigos
   ahora se derivan de `DEMO_ACCESS_CODE` (D16), así que la UI debe recibir el código y no asumir `DEMO-C`.
2. El DTO del Core no coincide con `DashboardSnapshot`/`FaenaDetail`/`WorkerAssignmentsResponse`.
3. No existe `/api/workers/me/assignments`, `/api/arrivals/sync` ni `/api/faenas/{id}/recover`.
4. La cancelación por contratista no existe en el Core; `cancel` exige rol `WORKER`.
5. `AcceptRequest`/`CancelRequest` son más estrictos que el payload del cliente.
6. `PayUnit` (`JOURNEY/HOUR/UNIT` vs `JORNADA/HORA/TRATO`) y campos de perfil no persistidos.
7. El reinicio de demo es CLI (`yunta.demo`), no endpoint HTTP.
8. El plan gratis de Railway no admite dominio propio y mostró “Sleeping” (no confirmado).

## Siguiente acción

`[manual: usuario]` — Desplegar `feat/demo-e2e` en Railway o local con Docker Desktop, con
`DEMO_ACCESS_CODE` de 16+ caracteres y `DEMO_SEED_IF_EMPTY=true` si el volumen está vacío, y comprobar
`GET /`, `GET /api/salud` (`siembra_demo`) y `GET /api/capabilities` con el código derivado. Confirmar
que la UI se sirve en `mock` mientras el E2E HTTP no esté cerrado.

`[agente]` — Implementar T2 y T3 del `PLAN.md`: sesión de demo en el cliente HTTP y read model
`/api/demo/*` para dashboard, faenas y trabajador, con pruebas de contrato. Después T4/T5.

## Criterios de aceptación pendientes

- [x] Contenedor declarado con UI + API en el mismo origen.
- [x] Fallback de SPA sin capturar `/api/*`.
- [x] Pruebas del Core verdes con `WEB_DIST` vacío.
- [ ] Build Docker verificado en local o Railway.
- [ ] UI servida desde la URL pública.
- [ ] Sesión de demo y DTO reconciliados.
- [ ] Aceptación, cancelación y recuperación desde la UI.
- [ ] Llegadas offline contra `/api/arrivals/sync`.
- [ ] Recorrido E2E y reinicio determinista registrados.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/demo-e2e/PLAN.md y HANDOFF.md.
Acción manual: desplegar feat/demo-e2e y verificar GET / y GET /api/salud.
Acción de agente: implementar T2 (X-Demo-Access) y T3 (read model /api/demo/*) con pruebas.
No declares E2E HTTP ni canal real sin evidencia. Mantén el P0 congelado y no toques main.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- P0 y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Stack y despliegue: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Core: `docs/archive/backend-core/HANDOFF.md`
- Frontend: `docs/archive/frontend-mvp/HANDOFF.md`
- Integración: `docs/guides/integracion-backend.md`
- Contrato: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Deuda: `BACKLOG.md` B-116, B-117, B-119 a B-121
