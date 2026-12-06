# PLAN — smart-recovery-engine

**Slug** `smart-recovery-engine` · **Actualizado** 2026-12-06
**Repositorio** Yunta · **Rama/base** `feat/smart-recovery-engine` desde `origin/develop`

## Objetivo

Entregar una función pura para F07 que identifique la siguiente opción compatible según FIFO,
explique por qué se detuvo y cuantifique el costo de oportunidad con el F05 existente. Verificar
con datos sintéticos la continuidad voluntaria y el caso en que FIFO sacrifica cobertura potencial.

## Alcance

- Evaluar una vacante abierta que el Core ya identificó. Considerar cutoff, cupos, oferta activa,
  candidatos ya intentados y límite recibido del llamador.
- Reutilizar snapshots, filtros, solver y diagnóstico por propuesta forzada de F05.
- Recomendar opciones posteriores a un compromiso cuando el trabajador lo solicita.
- Fuera del trabajo aislado quedan escrituras, HTTP, reservas, ofertas, aceptaciones, jobs, canal,
  despliegue, simulación dinámica completa F15 y activación de `OPTIMIZED_WAVES`.

## Contexto que hay que leer

- `AGENTS.md`, `docs/README.md`, `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`.
- ADR 0002/0003/0004 y `docs/plans/2026-12-05-mvp-cuadrillas.md`.
- Propuestas 00, 01, F05–F08, F15, 17 y YOE en `docs/work/mvp-cuadrillas/features/`.
- 18/19 en el historial, con sucesor en `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`.

## Contexto técnico y reconciliación

| Fuente | Propuesta o estado | Aplicación |
|---|---|---|
| F07 | Recuperar causalmente, respetar cutoff de viaje, avanzar al vencer o declinar y recomendar continuidad | Evaluación en memoria por vacante abierta reportada por Core, con intentos y cutoff provistos |
| F05 / YOE | Elegibilidad, recursos y máximo lexicográfico multifaena | Reutilizar `prepare` y `opportunity_cost`; diagnóstico sin alterar el orden de F07 |
| F06 / ADR 0003 | La propuesta F06 incluye reservas; D1–D4 fijan oferta sin reserva y FIFO | El Core conserva autoridad y revalida dentro de su transacción |
| 18/19 fusionados | `RecoveryService` previsto como dueño de máquina y efectos | En la base H1 están contratos y tablas; no hay clase de servicio ni evidencia de despliegue F07 |
| ADR 0004 | P0 congelado; ampliación por etapa | Experimento puro; integración operativa sujeta a la autorización correspondiente |
| F08 / F15 / 17 | Contrafactuales, baselines equivalentes y evidencia reproducible | Caso pareado estático de cobertura; E2E y simulación dinámica quedan pendientes |

## Decisiones cerradas

1. Normalizar el nombre a `smart-recovery-engine`. Código en `optimization/yunta_opt/recovery.py`
   para que el futuro servicio único pueda consumirlo sin definir otro servicio o duplicar DTOs.
2. Priorizar SÍ persistido por recepción y luego candidatos sin respuesta por ID. La opción de
   transporte dentro del mismo trabajador desempata de forma reproducible por ID de alternativa.
3. Usar biblioteca estándar. La elegibilidad exige ocupación declarada y combinación factible.
   La fecha límite de cada alternativa es el menor entre cutoff de vacante, cutoff de faena y comienzo del traslado.

## Decisiones abiertas

- Autorización de etapa, ubicación y mapeo definitivo entre contratos del Core y snapshot F05.
- Política de TTL, margen de traslado e intentos en Core; la función recibe los límites y el
  snapshot debe incorporar la ventana de viaje con el margen efectivo.
- OR-Tools, orden experimental distinto y `OPTIMIZED_WAVES` requieren sus aprobaciones;
  cambiar D2 requiere una decisión independiente.

## Tareas

| Tarea | Criterio | Verificación |
|---|---|---|
| T1 · Reconciliar | Documentar precedencia y estado del Core | Git, contratos H1 y propuestas |
| T2 · Selección | FIFO determinista, corte, capacidad, transporte e intentos | Casos puros R02/R03/R06/R07 |
| T3 · Diagnóstico | F05 calcula cobertura libre y forzada; timeout conserva cotas | Fixture F05 y oráculo existente |
| T4 · Continuidad | Itinerarios que empiezan al terminar el compromiso, con solicitud | Fixture sintético R12 parcial |
| T5 · Evidencia | Pruebas reproducibles y handoff, con límites declarados | Pytest o unittest disponible; diff y metadatos Git |
| T6 · Core y F15 | Revalidación causal y transaccional, simulación dinámica y pruebas R01–R12 | Pendiente de servicio H2 y autorización aplicable |

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Diagnóstico confundido con prioridad operacional | Mantener FIFO aun si F05 muestra un costo |
| Snapshot o estado de vacante obsoletos | Comparar hash cuando se aporte y exigir revalidación en Core |
| Doble convocatoria o falsa confirmación | Evaluar solo entradas en memoria; Core posee unicidad y aceptación |
| Impacto atribuido a un fixture | Etiquetar cobertura potencial y distinguir F15 dinámico |

## Propiedad y registro

- Escritura en el slug propio, módulo F07, sus pruebas y su fila del índice.
- Fuera de escritura quedan `app/backend/`, `app/web/`, `voice/`, `docs/plans/`,
  `docs/decisions/`, el slug `mvp-cuadrillas` y los archivos existentes del motor F05.
