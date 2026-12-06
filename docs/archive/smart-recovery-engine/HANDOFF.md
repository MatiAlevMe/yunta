# HANDOFF - smart-recovery-engine

> **Archivado el 2026-12-06.** BUILD verificado; la integración con H2 y la simulación F15 quedan
> diferidas en `BACKLOG.md` (B-120, B-121). El Core conserva su flujo FIFO en `services/recovery.py`.

**Slug** `smart-recovery-engine` - **Actualizado** 2026-12-06
**Sesion** BUILD - **Rama** `feat/smart-recovery-engine`

## Estado

El motor F07 está listo para el adaptador, con selección, apertura y desenlace de intentos
verificados en memoria. El Core mantiene su flujo FIFO independiente en
`app/backend/yunta/services/recovery.py`. El slug registra el contrato para la futura conexión.

## Entregado

- `assess_recovery`: FIFO por recepcion persistida, exclusiones explicitas, cutoff de viaje,
  capacidad residual, recursos compartidos, oferta activa, limite de intentos y hash stale.
- `Vacancy` y `RecoveryAttempt`: read models inmutables con estados y validacion de invariantes.
- `plan_recovery`: adaptador de vacante que devuelve la siguiente propuesta sin efectos laterales.
- `start_recovery_attempt`: comprueba organización y vacante, vuelve a calcular la siguiente opción
  con los datos actuales y devuelve el estado prospectivo. La oferta vence como máximo en
  `valid_until`. Una propuesta que ya no corresponde a la decisión actual se rechaza.
- `advance_recovery` requiere `attempt_no` y `observed_at`. Solo aplica un desenlace al intento
  activo correspondiente. Los eventos repetidos, anteriores y desconocidos conservan el estado.
  Los intentos creados por el motor rechazan aceptaciones anteriores a la apertura, aceptaciones
  a partir del vencimiento y expiraciones prematuras.
  El fallo, rechazo o vencimiento cierra en `UNFILLED` al alcanzar el límite de intentos o el cutoff.
- `rank_recovery_candidates` mantiene el orden FIFO sin ejecutar el solver. `plan_recovery`
  permite omitir el diagnóstico con `include_diagnostic=False` cuando solo se necesita la decisión.
- `recommend_continuity`: rutas futuras sin solapamiento, solo cuando se solicita.
- Diagnostico F05 pareado: cobertura baseline/forzada, delta y timeout honesto.

## Verificacion real

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s optimization/tests -q` con `PYTHONPATH=optimization` | 41 pruebas pasaron, Python 3.10.11 |
| `& (uv python find 3.14) -m pytest optimization/tests -q` con `optimization` y pytest en `PYTHONPATH` desde la caché local de uv | 41 pruebas y 29 subpruebas pasaron, Python 3.14.5 |
| `git diff --check` | Sin errores |

Los casos sintéticos incluyen rechazo, vencimiento y aceptación en tres intentos, y una secuencia
que queda sin cubrir al alcanzar dos intentos. El fixture adversarial F05 conserva cobertura
potencial de 4 con selección libre y 3 al forzar la primera opción FIFO. Quedan pendientes
la comparación dinámica F15 y las pruebas de integración, concurrencia y outbox con este motor.

## Contrato para conectar el motor

- Mapear `OFFERED`/intento `PENDING` de H2 a `OFFERING`/intento `OFFERED`
  del motor. Pasar `tie_break_ids` por trabajador y los tiempos de recepción persistidos.
  El empate por defecto usa `worker_id`.
- Llamar a `plan_recovery` con un snapshot consistente. Para abrir una oferta, tomar una lectura
  fresca dentro de la transacción y llamar a `start_recovery_attempt` con la propuesta y el TTL
  calculado por el Core. Persistir oferta, intento y evento de forma atómica y con unicidad por
  vacante. Si la propuesta se rechaza, consultar de nuevo el estado antes de replanificar.
- Correlacionar desenlaces con organización, vacante y oferta persistida. Llamar a
  `advance_recovery` con el número de intento y la hora acreditada del evento. La aceptación
  requiere la validación transaccional de capacidad y consentimiento del Core.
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
