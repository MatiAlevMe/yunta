# HANDOFF - smart-recovery-engine

**Slug** `smart-recovery-engine` - **Actualizado** 2026-12-06
**Sesion** BUILD - **Rama** `feat/smart-recovery-engine`

## Estado

El motor puro F07 está verificado. El Core H2 ya tiene su propio flujo FIFO en
`app/backend/yunta/services/recovery.py` (`22e65a6`). H2 aún no consume este motor.
El slug sigue activo para registrar la integración y la evidencia cuantitativa F15.

## Entregado

- `assess_recovery`: FIFO por recepcion persistida, exclusiones explicitas, cutoff de viaje,
  capacidad residual, recursos compartidos, oferta activa, limite de intentos y hash stale.
- `Vacancy` y `RecoveryAttempt`: read models inmutables con estados y validacion de invariantes.
- `plan_recovery`: adaptador de vacante que devuelve la siguiente propuesta sin efectos laterales.
- `advance_recovery` requiere `attempt_no` y `observed_at`. Solo aplica un desenlace al intento
  activo correspondiente. Los eventos repetidos, anteriores y desconocidos conservan el estado.
  El fallo, rechazo o vencimiento cierra en `UNFILLED` al alcanzar el límite de intentos o el cutoff.
- `rank_recovery_candidates` mantiene el orden FIFO sin ejecutar el solver. `plan_recovery`
  permite omitir el diagnóstico con `include_diagnostic=False` cuando solo se necesita la decisión.
- `recommend_continuity`: rutas futuras sin solapamiento, solo cuando se solicita.
- Diagnostico F05 pareado: cobertura baseline/forzada, delta y timeout honesto.

## Verificacion real

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s optimization/tests -q` con `PYTHONPATH=optimization` | 39 pruebas pasaron, Python 3.10.11 |
| `& (uv python find 3.14) -m pytest optimization/tests -q` con `optimization` y pytest en `PYTHONPATH` desde la caché local de uv | 39 pruebas y 29 subpruebas pasaron, Python 3.14.5 |
| `git diff --check` | Sin errores |

Los casos sintéticos incluyen rechazo, vencimiento y aceptación en tres intentos, y una secuencia
que queda sin cubrir al alcanzar dos intentos. El fixture adversarial F05 conserva cobertura
potencial de 4 con selección libre y 3 al forzar la primera opción FIFO. Quedan pendientes
la comparación dinámica F15 y las pruebas de integración, concurrencia y outbox con este motor.

## Bloqueos y limites

- El adaptador debe mapear `OFFERED`/intento `PENDING` de H2 a `OFFERING`/intento `OFFERED`
  del motor y preservar `tie_break_id` de la cola de H2. El empate del motor aislado usa
  `worker_id`. El Core debe correlacionar desenlaces por vacante y oferta y revalidar estado,
  versiones, vigencia y capacidad dentro de su transacción.
- TTL, margen de viaje, `max_attempts`, unicidad y dead-letter son decisiones del backend.
- OR-Tools, `OPTIMIZED_WAVES` y orden objetivo alternativo requieren aprobacion explicita.

## Siguiente accion

`[manual: usuario]` Coordinar con el dueño de Backend Core el cambio en `services/recovery.py`
y el contrato de integración.

`[agente]` Preparar el adaptador sobre el servicio H2 existente cuando se habilite ese cambio.
Cerrar el slug después de verificar el recorrido integrado y registrar la evidencia F15.

## Referencias

- [Plan](PLAN.md)
- [F07](../mvp-cuadrillas/features/07_Recuperacion_Continuidad.md)
- [Integracion](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
