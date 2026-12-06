# Yunta — Checklist Competitivo de Release (`feat/competitive-release-90`)

> **Separación honesta:** Todos los datos, trabajadores, faenas y resultados económicos mostrados en la demo y en F15 son **sintéticos y reproducibles**. Ninguna métrica representa piloto de campo real ni validación legal oficial.

## 1. Matriz de madurez M0–M5

| Capacidad | Madurez | Evidencia verificable |
|---|---|---|
| Núcleo transaccional de cupos, FIFO y consentimiento explícito (`D1`, `F01`, `F06`) | **M5** | `app/backend/yunta/services/assignments.py`, migraciones `001`–`007`, E2E HTTP y navegador |
| Autenticación demo por cookie `HttpOnly`, CSRF `Origin` y rate limit `429` (`ADR 0006`) | **M5** | `auth_routes.py`, `main.py` (`same_origin_guard`), `LoginPanel.tsx`, `test_auth.py`, `test_full_system_ready.py` |
| Motor matemático multifaena (`F05`) sin eco (`YoeOptimizerAdapter.propose()`) | **M5** | `yunta/engines/optimizer_adapter.py` -> `yunta_opt`, `/api/optimization/*`, UI `Inteligencia`, E2E |
| Smart Recovery dinámico (`F07`) con cola de espera y ventana de continuidad | **M5** | `yunta/services/recovery.py`, `engines/recovery_adapter.py`, `/api/faenas/{id}/recovery-plan`, UI y E2E |
| What-If prescriptivo, economía y aplicación guardada por bandera (`F08`/`F14`) | **M5** | `yunta/engines/what_if_adapter.py`, `ADR 0007` (`WHAT_IF_APPLY_ENABLED=false` por defecto), aritmética `Decimal`, UI `Inteligencia` |
| Confianza, Evidencia, Cadena Proof v1->v2 y Croma fail-closed (`F09`/`F10`/`F13`) | **M4–M5** | `yunta/engines/confidence_adapter.py`, PII guard local, `/api/evidence/*`, `/api/proof/*`, `/api/trust-card/*`, UI `Confianza` (Croma live requiere `CROMA_API_KEY`) |
| Agentes cerrados `es`/`ht`: Smart Profile (`F02`), Smart Filter (`F03`), Smart Enrichment (`F04`) | **M5** | `yunta/agents/`, `/api/agents/*`, `ContractorAgentsPanel.tsx` (+ Prellenar Crear Faena); entrevista de trabajador exclusivamente por WhatsApp |
| Terreno Offline real con IndexedDB y recarga sin red (`F12`/`F16`) + Export CSV seguro | **M5** | `app/web/public/sw.js`, `arrivalsStore.ts`, `FieldOfflineView.tsx`, neutralización `=+-@` en CSV, Edge offline reload E2E |
| Benchmark discreto de impacto F15 con CRN, tuning/holdout y S01–S13 | **M5** | `optimization/simulation/`, `optimization/simulation/artifacts/latest/`, `test_simulation.py` (S01–S13), UI `Simulación F15` |
| Canales WhatsApp y Voz (`es`/`ht`) bajo bandera `D23` | **M3** | `yunta/integrations/` y tests sin red; pruebas live externas pendientes de credenciales Meta/ElevenLabs (`B-010`/`B-124`) |

## 2. Evidencia de impacto F15 (`100` réplicas estocásticas, `5,406` corridas, `seed=20261206`)

KPI primario basado únicamente en verdad de terreno (`FINISH / jornadas requeridas`):

| Política | Cobertura efectiva | Viajes improd./corrida | Min admin/corrida | Contribución neta media (CLP) | Violaciones invariante |
|---|---:|---:|---:|---:|---:|
| `B0_manual` | 38.29% | 0.56 | 70.75 | 105,994 | 0 |
| `B1_digital` | 65.62% | 0.29 | 16.18 | 181,149 | 0 |
| `B2_no_recovery` | 58.26% | 0.27 | 15.43 | 161,236 | 0 |
| `B2_no_global` | 69.95% | 0.32 | 18.56 | 193,144 | 0 |
| `B2_yunta` | **71.67%** | 0.32 | 18.82 | **197,906** | **0** |
| `B2_transport` (recurso extra separado) | **81.98%** | 0.39 | 21.40 | **207,737** | **0** |

- **Comparación pareada `overall` (IC 95% bootstrap):** `B2_yunta vs B0_manual` = **+33.38 pp** (`+87.17%` rel., concluyente); `B2_yunta vs B1_digital` = **+6.04 pp** (`+9.21%` rel., concluyente); `B2_yunta vs B2_no_recovery` = **+13.41 pp** (concluyente); `B2_transport vs B2_yunta` = **+10.31 pp** (separa ganancia algorítmica de inversión física en bus).
- **Split `holdout`:** `B2_yunta vs B0_manual` = **+31.31 pp**, `B2_yunta vs B1_digital` = **+5.15 pp**, `B2_yunta vs B2_no_recovery` = **+13.93 pp**; `B2_yunta vs B2_no_global` = `-0.14 pp` (inconclusivo en cohortes holdout sin contienda severa, reportado con transparencia).
- **Oráculo adversarial 2x4 (`adversarial_2x4`):** `B0_manual` 2/4 (50%), `B1_digital` 2/4 (50%), `B2_no_global` 2/4 (50%), **`B2_yunta` 4/4 (100%)**.

## 3. Guion de demo en vivo (90 segundos)

1. **Login (`0:00–0:10`):** Ingresar como `contratista` vía cookie `HttpOnly` (`LoginPanel`).
2. **Demanda + Smart Filter (`0:10–0:25`):** En `Contratista`, ejecutar Smart Filter en lenguaje natural, pulsar *Prellenar Crear Faena* y publicar faena nueva + descargar roster CSV.
3. **Inteligencia OR + What-If (`0:25–0:45`):** En `Inteligencia`, correr `F05` global multifaena, revisar costo de oportunidad y evaluar ROI de escenario What-If (`Decimal`, con aplicación guardada por `ADR 0007`).
4. **Recuperación F07 + Terreno Offline real (`0:45–1:10`):** En `Trabajador`, confirmar/cancelar explícitamente para disparar `F07`; luego en `Terreno (Offline)`, capturar llegada sin conexión, recargar la página estando offline (`sw.js`) y reconectar para sincronización idempotente única.
5. **Evidencia y Benchmark F15 (`1:10–1:30`):** Mostrar `Confianza` (cadena Proof versionada, tarjeta sin score único, límite honesto Croma) y `Simulación F15` (`5,406` corridas CRN, `0` violaciones de invariantes).

## 4. Evidencia de verificación

- **Suite unificada (`app/backend/tests`, `optimization/tests`, `tests/test_voice.py -k "not live"`):** `197 passed, 3 deselected, 29 subtests passed`.
- **Backend aislado (`cd app/backend && pytest -q tests`):** `158 passed` en la verificación actual.
- **Simulación & OR (`optimization/tests`):** `65 passed, 29 subtests passed` (incluye S01–S13).
- **Frontend (`app/web`):** `npm run typecheck` y `VITE_API_MODE=http npm run build` exit `0` con `dist/sw.js`.
- **CLI demo (`yunta.demo reset --yes`, `smoke`, `inspect`):** `{"estado": "OK", "violaciones": []}`.
- **Navegador real (Microsoft Edge headless sobre Uvicorn live + `app/web/dist`):** flujo completo `trabajador` + `contratista` por cookie `HttpOnly`, Service Worker activo, Smart Filter + `Prellenar Crear Faena`, descarga CSV HTTP `200`, solver `F05`, `TrustCard`, `Simulación F15`, captura offline en IndexedDB, recarga `page.reload()` estando offline con cola persistente y sincronización `SYNCED` al reconectar (`0` errores post-login / HTTP 5xx).
