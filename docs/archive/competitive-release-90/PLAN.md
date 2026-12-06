# PLAN — `competitive-release-90`

Rama de trabajo: `feat/competitive-release-90` (desde `origin/develop`).
Responsable de rol: Equipo integral de arquitectura, optimización OR, backend, agentes, frontend, QA y DevOps.

## 1. Problema y alcance

Integrar en Yunta, de extremo a extremo sobre el `origin/develop` más reciente (con sesión por cookie `HttpOnly` de ADR 0006), los motores matemáticos (F05, F07, F08/F14), el motor de confianza/evidencia/prueba (F09/F10/F13/Croma), los agentes conversacionales cerrados (`smart_profile`, `smart_filter`, `smart_enrichment`), el benchmark discreto de impacto F15 bajo CRN (`15_Simulacion_Impacto.md`) y el soporte PWA offline real con recarga de navegador (`sw.js` + IndexedDB).

## 2. Fuera de alcance y guardas

- No activar políticas fuera de P0 (`OPTIMIZED_WAVES_ENABLED`, `WHAT_IF_APPLY_ENABLED`, `LLM_ENABLED`, `BACKGROUND_JOBS_ENABLED`, `CROMA_ENABLED`) en producción ni modificar `main` / `origin/develop` sin aprobación explícita.
- No fabricar métricas ni presentar resultados sintéticos F15 como piloto de campo real.
- Mantener `FIFO_COMPATIBLE` (ADR 0003 D1) y consentimiento explícito del trabajador en todo momento.

## 3. Tareas verificables

1. Consolidar backend F02–F16 + migración `007_agents.sql` + propuesta `ADR 0007` sobre `origin/develop` manteniendo login por cookie, CSRF (`same_origin_guard`) y rate limiting de login (`429`).
2. Completar simulación discreta F15 (`optimization/simulation/`) con 10 escenarios (`oracle`, `tuning`, `holdout`), 6 políticas (`B0`, `B1`, `B2`, ablaciones y `B2_transport`), 100 réplicas bajo CRN, bootstrap pareado IC 95% y pruebas obligatorias S01–S13.
3. Integrar UI web (`app/web/`) con cookie-auth (`credentials: 'same-origin'`), `sw.js` para recarga offline real y vistas operacionales (`Contratista`, `Inteligencia`, `Confianza`, `Simulación F15`, `Trabajador`, `Terreno Offline`, `Futuro`).
4. Verificar E2E real en navegador Chromium/Edge headless (login cookie, recarga offline real con Service Worker + IndexedDB + sync única, descarga CSV, 0 errores 5xx/consola) y suites completas de pruebas.

## 4. Riesgos

- Divergencia entre estado de migraciones y UI: mitigado mediante pruebas automáticas de migraciones `[1..7]` y contrato `/openapi.json`.
- Pérdida de estado visual tras recarga offline con cookie `HttpOnly`: mitigado mediante `sw.js` (sin cachear `/api/*`) y respaldo UI no secreto en `sessionStorage` limpio ante `401/403` y logout.
