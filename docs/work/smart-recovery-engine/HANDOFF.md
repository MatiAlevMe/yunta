# HANDOFF - smart-recovery-engine

**Slug** `smart-recovery-engine` - **Actualizado** 2026-12-06
**Sesion** BUILD - **Rama** `feat/smart-recovery-engine`

## Estado

La implementacion pura F07 esta completa para el alcance P0. No es aun un `RecoveryService`
operativo: no escribe ofertas, reservas, intentos, outbox ni estados y no conecta HTTP/DB.

## Entregado

- `assess_recovery`: FIFO por recepcion persistida, exclusiones explicitas, cutoff de viaje,
  capacidad residual, recursos compartidos, oferta activa, limite de intentos y hash stale.
- `Vacancy` y `RecoveryAttempt`: read models inmutables con estados y validacion de invariantes.
- `plan_recovery`: adaptador de vacante que devuelve la siguiente propuesta sin efectos laterales.
- `advance_recovery`: transicion terminal idempotente para `DECLINED`, `EXPIRED`, `FAILED` y
  `ACCEPTED`; al agotar intentos devuelve `UNFILLED`.
- `rank_recovery_candidates`: orden reproducible para diagnostico/UI, sin cambiar la politica FIFO.
- `recommend_continuity`: rutas futuras sin solapamiento, solo cuando se solicita.
- Diagnostico F05 pareado: cobertura baseline/forzada, delta y timeout honesto.

## Verificacion real

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s optimization/tests -q` con `PYTHONPATH=optimization` | 37 pruebas pasaron, Python 3.10.11 |
| `uv python find 3.14 -m pytest optimization/tests -q` con rutas de cache local | 37 pasaron y 27 subpruebas, Python 3.14.5 |
| `git diff --check` | Sin errores |

La suite cubre el fixture adversarial F05, determinismo, capacidad, transporte, timeout,
entrada invalida, continuidad, estados de vacante y avance idempotente. No se declara evidencia
de integracion real, concurrencia, outbox, recuperacion tras crash ni simulacion F15.

## Bloqueos y limites

- H2 debe mapear contratos Core a estos read models y revalidar version/hash dentro de una
  transaccion antes de persistir un intento/oferta.
- TTL, margen de viaje, `max_attempts`, unicidad y dead-letter son decisiones del backend.
- OR-Tools, `OPTIMIZED_WAVES` y orden objetivo alternativo requieren aprobacion explicita.

## Siguiente accion

`[manual: usuario]` Aprobar el contrato Core -> motor y el alcance de integracion H2.

`[agente]` Hacer commit atomico y preparar integracion cuando H2 este disponible; mantener este
motor sin efectos laterales.

## Referencias

- [Plan](PLAN.md)
- [F07](../mvp-cuadrillas/features/07_Recuperacion_Continuidad.md)
- [Integracion](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
