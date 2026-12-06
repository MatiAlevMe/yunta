# PLAN - smart-recovery-engine

> **Archivado el 2026-12-06.** El motor puro quedó verificado; la integración con H2 y F15 se retoman
> solo con autorización (B-120, B-121 en `BACKLOG.md`).

**Slug** `smart-recovery-engine` - **Actualizado** 2026-12-06
**Rama** `feat/smart-recovery-engine`, creada desde `origin/develop`

## Objetivo y resultado verificable

Entregar el motor puro F07 que, dado un snapshot F05 y el read model de una vacante,
seleccione la siguiente alternativa FIFO-compatible, explique cada bloqueo, calcule el
diagnostico de cobertura y avance intentos de forma determinista e idempotente. El resultado
es una propuesta sin efectos laterales: `snapshot_hash`, `reason`, `option`, `valid_until`,
`diagnostic`, `exclusions` y `attempt_no`.

## Alcance

- `optimization/yunta_opt/recovery.py`: `Vacancy`, `RecoveryAttempt`, `plan_recovery`,
  `assess_recovery`, `advance_recovery`, ranking determinista y continuidad voluntaria.
- Reuso de elegibilidad, capacidad residual, recursos compartidos, conflictos y diagnostico
  del solver F05. Solo biblioteca estandar; sin OR-Tools ni dependencias nuevas.
- Pruebas sinteticas de FIFO, cutoff de viaje, recursos, hash stale, limite de intentos,
  timeout honesto, continuidad y transiciones terminales.
- Fuera: DB, HTTP, FastAPI, reservas/ofertas/aceptaciones, outbox, jobs, datos personales,
  simulacion dinamica F15 y activacion de `OPTIMIZED_WAVES`.

## Reconciliacion

| Fuente | Regla | Aplicacion |
|---|---|---|
| YOE/F05 | Elegibilidad, recursos y objetivo lexicografico | Reutilizar `prepare` y `opportunity_cost`. |
| F07 | Recuperar causalmente, respetar cutoff y avanzar al declinar/expirar | Read model inmutable y transicion pura; el Core persiste. |
| F06/ADR 0003 | La oferta baseline no reserva y FIFO sigue vigente | El motor no crea reservas ni altera FIFO. |
| 18/19 | El Core gobierna los efectos de recuperación | H2 ya expone `services.recovery.recover`; la conexión con F05 queda pendiente. |
| ADR 0004 | P0 por etapas | Sin mover/copiar el paquete ni activar politica experimental. |
| F15 | Medir impacto con escenarios reproducibles | Diagnostico estatico incluido; simulacion dinamica pendiente. |

## Decisiones abiertas que requieren aprobacion

- Mapeo definitivo Core -> `Snapshot`/`Vacancy`, TTL y margen de viaje.
- OR-Tools (prohibido sin autorizacion), orden de objetivos alternativo y `OPTIMIZED_WAVES`.
- Integracion transaccional del `RecoveryService` y contrato de outbox.
- Ruta definitiva del paquete propuesto en ADR 0004; este trabajo conserva `optimization/`.

## Tareas

| Tarea | Criterio | Verificacion |
|---|---|---|
| T1 | Reconciliar YOE/F05/F07/ADR | Matriz anterior y contratos inspeccionados |
| T2 | Seleccion FIFO y exclusiones completas | Pruebas adversariales y de capacidad |
| T3 | Diagnostico F05 con timeout etiquetado | Cobertura baseline/forzada y cotas |
| T4 | `Vacancy`/`RecoveryAttempt` inmutables | Estados, limites e invariantes |
| T5 | Avance por intento causal y corte al vencer | Rechazo, vencimiento, fallo, aceptación, entregas repetidas y fuera de orden |
| T5b | Abrir intentos en memoria desde una propuesta vigente | Revalidación de cola, identidad, capacidad y límites temporales |
| T6 | Continuidad voluntaria | R12 sintetico, sin solapamiento |
| T7 | Handoff y evidencia | Suite completa y diff limpio |
| T8 | Conectar H2 con F05 y cerrar la evidencia F15 | Pendiente de coordinar el cambio en el Core y ejecutar los baselines F15 |

## Riesgos

- Snapshot obsoleto: se devuelve `STALE_SNAPSHOT`; Core debe revalidar antes de persistir.
- Diagnostico puede agotar timeout: conserva FIFO y deja `coverage_delta` desconocido.
- El motor no evita carreras ni duplicados por si mismo: unicidad, outbox y transaccion son
  responsabilidad del backend.
- Fixture estatico no demuestra impacto productivo ni recuperacion real.

## Propiedad

Este slug posee `optimization/yunta_opt/recovery.py`, `optimization/yunta_opt/__init__.py`,
`optimization/tests/test_recovery.py` y estos dos documentos. No tocar `app/backend/`, `app/web/`,
`voice/`, `docs/plans/`, `docs/decisions/` ni `docs/work/mvp-cuadrillas/`.
