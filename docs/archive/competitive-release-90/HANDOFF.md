# HANDOFF — `competitive-release-90`

- **Rama:** `develop` (merge `7876400` desde `feat/competitive-release-90`, base `origin/develop` `c8a9707`)
- **Responsable:** Integración end-to-end (arquitectura, OR, backend, agentes, frontend, QA)
- **Estado:** Cerrado el 2026-12-06; integrado en `develop` y desplegado.

## 1. Qué quedó implementado

- **Backend consolidado (`app/backend/yunta/`):**
  - Preservada autenticación demo por cookie `HttpOnly` + `same_origin_guard` CSRF (`ADR 0006`) y añadido `_LoginRateLimiter` por ventana deslizante (`429 RATE_LIMITED`).
  - Integrados `YoeOptimizerAdapter` (solver MILP real vía `prepare -> solve -> validate_plan`, eliminando el eco previo), Smart Recovery (`F07`), What-If diagnóstico/económico/aplicación guardada (`F08/F14`), Confianza/Proof/Croma fail-closed (`F09/F10/F13`), Agentes F02–F04 (`api/agents_routes.py`), trabajador en segundo plano y exportación CSV neutralizada contra inyección de fórmulas.
  - Migración `007_agents.sql` agregada limpiamente sobre `006_auth.sql` (`EXPECTED_VERSIONS = [1..7]`) y propuesta `docs/decisions/0007-extensiones-operacionales-por-bandera.md` con todas las banderas en `false` por defecto.
- **Benchmark discreto F15 (`optimization/simulation/`):**
  - Implementados `engine.py`, `metrics.py`, `report.py`, `world.py`, `policies.py`, `config.json`, `__main__.py` y `optimization/tests/test_simulation.py` (S01–S13).
  - Corrida de 100 réplicas estocásticas (`5,406` corridas, `seed=20261206`) en `optimization/simulation/artifacts/latest/`: `B0_manual` 38.29% -> `B1_digital` 65.62% -> `B2_yunta` 71.67% (`+33.38 pp` vs manual, `+6.04 pp` vs digital; `0` violaciones de invariantes; oráculo `adversarial_2x4`: 4/4 vs 2/4 FIFO).
- **Frontend HTTP + Offline (`app/web/`):**
  - Mantiene login por cookie (`credentials: 'same-origin'`), suma `public/sw.js` + fallback de UI no secreto para recarga offline real (`Terreno (Offline)`), guía colapsable de demo, `Prellenar Crear Faena` desde Smart Filter y vistas `Inteligencia`, `Confianza` y `Simulación F15`.

## 2. Verificación ejecutada

- Suite unificada (`app/backend/tests`, `optimization/tests`, `tests/test_voice.py -k "not live"`): `197 passed, 3 deselected, 29 subtests passed` (`optimization/tests`: `65 passed`, incluyendo S01–S13; `app/backend/tests`: `128 passed` verificados de forma independiente).
- Benchmark F15: `5,406` corridas (`100` réplicas CRN, `0` violaciones de invariantes).
- Frontend: `npm run typecheck` y `VITE_API_MODE=http npm run build` exit `0`.
- E2E Edge headless contra Uvicorn live: login cookie, Service Worker `sw.js`, Smart Filter -> Prellenar, CSV HTTP 200, F05, TrustCard, Simulación F15, captura offline en IndexedDB, `page.reload()` offline preservando cola y sync `SYNCED` (`0` errores 5xx / consola post-login).

- Arranque puro con `app/backend/requirements.txt` (sin extras dev) + migración incremental `001..006` -> `007_agents.sql` sin pérdida de datos (`aplicadas: 7`, `/api/salud`, `/openapi.json` y `/sw.js` `200`).
- **Docker:** daemon local no activo en este equipo Windows; la imagen se construye directamente desde `Dockerfile` en Railway (`VITE_API_MODE=http`).

## 3. Bloqueos y límites

- `OPTIMIZED_WAVES_ENABLED`, `WHAT_IF_APPLY_ENABLED`, `LLM_ENABLED`, `BACKGROUND_JOBS_ENABLED` y `CROMA_ENABLED` permanecen apagadas por defecto hasta aprobación de `ADR 0007`.
- Promover a `main` requiere autorización explícita y pull request (`AGENTS.md` §5 y §7).
- Antes de una demo limpia sobre la base desplegada en Railway, reiniciar con `python -m yunta.demo --db /data/demo.sqlite reset --yes` desde shell one-off o recrear volumen con `DEMO_SEED_IF_EMPTY=true` y `DEMO_PASSWORD_*` definidos.

## 4. Cierre

- **Cerrado:** 2026-12-06. Motores, agentes, benchmark F15 y PWA están integrados en `develop` y el
  despliegue corre con las migraciones aplicadas.
- **Deuda trasladada a `BACKLOG.md`:** B-137 (ratificar el ADR 0007 y decidir el PR a `main`).
- **Límite vigente:** las banderas del ADR 0007 siguen en `false` por defecto; nada de lo integrado se
  presenta como activo en producción.
