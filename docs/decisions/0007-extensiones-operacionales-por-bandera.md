# ADR 0007 — Extensiones operacionales por bandera de características (`feature flags`)

- **Estado:** Aceptada el 2026-12-06 por coordinación documental (Matías), sin activar ninguna bandera.
  La ratificación del equipo y la autorización para activar una extensión quedan pendientes y se
  resuelven en el momento, con las pruebas de la columna «Garantía obligatoria».
- **Fecha:** 2026-12-06
- **Relación con ADRs previos:** Extiende [ADR 0003](0003-arquitectura-mvp-cuadrillas.md), [ADR 0004](0004-alcance-ampliado-por-etapas.md) y [ADR 0006](0006-autenticacion-demo.md) sin alterar el contrato base `FIFO_COMPATIBLE` (`D1`).

## Contexto

Los motores matemáticos y de análisis (`optimization/yunta_opt/`, `optimization/yunta_what_if/`, `optimization/yunta_confianza/`) y los agentes conversacionales (F02/F03/F04/F08) requieren pasar de modo de solo diagnóstico a flujos operacionales gobernados sin romper:

1. La regla de consenso y consentimiento explícito del trabajador (`ACCEPTANCE_RECEIPT`, sin auto-confirmación).
2. La política por defecto `FIFO_COMPATIBLE` (`D1`) como baseline y fallback automático.
3. El control humano y revalidación de snapshot antes de ejecutar intervenciones prescriptivas o externas.

## Decisión

Mantener todas las capacidades avanzadas **implementadas y probadas**, pero **apagadas por defecto (`false` / fail-closed)** mediante banderas explícitas de entorno:

| Bandera | Default | Alcance operacional | Garantía obligatoria |
|---|---|---|---|
| `OPTIMIZED_WAVES_ENABLED` | `false` | Despacho controlado de propuestas F05 (`POST /api/optimization/proposals/dispatch`) | Revalidación de snapshot, capacidad y consentimiento explícito; fallback a `FIFO_COMPATIBLE` (`offer-batch`). |
| `WHAT_IF_APPLY_ENABLED` | `false` | Aplicación humana de escenarios What-If (`POST /api/scenarios/{id}/apply`) | Requiere `approve=true`, `expected_version`, `expected_snapshot_hash` (`409 STALE_SNAPSHOT`) e idempotencia; no altera cupos confirmados ni realiza pagos automáticos. |
| `LLM_ENABLED` | `false` | Asistencia LLM en extracción conversacional (`Smart Profile`, `Smart Filter`, `Smart Enrichment`) | Fallback determinista local sin inventar campos; requiere confirmación explícita del usuario antes de persistir cambios de perfil. |
| `BACKGROUND_JOBS_ENABLED` | `false` | Ciclo autónomo de expiración de ofertas, reintentos Smart Recovery y drenaje de `outbox` | Ejecución idempotente por intervalos (`JOBS_POLL_SECONDS`), además de invocación explícita en CLI/API. |
| `CROMA_ENABLED` | `false` | Consultas normativas reales contra `https://api.croma.run` (`F09`) | Requiere `CROMA_API_KEY`; bloquea localmente consultas con PII (RUT, correos, teléfonos). |

## Consecuencias

- La aceptación de este ADR no activa ninguna bandera: todos los valores por defecto siguen en `false`.
- Ninguna extensión altera la política productiva vigente mientras su bandera permanezca en `false`.
- El entorno de pruebas y demostración controlada puede habilitar banderas explícitamente tras aprobación del equipo para evaluar olas optimizadas, aplicación What-If y worker autónomo con trazabilidad completa.
