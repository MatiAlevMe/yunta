# HANDOFF — frontend-mvp

> **Archivado el 2026-12-06.** Prototipo P0 integrado en `develop` y operativo solo con
> `MockYuntaApiClient`. No se declara recorrido manual ni conexión HTTP real: ambos pendientes quedan
> como deuda B-115 y B-116 en `BACKLOG.md`.
>
> Máximo ~175 líneas. No es bitácora.

**Slug:** `frontend-mvp` · **Actualizado:** `2026-12-06` · **Sesión:** integración en `develop` y resolución de discrepancias
**Rama / base:** `feat/frontend-mvp` → integrada en `develop` (base `39f45c6`) · **Repositorio:** Yunta

## Objetivo

Construir el prototipo/frontend P0 en `app/web/` (React + Vite + TypeScript + Tailwind + `lucide-react`) con vistas de contratista, trabajador, captura local de llegada (`/terreno`) y zona futura separada, operando con fixtures sintéticos tipados alineados al contrato backend sin calcular verdad operacional ni usar estado optimista.

## Estado actual

- **Git:** rama `feat/frontend-mvp` sincronizada con `origin/develop` (`39f45c6`, ADR 0005 y `optimization-engine`) e integrada en `develop` sin tocar `app/backend/`, `optimization/`, `voice/`, `Dockerfile`, `docs/plans/`, `docs/decisions/`, `docs/archive/` ni otros slugs.
- **Implementación:** `app/web/` operativo en modo **mock local con datos sintéticos** (`MockYuntaApiClient`). **NO está conectado al backend real.**
- **Vistas implementadas:** Contratista (`ContractorView`), Trabajador (`WorkerView`), Terreno Offline con IndexedDB (`FieldOfflineView`) y Zona Futura separada (`FutureZoneView` rotulada `Futuro / no implementado / sin validez`).
- **Pendiente inmediato:** recorrido manual en navegador y futura conexión con `HttpYuntaApiClient` cuando el backend exponga los endpoints de dominio.
- **Pendiente de autorización:** push a `main`, despliegue público o cambios fuera de `app/web/` y `docs/work/frontend-mvp/`.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura y plan | Hecho | `PLAN.md` y `HANDOFF.md` creados y acotados |
| Scaffold e implementación | Hecho | `React 19 + Vite 6 + TS 5.8 + Tailwind 4 + lucide-react` |
| Verificación de build y humo HTTP | Hecho | `npm run typecheck`, `npm run build` y `vite preview` HTTP 200 |
| Integración con backend real | Pendiente | Bloqueada hasta que `app/backend/` implemente rutas de dominio |

## Completado en esta sesión

- Sincronizada rama local `develop` con `origin/develop` (`d02b4b5`) y abierta `feat/frontend-mvp`.
- Creados `docs/work/frontend-mvp/PLAN.md` y `HANDOFF.md`.
- Creado scaffold `app/web/` con `npm install` autorizado por Gabriel (85 paquetes, 0 vulnerabilidades).
- Definidos contratos tipados (`src/contracts/types.ts`, `formatters.ts` con packs `cl` y `lab` D21), fixtures deterministas `W01`–`W09` y Faenas A/B, adaptador `MockYuntaApiClient` con latencia simulada y sin estado optimista, cliente `HttpYuntaApiClient` listo para `/api/*` y cola persistente IndexedDB (`src/offline/arrivalQueue.ts`).
- Implementados componentes accesibles y las 4 vistas sin `RESERVADA` ni `POST /api/demo/reset`.

- Resuelto conflicto en `docs/README.md` conservando los 3 slugs activos (`mvp-cuadrillas`, `optimization-engine`, `frontend-mvp`) y sin reintroducir `seleccion-proyecto` archivado (ADR 0005).
- Corregidos en `mockAdapter.ts` el estado `FILLED_OTHER` en `waitlist` ante doble compromiso y el aislamiento de errores por ítem en `syncArrivals`.

**No se tocó:** `app/backend/`, `optimization/`, `voice/`, `Dockerfile`, `docs/plans/`, `docs/decisions/`, `docs/archive/`, `docs/work/mvp-cuadrillas/`, `docs/work/optimization-engine/` ni `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `node -v` / `npm -v` | `v24.19.0` / `11.17.0` |
| `npm install` (en `app/web/`, autorizado) | Exit 0; 85 paquetes instalados, 0 vulnerabilidades |
| `npm run typecheck` (`tsc -b --noEmit`) | Exit 0; sin errores tras último cambio |
| `npm run build` (`tsc -b && vite build`) | Exit 0; `dist/index.html` (0.49 kB), CSS (24.20 kB), JS (328.78 kB) en 3.73 s |
| Smoke test `vite preview --host 127.0.0.1 --port 4174` | Exit 0; `HTTP_STATUS=200`, `HAS_TITLE=True` |
| Búsqueda `RESERVADA` y `/api/demo/reset` en `app/web/src/` | 0 coincidencias |
| `git status --short` tras build | Árbol limpio (`dist/` y `node_modules/` ignorados) |

**No verificado:** recorrido manual interactivo de las 4 vistas en navegador real, persistencia real de IndexedDB tras recarga en dispositivo móvil (`/terreno`), integración HTTP contra `app/backend/` (actualmente solo expone `GET /api/salud`), ni compilación dentro de `Dockerfile`.

## Problemas conocidos y bloqueos

1. `app/backend/yunta/main.py` solo expone `GET /api/salud`; el frontend opera con `MockYuntaApiClient` y no debe declararse conectado al backend todavía.
2. El recorrido manual visual y de teclado en navegador queda pendiente para verificación humana con `npm run dev`.

## Siguiente acción

`[manual: usuario]` — Ejecutar `cd app/web; npm run dev` en local y recorrer en navegador las 4 vistas (Contratista, Trabajador `W01`–`W09`, Terreno Offline con modo avión y recarga, y Zona Futura) para validar flujo y accesibilidad.

`[agente]` — Cuando `app/backend/` publique OpenAPI y los endpoints `/api/dashboard`, `/api/faenas`, `/api/workers/me/assignments`, `/api/assignments/*` y `/api/arrivals/sync`, conectar `HttpYuntaApiClient` (`VITE_API_MODE=http`) y probar el flujo E2E real.

## Criterios de aceptación pendientes

- [x] `app/web/` creado con React + Vite + TS + Tailwind + `lucide-react` y compilando sin errores.
- [x] Vistas Contratista, Trabajador, Terreno Offline y Zona Futura implementadas sin estado optimista.
- [x] `npm run typecheck`, `npm run build` y smoke test HTTP 200 registrados en este handoff.
- [ ] Recorrido manual en navegador validado por humano (`npm run dev`).
- [ ] Integración real con `app/backend/` verificada cuando existan los endpoints de dominio.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug correspondiente (`frontend-mvp`).
Acción manual: recorrer en navegador local (`cd app/web && npm run dev`) las vistas Contratista, Trabajador, Terreno Offline y Zona Futura.
Acción de agente: cuando el backend exponga los endpoints de dominio y OpenAPI, probar `VITE_API_MODE=http` con `HttpYuntaApiClient` y verificar E2E real.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
- Decisiones: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`, `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`, `docs/decisions/0004-alcance-ampliado-por-etapas.md`
- Contrato backend candidato: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
