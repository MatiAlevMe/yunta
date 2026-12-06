# HANDOFF — smart-recovery-engine

**Slug** `smart-recovery-engine` · **Actualizado** 2026-12-06 · **Sesión** BUILD
**Rama/base** `feat/smart-recovery-engine` desde `origin/develop` · **Repositorio** Yunta

## Objetivo

Evaluar recuperación y continuidad F07 usando el solver F05 en memoria.

## Estado actual

| Fase | Estado | Evidencia |
|---|---|---|
| PLAN | Completada | F07 reconciliada con ADR y contratos H1 |
| BUILD | Verificada | Evaluación FIFO, continuidad voluntaria y diagnóstico F05 |
| Core / F15 | Pendiente | Servicio H2, pruebas transaccionales y simulación dinámica |

## Completado en esta sesión

- `optimization/yunta_opt/recovery.py` consume el `Snapshot` de F05. `assess_recovery` devuelve
  el motivo, el hash y, cuando hay una alternativa FIFO, su vigencia y el diagnóstico F05.
  `recommend_continuity` devuelve rutas posteriores y factibles para el trabajador que las solicita.
- El adaptador de H2 podrá transmitir el corte de `Vacancy`, los tiempos de recepción de
  `WaitlistEntry` y el historial de intentos junto con su snapshot de lectura consistente. Antes de
  registrar una oferta, el Core tiene que comprobar otra vez la vacante, su versión, la existencia
  de una oferta activa, la vigencia, el consentimiento y la capacidad dentro de la transacción.
- Comparación estática relevante para F15. En el fixture F05, la opción FIFO W01→A cuesta una
  propuesta potencial, de 4 libres a 3 forzadas. Se usó el mismo snapshot en ambos cálculos.

## Verificación real

- Base `4a8e1e7` con árbol limpio al abrir rama. Se inspeccionaron contratos, migraciones y árbol
  del backend. Incluye `Vacancy` y `recovery_attempts`; el servicio aparece en la propuesta de H2.

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s optimization/tests -q` con `PYTHONPATH=optimization`, Python 3.10.11 | 34 pruebas pasaron |
| `& (uv python find 3.14) -m pytest optimization/tests -q`, Python 3.14.5 con `optimization` y pytest 9.2.0 desde caché local de uv en `PYTHONPATH` | 34 pruebas y 27 subpruebas pasaron |

Se ejecutaron siete pruebas nuevas de selección y recomendación. R02/R03 se cubren como nuevas
evaluaciones con intentos ya reportados, R06/R07 como exclusiones y R12 como continuidad voluntaria.
La guarda de oferta activa y el caso stale verifican decisiones puras. Unicidad, causalidad,
confirmación, reintentos, recuperación de outbox y E2E quedan por verificar en H2. El caso estático
no acredita recuperación real ni sustituye la simulación F15 B0/B1/B2.

## Siguiente acción

`[manual: usuario]` — coordinar con el dueño de Core el punto de integración y el alcance
de etapa aplicable una vez disponible H2.

`[agente]` — integrar la evaluación pura como dependencia del `RecoveryService` cuando exista
el servicio y se haya acordado el contrato de etapa.

## Referencias

- [Plan](PLAN.md)
- [F07](../mvp-cuadrillas/features/07_Recuperacion_Continuidad.md)
- [Integración](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
