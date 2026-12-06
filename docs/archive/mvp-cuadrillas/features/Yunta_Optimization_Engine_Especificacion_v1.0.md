# Yunta Optimization Engine (YOE)
## Especificación matemática y guía de implementación v1.0

**Proyecto:** Yunta / Cuadrilla AI · Hack Infra Futuro 2026 · Track 04: Industrias Olvidadas  
**Destino:** `MatiAlevMe/yunta`, módulo `/optimization` (integración con `/backend`, `/agents`, `/channels`, `/voice`, `/frontend`)  
**Base de diseño:** Blueprint Maestro v6.0, sección 5.2, y metodología de optimización y auditoría desarrollada para OptiFilas.  
**Estado:** diseño propuesto para implementar; no es una certificación de rendimiento ni una auditoría del código actual.  
**Objetivo:** maximizar jornadas efectivamente trabajadas con los recursos existentes, sin sacrificar consentimiento, condiciones laborales, equidad ni seguridad operacional.

---

## 0. Decisión de diseño y alcance

El motor es un optimizador prescriptivo de cobertura laboral territorial, no un ranking de personas ni un recomendador de ofertas aisladas. Resuelve un problema de asignación combinatoria con recursos compartidos, horizontes temporales y decisiones parcialmente irreversibles. La IA generativa traduce y estructura información; nunca asigna, confirma ni rechaza trabajadores.

La formulación actual de Yunta maximiza el número de propuestas factibles, las preferencias, continuidad y desplazamiento. Es una base correcta, pero una propuesta, una reserva, una confirmación, una llegada y una jornada efectivamente trabajada son estados diferentes. El motor debe optimizar lo que puede controlar y evaluar el impacto en el resultado final observado.

**Elección:** programación entera con OR-Tools CP-SAT, objetivos lexicográficos, horizonte rodante, reservas transaccionales, reoptimización por eventos y diagnóstico contrafactual. No copiar el preset ni los pesos de OptiFilas: las restricciones, tiempos y consecuencias son diferentes. Sí reutilizar sus principios de cobertura global, costo de oportunidad, estabilidad, contrafactuales, comparación con oráculo y experimentos con semillas comunes.

### 0.1 Capas de madurez

| Nivel | Funcionalidad | Decisión |
|---|---|---|
| P0 hackathon | Matching global, turnos, elegibilidad, capacidad, un modo de traslado por propuesta, reservas, recuperación, explicación y What-If de una parada, B0/B1/B2 | Implementar primero |
| P1 | Horizonte de varios días, múltiples itinerarios, capacidad por tramo, equidad histórica, análisis de cuellos de botella por grupos | Activar después de P0 estable; el modelo los soporta |
| P2 | Optimización estocástica de dos etapas, escenarios correlacionados, planificación de transporte más avanzada | Investigación con datos de piloto |
| Excluido | ML individual de inasistencia sin datos, penalización por reputación, listas negras, contratación automática, ruteo completo de flota, pagos | No implementar para la hackathon |

No incrementar cupos, número de trabajadores, vehículos ni remuneración al comparar el motor contra un baseline. Las intervenciones de recursos se evalúan aparte. No prometer un aumento específico hasta medirlo.

## 1. Métrica comercial y límites físicos

Definir una unidad de demanda como **una plaza de una jornada/turno**. En P0 los turnos deben ser jornadas homogéneas y comparables. No dividir artificialmente una jornada para mejorar el indicador. Si luego hay turnos parciales, reportar también horas trabajadas y jornadas equivalentes (horas verificadas / horas de jornada de referencia).

Para un período cerrado, con D_j cupos requeridos y E_j jornadas completadas según criterio acordado previamente con el contratista y trabajador:

$$
K_{efectivo}=\frac{\sum_j E_j}{\sum_j D_j},\qquad 0\le E_j\le D_j.
$$

El denominador se congela al inicio del experimento; cambios reales de demanda se versionan y se reportan por separado. Una faena cancelada debe informarse explícitamente, no desaparecer para inflar cobertura. Si demanda = 0, KPI no aplica.

Indicadores separados: propuesta, reserva activa, confirmación con aceptación explícita, asistencia/check-in, jornada completada. El check-in no acredita por sí solo el trabajo completo. El cierre se registra con evidencia de asistencia y resolución de discrepancias; no se considera al sistema de matching autoridad de contratación o de liquidación salarial.

En ejecución el objetivo primario es **máxima cobertura factible de plazas disponibles**, no un pronóstico de asistencia. La relación con K_efectivo se prueba con simulación y piloto. Con datos suficientes podrá optimizarse el valor esperado de jornadas efectivas; no se inventarán probabilidades individuales.

Límites: si O es el óptimo con la misma población, turnos, transporte y disponibilidad, ninguna política puede superar O bajo esas restricciones. Cuando la causa es escasez estructural, la salida correcta es una explicación de déficit, no una sobreasignación.

## 2. Modelo de datos operacional

### 2.1 Entidades y campos mínimos

| Entidad | Campos relevantes al motor |
|---|---|
| Worker | `id`, ventanas declaradas de disponibilidad, competencias requeridas para la tarea, sectores de partida aceptados, preferencias de horario/faena/traslado/remuneración, consentimiento de contacto, `available_since`, estado habilitante para tarea cuando realmente aplica |
| Shift | `id`, `tenant_id`, `site_id`, `start_at`, `end_at`, `accept_until`, `demand`, habilidades obligatorias, términos versionados (pago, tareas, ubicación y horario), zonas y modos admitidos |
| TransportTrip | `id`, horario, paradas y tramos existentes, cupo por tramo, versión, accesibilidad requerida cuando es declarada y pertinente |
| Option | `id`, `worker_id`, `shift_id`, itinerario factible o traslado propio, intervalo ocupado incluyendo traslado ida/vuelta y margen operativo, consumo por recurso, preferencia declarada, minutos/costo para trabajador, continuidad positiva acotada |
| Commitment | `id`, `worker_id`, `shift_id`, `option_id`, estado, `expires_at`, versión de términos aceptados, sello de tiempo, versión del registro |
| Snapshot | `snapshot_id`, `version`, `as_of`, horizonte, demanda, población, recursos, compromisos y reglas vigentes; todos los IDs y timestamps consistentes |
| Event | `event_id`, `type`, `occurred_at`, `ingested_at`, `aggregate_id`, `version`, payload mínimo, idempotency key |

Todos los tiempos se almacenan UTC, con timezone explícita `America/Santiago` para presentación. Intervalos semiabiertos `[inicio, fin)`. Rechazar timestamps ingenuos y fechas imposibles. Usar identificadores opacos; no enviar RUT, nombres, audios ni documentos al solver. Separar verificación legal del matching: evidencia pendiente no equivale a incumplimiento; solo condiciones habilitantes objetivas y realmente exigibles actúan como restricciones, con revisión humana y posibilidad de corrección.

Multiempresa: agrupar únicamente faenas y trabajadores autorizados para compartir disponibilidad en la red. No exponer nóminas, remuneraciones internas ni historial individual a otros contratistas sin autorización. El alcance de tenant/territorio se resuelve antes del solver.

### 2.2 Estados y ocupación de recursos

| Estado | Ocupa cupo y transporte | Puede mover el solver |
|---|---|---|
| CONVOCADO / INTERESADO / EN_ESPERA | No | Sí, si no vulnera términos ni contacto |
| RESERVADO (no vencido) | Sí | No, salvo expiración o liberación solicitada |
| CONFIRMADO | Sí | No |
| ASISTIO / EN_CURSO | Sí para el turno y viaje correspondiente | No |
| COMPLETADO | Registro histórico; no es candidato para ese turno | No |
| NO_ASISTIO / CANCELADO / EXPIRADO | No para capacidad futura recuperable | No reutilizar la misma oferta rechazada sin nuevo interés |

No contabilizar una reserva simultáneamente como confirmación. No reabrir una plaza tras el cierre operativo del turno. La capacidad histórica se conserva para métricas. Una reserva expirada se excluye solo tras transición atómica o lectura consistente que garantice que una aceptación tardía no pueda confirmarla.

## 3. Formulación matemática exacta

### 3.1 Conjuntos, parámetros y variables

- I: trabajadores disponibles, que autorizan el contacto y la asignación propuesta dentro del alcance.
- J: turnos publicados, no cancelados, en el horizonte.
- E: opciones factibles (i,j,m), donde m identifica un itinerario de transporte o modalidad propia. En P0 se permite una opción por par si el itinerario está determinado.
- E_i, E_j: opciones del trabajador i y del turno j.
- D_j: demanda total publicada (entero).
- F_j: número de compromisos bloqueados que ya ocupan capacidad del turno, incluidos confirmados y reservas vigentes. No incorporar nuevamente esos compromisos como variables libres.
- R_j = D_j − F_j: capacidad residual. Un valor negativo es corrupción/inconsistencia; detener propuestas, alertar y corregir en backend.
- B: recursos compartidos, por ejemplo `(trip_id, segment_id)`; H_b capacidad y G_b uso bloqueado. h_b = H_b − G_b ≥ 0.
- q_eb: cantidad de unidades del recurso b consumidas por la opción e (normalmente 0/1). Para bus de ida y vuelta, modelar ambos.
- C: pares de opciones incompatibles del mismo trabajador: solapamiento incluyendo viaje, descanso necesario, itinerarios imposibles, o alternativas del mismo turno.
- P_e: puntuación de preferencia declarada, entero 0..100, con escala documentada. Sin preferencias explícitas, valor neutral igual para todas las opciones; un rechazo explícito es restricción, no una puntuación baja.
- T_e: tiempo de traslado en minutos (ida + vuelta); K_e: costo declarado de traslado en CLP; si desconocido, marcar desconocido y no tratarlo como cero barato. En P0 exigir tiempo conocido para opciones comparadas o usar criterio neutral común para el lote.
- W_i: minutos de espera elegible desde que pidió una oportunidad (acotados, reinicio al obtener una jornada bajo reglas declaradas).
- C_e: indicador positivo de reconvocatoria 0/1, únicamente si se registra el antecedente y el trabajador quiere volver; nunca excluir a quien carece de historial.
- A^old: propuestas previas no vinculantes y todavía elegibles. Las reservas enviadas no pertenecen a este conjunto.

Variables binarias x_e: seleccionar propuesta e; y_j = Σ_{e∈E_j} x_e; u_j: déficit residual no cubierto. No significan contrato ni asistencia. Variables adicionales: z_i=1 si el trabajador recibe al menos una propuesta en el horizonte; v_e=1 si se modifica una propuesta preliminar previa.

### 3.2 Restricciones duras

**Capacidad de turno:**

$$\sum_{e\in E_j}x_e+u_j=R_j,\quad u_j\in\{0,\dots,R_j\}.$$

**Una opción por trabajador y turno:**

$$\sum_{e:\,(i(e),j(e))=(i,j)}x_e\le1.$$

**Incompatibilidad temporal:**

$$x_e+x_f\le1\quad\forall(e,f)\in C.$$

En P0, todas las faenas del día pertenecen a una misma jornada operacional: restringir a una propuesta por trabajador en ese lote, evitando bombardeo y doble compromiso. Para P1, usar ventanas de ocupación completas y restricciones diarias/semana de descanso y tiempo de trabajo según configuración verificada, no inferida por LLM. Dos turnos aparentemente consecutivos pueden ser incompatibles por traslado.

**Transporte:**

$$\sum_e q_{eb}x_e\le h_b\quad\forall b\in B.$$

El uso de recursos compartidos no puede agregarse por fundo si el mismo bus sirve a varios. No crear viajes virtuales. Itinerarios alternativos son variables distintas y mutuamente excluyentes. Verificar que el viaje llega a tiempo y que la vuelta es viable. Los tramos se identifican por viaje/fecha/tramo, no solo por patente.

**Elegibilidad:** las opciones que violan cualquiera de las siguientes condiciones no se generan: interés y disponibilidad, requisitos funcionales indispensables, tiempo mínimo para llegar, límites de traslado declarados, condiciones aceptables (pago/horario/sector), rechazo previo vigente, conflicto con compromiso bloqueado, falta de cupo residual o de recurso conocido. Documentación solo si requisito aplicable verificado y revisable. Nunca usar nacionalidad, género, edad (salvo condición legal mínima aplicable verificada fuera del solver), idioma, salud, religión ni proxies para puntuar empleabilidad. Idioma exclusivamente para comunicación. No usar datos sensibles para predicción ni inferirlos.

**Consentimiento y límites:** el solver no crea confirmaciones. El backend es autoridad única para aceptar una oferta con versión y sello de tiempo. Cambios materiales de términos, traslado o remuneración requieren nueva aceptación explícita. Un candidato puede declinar sin sanción y sin perder acceso a otras ofertas.

### 3.3 Función objetivo recomendada: lexicográfica

No combinar cobertura y preferencias mediante pesos arbitrarios. Resolver etapas secuencialmente y fijar cada óptimo certificado antes de la siguiente. P0 usa la siguiente política (decisión de diseño revisable por el equipo):

| Orden | Objetivo entero | Razón |
|---|---|---|
| 1 | max Z1 = Σ_e x_e | Máxima cantidad de plazas factibles con recursos existentes |
| 2 | min Z2 = max_j ceil(1000 u_j / R_j), solo R_j > 0 | Evita concentrar todo el déficit residual en una faena si se puede mejorar sin perder cobertura. No es un objetivo de productividad; es una política de equilibrio territorial |
| 3 | max Z3 = Σ_e P_e x_e | Respeta preferencias expresadas, sin sustituir consentimiento |
| 4 | max Z4 = Σ_i W_i z_i | Antigüedad de espera elegible, acotada para evitar starvation |
| 5 | min Z5 = Σ_e T_e x_e | Menor carga de desplazamiento |
| 6 | min Z6 = Σ_{e∈A^old}(1−x_e) | Reduce cambios en planes preliminares aún factibles |
| 7 | max Z7 = Σ_e C_e x_e | Continuidad positiva de cuadrilla, último desempate sustantivo, sin penalizar a nuevos |
| 8 | desempate reproducible | Orden canónico con solver de un hilo y semilla fija; una suma de IDs no garantiza unicidad |

La etapa 2 puede desactivarse bajo una política explícita del piloto si hay razones operativas válidas; no debe modificar Z1. No ponderar cobertura según volumen de cosecha, margen, importancia del cliente o datos personales sin una política acordada y auditada. Para turnos con fecha de cierre inminente, primero bloquear los que ya no son convocables; opcionalmente desempatar por urgencia transparente (P1), nunca cambiar compromisos.

Linealizar etapa 2 mediante entero m∈[0,1000] y restricciones `R_j*m >= 1000*u_j`. Minimizar m produce el techo de la mayor tasa de déficit residual. Esto mide presión de plazas aún abiertas, no déficit total histórico; reportar ambas métricas en dashboard. Para z_i usar `z_i <= Σ_e x_e` y `Σ_e x_e <= |E_i| z_i`. En P0 z_i=Σ_e x_e.

**Por qué no una única suma ponderada:** con 1.000 trabajadores, una suma de preferencias puede dominar artificialmente una unidad de cobertura; la optimización secuencial asegura matemáticamente que ninguna mejora secundaria sacrifica Z1. La etapa 7 es deliberadamente débil: no crear barrera permanente de acceso. W_i solo se acumula mientras existe disponibilidad declarada y compatibilidad; medir distribución de oportunidades de recién inscritos y recurrentes entre conjuntos comparables.

### 3.4 Costo de oportunidad y límite superior

No añadir una penalización heurística de escasez al objetivo primario si ya se resuelve el problema global exacto. El solver contempla automáticamente la competencia por opciones y buses. Ejemplo: i1 puede cosecha o poda; i2 solo cosecha; ambas faenas tienen 1 plaza. La asignación i1→poda, i2→cosecha logra 2; FCFS puede lograr 1.

Para explicar una alternativa, resolver con x_e=1 forzado y calcular Δ_e = Z1* − Z1_forzado. Si la alternativa es infactible, decirlo. Solo calcular Δ cuando ambos óptimos están certificados, con el mismo snapshot. Para una recomendación interactiva, limitar a pocas alternativas y reutilizar resultados por hash. Δ es pérdida marginal de cobertura potencial, no una valoración de la persona.

El óptimo estático de un snapshot es un techo sobre las propuestas posibles con esos datos, no sobre toda la jornada dinámica futura. Para una simulación de día completo, usar un oráculo separado con disponibilidad, aceptación, asistencia y cancelaciones realizadas conocidas de antemano (información perfecta, mismas restricciones físicas), con supuestos de acción y anticipación explícitos. Es un benchmark no desplegable, no un competidor real.

## 4. Implementación de referencia del solver (P0)

El código siguiente define el núcleo puro, sin base de datos ni llamadas de red. Recibe opciones prefiltradas, recursos residuales y conflictos. `solve()` no muta el snapshot. Adaptar a contratos reales del repositorio. Instalar OR-Tools con versión exacta fijada en lockfile y validar en CI; se usan las APIs de Python `cp_model` documentadas oficialmente. El presupuesto de 2 s es inicial, no SLA medido.

```python
# optimization/yunta_opt/solver.py
from dataclasses import dataclass
from itertools import combinations
from time import monotonic
from typing import Mapping, Sequence
from ortools.sat.python import cp_model


@dataclass(frozen=True)
class Option:
    id: str
    worker: str
    shift: str
    preference: int = 50
    wait_min: int = 0
    travel_min: int = 0
    continuity: int = 0
    resources: tuple[tuple[str, int], ...] = ()
    old_plan: bool = False


@dataclass(frozen=True)
class Plan:
    ids: tuple[str, ...]
    coverage: int
    deficits: dict[str, int]
    stages: tuple[dict, ...]
    status: str
    coverage_proven: bool
    coverage_upper_bound: int


def solve(options: Sequence[Option], residual: Mapping[str, int],
          resources: Mapping[str, int], conflicts: Sequence[tuple[str, str]] = (),
          *, one_shift_per_worker: bool = True,
          balance: bool = True, budget_s: float = 2.0,
          forced: tuple[str, ...] = ()) -> Plan:
    # Only the caller builds options from real constraints and locked commitments.
    if budget_s <= 0:
        raise ValueError('nonpositive budget')
    if any(type(n) is not int or n < 0 for n in (*residual.values(), *resources.values())):
        raise ValueError('invalid residual capacity')
    opts = sorted(options, key=lambda e: e.id)
    if len({e.id for e in opts}) != len(opts):
        raise ValueError('duplicate option IDs')
    by_worker, by_shift, by_pair, by_resource = {}, {}, {}, {}
    waits = {}
    for e in opts:
        if e.shift not in residual or not 0 <= e.preference <= 100:
            raise ValueError('bad shift or preference')
        if any(type(v) is not int for v in (e.preference, e.wait_min, e.travel_min, e.continuity)):
            raise ValueError('noninteger score')
        if not (0 <= e.wait_min <= 10080 and 0 <= e.travel_min <= 1440 and e.continuity in (0, 1)):
            raise ValueError('invalid score')
        if e.worker in waits and waits[e.worker] != e.wait_min:
            raise ValueError('worker wait inconsistent')
        waits[e.worker] = e.wait_min
        by_worker.setdefault(e.worker, []).append(e.id)
        by_shift.setdefault(e.shift, []).append(e.id)
        by_pair.setdefault((e.worker, e.shift), []).append(e.id)
        if len({b for b, _ in e.resources}) != len(e.resources):
            raise ValueError('duplicate resource in option')
        for b, q in e.resources:
            if b not in resources or type(q) is not int or q <= 0:
                raise ValueError('invalid resource usage')
            by_resource.setdefault(b, []).append((e.id, q))
    ids = {e.id for e in opts}
    if any(k not in ids for k in forced) or any(a not in ids or b not in ids or a == b for a, b in conflicts):
        raise ValueError('unknown/invalid conflict or forced option')

    model = cp_model.CpModel()
    x = {e.id: model.new_bool_var(f'x_{k}') for k, e in enumerate(opts)}
    u = {j: model.new_int_var(0, n, f'u_{k}')
         for k, (j, n) in enumerate(sorted(residual.items()))}
    for j, n in sorted(residual.items()):
        model.add(sum(x[k] for k in by_shift.get(j, [])) + u[j] == n)
    for ks in by_pair.values():
        model.add(sum(x[k] for k in ks) <= 1)
    z = {}
    for i, ks in by_worker.items():
        z[i] = model.new_bool_var(f'z_{len(z)}')
        total = sum(x[k] for k in ks)
        model.add(total >= z[i])
        model.add(total <= len(ks) * z[i])
        if one_shift_per_worker:
            model.add(total <= 1)
    for a, b in sorted({tuple(sorted(pair)) for pair in conflicts}):
        model.add(x[a] + x[b] <= 1)
    for b, n in sorted(resources.items()):
        model.add(sum(q * x[k] for k, q in by_resource.get(b, [])) <= n)
    for k in forced:
        model.add(x[k] == 1)

    coverage = sum(x.values())
    pressure = model.new_int_var(0, 1000, 'max_residual_deficit_permille')
    for j, n in residual.items():
        if n > 0:
            model.add(n * pressure >= 1000 * u[j])
    goals = [('coverage', 'max', coverage)]
    if balance:
        goals.append(('balance', 'min', pressure))
    goals += [
        ('preference', 'max', sum(e.preference * x[e.id] for e in opts)),
        ('waiting', 'max', sum(waits[i] * z[i] for i in z)),
        ('travel', 'min', sum(e.travel_min * x[e.id] for e in opts)),
        ('stability', 'min', sum(1 - x[e.id] for e in opts if e.old_plan)),
        ('continuity', 'max', sum(e.continuity * x[e.id] for e in opts)),
    ]
    deadline = monotonic() + budget_s
    best, stages, proven = None, [], False
    upper = min(len(opts), sum(residual.values()))
    status = 'UNKNOWN'
    for name, direction, expr in goals:
        left = deadline - monotonic()
        if left <= 0:
            status = 'TIME_LIMIT'
            break
        if direction == 'max':
            model.maximize(expr)
        else:
            model.minimize(expr)
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = left
        solver.parameters.num_search_workers = 1
        solver.parameters.random_seed = 17
        code = solver.solve(model)
        status = solver.status_name(code)
        row = {'stage': name, 'status': status}
        if code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            stages.append(row)
            if code in (cp_model.MODEL_INVALID, cp_model.INFEASIBLE):
                # With no forced edge, empty plan is always feasible.
                # Infeasibility after locking certified optima is an incident.
                if not (forced and best is None and code == cp_model.INFEASIBLE):
                    raise RuntimeError(f'unexpected solver status {status} at {name}')
            break
        value = int(solver.value(expr)) if not isinstance(expr, int) else expr
        row.update(value=value, bound=solver.best_objective_bound)
        stages.append(row)
        best = tuple(k for k in x if solver.value(x[k]))
        if name == 'coverage':
            proven = code == cp_model.OPTIMAL
            # Conservative ceiling protects from floating bound representation.
            from math import ceil
            upper = min(upper, ceil(solver.best_objective_bound))
        if code != cp_model.OPTIMAL:
            # Never fix an unproven optimum as if it were certified.
            break
        model.add(expr == value)
    if best is None:
        # No dispatch. Empty operational fallback is not an optimum claim.
        return Plan((), 0, dict(residual), tuple(stages), status, False, upper)
    chosen = set(best)
    deficits = {j: n - sum(k in chosen for k in by_shift.get(j, []))
                for j, n in residual.items()}
    return Plan(best, len(best), deficits, tuple(stages), status, proven, upper)
```

Implementation notes:

1. The sample above is intentionally pure and minimal; the integration MUST implement a second independent validator (section 5) before dispatch. `one_shift_per_worker=False` is not safe unless full conflict and hour constraints are added; do not enable in P0. The example `forced` mode is for read-only diagnostics, not dispatch.
2. If stage 1 returns FEASIBLE, return incumbent with coverage upper bound; do not claim optimality or proceed to lower stages. If a later stage times out, keep last feasible solution preserving all locked higher optima. If UNKNOWN with no incumbent, send no new offers, retain existing commitments and retry. MODEL_INVALID or unexpected INFEASIBLE must alert; never bypass hard constraints. Check exact stage records rather than interpreting last status as globally optimal.
3. A complete deterministic tie-break for regulatory/audit use can use sequential fixing of each variable after all objectives are fixed: attempt x_e=0 in canonical order and use feasibility proof, otherwise x_e=1. Expensive; not P0. For routine use stable input, seed and single thread are sufficient for reproducibility under fixed solver version and no time cutoff, not a guarantee across versions or timeouts.
4. `max_time_in_seconds` limits search, not serialization/validation or entire service wall time. Apply outer service timeout and monitor actual latency. Use incremental partitioning only for independent graph components sharing neither workers nor resources; global balance must be coordinated or solved globally.
5. An additional `K_e` cost stage can be inserted after travel once all values are known in comparable units. Do not infer costs from distance alone. All coefficients must be bounded integers; reject configurations risking 64-bit overflow. Prefer Pydantic `strict` validation before model construction.

## 5. Construcción de opciones y validación independiente

### 5.1 Pipeline de preparación

1. Cargar snapshot consistente de turnos, trabajadores, viajes y compromisos dentro del horizonte, con `as_of` y versión.
2. Descontar reservas vigentes, confirmados y asistentes en curso; verificar capacidad residual no negativa. Excluir turnos cerrados para convocatoria y trabajadores sin autorización o con compromiso incompatible.
3. Construir opciones trabajador–turno–itinerario solo para pares que pasan cada condición dura. Preindexar por sector de transporte, ventanas y habilidad para evitar producto cartesiano innecesario; la poda debe ser exacta, no top-k arbitrario que pueda eliminar la única solución óptima.
4. Guardar códigos de motivos de descarte y conteos agregados. Una persona puede tener varias barreras simultáneamente; no sumar conteos como si fueran disjuntos.
5. Calcular preferencias, espera, traslado y continuidad de forma reproducible. Prohibido asignar preferencias inexistentes a partir de inferencia del LLM.
6. Resolver CP-SAT y validar independientemente antes de entregar al orquestador.

```python
# optimization/yunta_opt/validator.py
from collections import Counter


def validate_plan(plan, options, residual, resources, conflicts=(),
                  *, one_shift_per_worker=True):
    indexed = {e.id: e for e in options}
    selected = set(plan.ids)
    if len(selected) != len(plan.ids) or not selected <= indexed.keys():
        raise ValueError('duplicate or unknown option')
    shifts, workers, pairs, usage = Counter(), Counter(), Counter(), Counter()
    for k in selected:
        e = indexed[k]
        shifts[e.shift] += 1
        workers[e.worker] += 1
        pairs[(e.worker, e.shift)] += 1
        for resource, q in e.resources:
            usage[resource] += q
    if any(n > residual[j] for j, n in shifts.items()):
        raise ValueError('shift overcapacity')
    if one_shift_per_worker and any(n > 1 for n in workers.values()):
        raise ValueError('multiple assignments per worker')
    if any(n > 1 for n in pairs.values()):
        raise ValueError('duplicate shift for worker')
    if any(n > resources[b] for b, n in usage.items()):
        raise ValueError('transport overcapacity')
    if any(a in selected and b in selected for a, b in conflicts):
        raise ValueError('incompatible options')
    if plan.coverage != len(selected):
        raise ValueError('invalid coverage')
    if plan.deficits != {j: n - shifts[j] for j, n in residual.items()}:
        raise ValueError('invalid deficit')
```

Esta validación comprueba consistencia del plan relativo al snapshot; no prueba que las opciones se construyeron correctamente. El backend debe revalidar términos, habilitación aplicable, disponibilidad, consentimiento de contacto, versiones, capacidad y conflictos contra datos actuales antes de reservar. Añadir validadores unitarios separados para construcción de opciones y para el commit.

### 5.2 Códigos de explicación

| Código | Significado |
|---|---|
| `SHIFT_FULL` | Capacidad publicada ya comprometida |
| `WINDOW_CONFLICT` | Horario o traslado incompatible |
| `SKILL_REQUIREMENT` | Competencia indispensable faltante |
| `TRANSPORT_UNAVAILABLE` | No existe opción de traslado declarada y viable |
| `TRANSPORT_CAPACITY` | Recurso de transporte saturado |
| `TERMS_NOT_ACCEPTABLE` | Condición contraria a preferencia obligatoria declarada |
| `CONTACT_NOT_AUTHORIZED` | Sin autorización de contacto para esa convocatoria |
| `REVIEW_REQUIRED` | Requisito habilitante aplicable necesita revisión |
| `OFFER_DECLINED` | Oferta concreta declinada, no sanción global |
| `OFFER_WINDOW_CLOSED` | Ya no es viable llegar o aceptar |
| `LOCKED_COMMITMENT` | Compromiso existente preservado |
| `GLOBAL_CAPACITY_TRADEOFF` | Existe opción factible, pero competiría con otra asignación en el óptimo global |
| `UNRESOLVED` | Solver o datos insuficientes para explicar de forma certificada |

Las explicaciones visibles al trabajador serán específicas sobre su propia oferta, sin revelar datos de otros. Dashboard de contratista: déficit, grupos de barreras agregadas, no perfiles ni puntajes de otros trabajadores.

## 6. Orquestación dinámica: horizonte rodante y recuperación

### 6.1 Principio

Resolver por eventos y por lotes breves, no asignar inmediatamente al primer interesado ni recalcular por cada webhook duplicado. La ventana de planificación inicial cubre la próxima jornada operacional de cada grupo territorial. En P0 una sola jornada por trabajador en ese lote. P1 puede ampliar a 3–7 días, con cupos y fechas independientes y restricciones de tiempo completo.

Parámetros iniciales configurables (hipótesis de ingeniería, calibrar con contratistas):

| Parámetro | Default de partida |
|---|---|
| `debounce_ms` | 500 ms para consolidar eventos normales |
| `max_batch_wait_ms` | 2000 ms para evitar starvation por flujo continuo |
| `solve_budget_s` | 2 s en demo; medir y ajustar por tamaño |
| `offer_ttl_min` | 15 min o menos si se acerca el cierre de aceptación |
| `reconfirm_lead_min` | 60 min antes de salida, si existe margen y fue acordado |
| `contact_cooldown_min` | 15 min para nueva oferta no urgente; no aplica a cancelación de una ya reservada ni alertas de seguridad |
| `max_offer_rounds` | 3 rondas automáticas por ventana; luego revisión humana |
| `wait_cap_min` | 10080 (7 días) de espera elegible, no tiempo desde registro sin disponibilidad |

No despachar una propuesta si TTL efectivo no permite respuesta y desplazamiento. TTL, reconfirmación y silencio no deben cancelar unilateralmente una jornada confirmada. No asumir que una respuesta no recibida significa rechazo o falta de interés: contemplar conectividad rural. Mantener canales de ayuda y contacto humano.

### 6.2 Eventos que disparan reoptimización

| Evento | Acción |
|---|---|
| `shift.published` / `shift.updated` | Incorporar demanda; nueva versión si cambian términos |
| `worker.availability_changed` / `worker.interested` | Actualizar opciones |
| `offer.accepted` | Confirmar solo si reserva vigente y términos coinciden; replanificar residual |
| `offer.declined` | Liberar la reserva, bloquear repetición exacta sin nuevo interés |
| `offer.expired` | Liberar mediante transición atómica; informar expiración |
| `commitment.cancelled` | Liberar plaza y transporte futuros y activar recuperación urgente |
| `transport.changed` | Revalidar planes; si afecta confirmados, escalar para solución humana y nuevo consentimiento si corresponde |
| `checkin.missing` | Alerta y contacto; no liberar compromiso por silencio sin regla operativa válida |
| `shift.closed` | Detener convocatorias, registrar resultado y métricas |

No emitir eventos de reoptimización al guardar planes internos sin cambios. Deduplicar por `event_id`; usar versión monotónica por agregado y manejar eventos fuera de orden con lectura del estado actual.

### 6.3 Algoritmo de ejecución

```text
on_event(event):
    process_idempotently_in_backend(event)
    mark_dirty(planning_scope, event.version)
    if urgent cancellation and enough time: enqueue immediately
    else: debounce with upper waiting limit

optimize(scope):
    snapshot = read_consistent_snapshot(scope)
    if snapshot invalid: alert; return
    options = build_options(snapshot)
    plan = solve(options, residual, resources, conflicts)
    if no valid incumbent: retain existing commitments; report status; return
    validate_plan(plan, ...)
    result = try_reserve_atomically(plan, snapshot.version)
    if STALE: retry with fresh snapshot (bounded; backoff + jitter)
    if COMMITTED: send messages via transactional outbox
    record plan, stage proof, diagnostics, latency
    repeat if newer events made scope dirty
```

**Recuperación global:** ante una baja, recomputar todas las plazas libres y candidatos sin compromiso incompatible; no asignar simplemente la primera persona de la lista local. Respetar las reservas vigentes y los confirmados. Si no hay candidato compatible, reportar déficit y What-If. Nunca convocar a alguien cuya hora de llegada sería posterior al límite.

**Lista de espera:** no ocupa recursos ni garantiza cupo. Orden dinámico según asignación global y reglas de desempate. Informar que debe esperar confirmación antes de viajar. Puede retirarse o aceptar otra oportunidad; el sistema elimina incompatibilidades inmediatamente. No mostrar promesas de posición fija si se reoptimiza.

**Reconvocatoria:** se permite preferencia positiva acotada como último desempate. Sin antecedentes, puntuación neutral; rechazar una oferta, reportar condiciones inadecuadas, cancelar justificadamente o no responder no genera sanciones automatizadas. El trabajador puede solicitar corrección de datos. Las evaluaciones de contratista informan al trabajador, no permiten al motor ocultarle opciones elegibles.

### 6.4 Preparación de reserva y comunicación

Un resultado del solver es un plan preliminar. En P0 seleccionar solo una oferta vinculante por trabajador simultáneamente. Si se ofrecen alternativas, estas se identifican como informativas sin cupo reservado, y se debe volver a comprobar capacidad al elegir.

El mensaje de reserva incluye ID, versión de oferta, tarea, ubicación, horario, remuneración y unidad de pago, transporte, plazo de respuesta, botón o respuesta explícita de aceptar/rechazar, canal de ayuda y aviso de no viajar hasta recibir confirmación. ElevenLabs usa el idioma elegido exclusivamente para accesibilidad. Un audio ambiguo se repregunta; no se interpreta como aceptación.

## 7. Consistencia transaccional e integración backend

### 7.1 Autoridad de estado

El solver nunca ejecuta escrituras directas de contratación. `backend` es dueño de la máquina de estados, reservas, términos, verificación, eventos, y cierres. El módulo `/optimization` devuelve decisiones, no las ejecuta.

Para PostgreSQL: transacciones cortas; bloquear filas de cupos de turnos, trabajadores, recursos de transporte y reservas en un orden canónico. Todos los caminos de escritura deben usar la misma disciplina de bloqueo. Un nivel de aislamiento serializable con reintento puede complementar el esquema; no sustituye restricciones de negocio. SQLite solo para demo local con escrituras serializadas y transacciones `BEGIN IMMEDIATE`; no prometer seguridad multiinstancia sin pruebas.

### 7.2 Commit atómico del plan

1. Recibir `plan_id`, `snapshot_version`, hash de entrada, lista de opciones y expiraciones.
2. Iniciar transacción; bloquear todos los recursos relevantes en orden estable. Validar `snapshot_version` o versiones de cada entidad leída; si cambió una restricción relevante, rollback y reoptimizar.
3. Recalcular cupos y tramos residuales, verificar conflicto temporal, versión de términos, vigencia de elegibilidad, contacto y aceptación futura posible.
4. Crear reservas temporales con `offer_id` único y TTL efectivo; incrementar ocupación de turno y recursos de transporte dentro de la misma transacción. Si una falla, rollback del lote P0; no despachar un subconjunto sin recalcular.
5. Insertar eventos en `outbox` con clave idempotente (`offer_id`, `message_type`, `terms_version`); commit.
6. Worker de outbox entrega vía canal; deduplicación del proveedor si está disponible. Si falla el envío, reintentos acotados y alerta; nunca afirmar que se notificó sin evidencia. La reserva expira/libera conforme a política si no se logra contactar.

### 7.3 Aceptaciones y vencimientos

```text
accept(offer_id, worker_id, terms_version, event_id):
    BEGIN
    lock worker / shift / transport / reservation in canonical order
    if event_id processed: return previous response
    read reservation and current authoritative time
    if worker mismatches or version mismatches: reject / ask to reconfirm
    if state == CONFIRMED and same acceptance: return idempotent success
    if state != RESERVED or expires_at <= now: reject expired; offer replan
    revalidate legal and operational prerequisites
    transition RESERVED -> CONFIRMED
    write acceptance receipt (timestamp, version, channel, message reference)
    insert outbox + record event_id
    COMMIT
```

El cambio reservado→confirmado no consume dos veces capacidad. Al vencer una reserva, comprobar estado y tiempo en la misma transacción que libera plaza y bus. En carrera aceptación/expiración, el estado bloqueado y el reloj del backend determinan una sola transición. Aceptación tardía no resucita oferta vencida, aunque exista un mensaje anterior que no llegó a tiempo; gestionar casos de discrepancia por soporte humano.

Invariantes auditables:

- `confirmed + active_reservations + in_progress <= demand` (contar estados mutuamente excluyentes).
- ocupación de cada tramo ≤ capacidad, sin negativos.
- ningún compromiso activo incompatible por trabajador.
- ninguna confirmación sin aceptación verificable de los términos vigentes.
- ningún mensaje de confirmación si la transacción no hizo commit.
- un webhook duplicado no crea reservas ni confirmaciones adicionales.
- ningún plan modifica términos o compromisos confirmados unilateralmente.

## 8. What-If: diagnóstico prescriptivo y costo marginal

### 8.1 Diagnóstico correcto

Resolver caso base con mismos trabajadores, demanda y recursos. Informar cobertura óptima potencial, déficit por turno y principales restricciones. Separar ausencia de candidatos de competencia global por personas o recursos. Un candidato puede ser compatible con varios turnos y contar solo una vez en capacidad efectiva.

Para cada intervención admisible y acotada, crear una copia inmutable del snapshot, modificar exclusivamente la condición propuesta y resolver de nuevo. Ejemplos: nueva parada en un viaje ya planificado, redistribución de asientos autorizada, ajuste de horario antes de emitir ofertas, convocatoria a un conjunto autorizado. Nunca relajar consentimiento, descanso legal, habilitación obligatoria o requisitos de seguridad.

$$\Delta(a)=Z_1^*(S\oplus a)-Z_1^*(S)$$

Si ambos casos son óptimos certificados, Δ es una diferencia exacta de cobertura factible. Con límites no certificados, mostrar intervalo conservador `[L_a-U_0, U_a-L_0]` donde L es incumbente y U cota superior; si no hay solución válida, mostrar indeterminado. Para restricciones monotónicamente relajadas, se puede truncar límite inferior a cero cuando se ha demostrado inclusión del espacio factible. No sumar Δ de acciones individuales: pueden beneficiar a las mismas personas o competir por capacidad.

### 8.2 Priorización de acciones

Proponer acciones con `delta_coverage`, `cost_clp` (si conocido), `resources_changed`, minutos de viaje afectados, riesgos, supuestos y necesidad de aprobación. Calcular costo por plaza potencial adicional únicamente si Δ>0 y costos conocidos. Orden por mayor Δ y, en empate, menor costo conocido; opciones con costo desconocido claramente etiquetadas. En P1 usar frontera de Pareto, no imponer precio arbitrario de una jornada.

Ejemplo: Fundo B requiere 10 personas; la base permite 7, 3 candidatos disponibles no tienen parada viable. Una parada existente habilitada podría aumentar a 10 si capacidad del viaje y tiempo de ruta lo permiten. Si solo quedan 2 asientos, aumento máximo por esa acción es 2. Si agregar parada retrasa la ruta e invalida otros itinerarios, recalcular todos los afectados. No afirmar automáticamente +3.

### 8.3 Pseudocódigo

```python
def evaluate_what_if(snapshot, action):
    validate_action_whitelist(action)  # no bypass of hard rights/safety
    base = cached_solve(snapshot)
    changed = apply_action_to_copy(snapshot, action)
    validate_snapshot(changed)
    alt = solve_snapshot(changed)
    if not (base.has_incumbent and alt.has_incumbent):
        return {'status': 'UNRESOLVED', 'requires_approval': True}
    certified = base.coverage_proven and alt.coverage_proven
    return {
        'snapshot_id': snapshot.id,
        'base_coverage': base.coverage,
        'alternative_coverage': alt.coverage,
        'delta_coverage': alt.coverage - base.coverage if certified else None,
        'delta_bounds': [alt.coverage-base.coverage_upper_bound,
                         alt.coverage_upper_bound-base.coverage],
        'resources_changed': action.resource_diff,
        'requires_approval': True,
        'is_simulation': True,
    }
```

`has_incumbent` debe derivarse de estados de etapas: OPTIMAL o FEASIBLE en cobertura. El fallback sin solución no es incumbente. Aprobar una intervención crea evento y versión de snapshot nueva; repetir la validación antes de despachar. El endpoint What-If nunca escribe cambios operativos.

## 9. Extensión robusta: optimizar jornadas efectivas bajo incertidumbre (P2)

No desplegar probabilidades personales en P0. La inasistencia puede estar asociada a transporte, condiciones ofrecidas, enfermedad u otros factores que no son responsabilidad del trabajador; un modelo individual puede perpetuar exclusión. Primero medir resultados agregados y causas verificables, con consentimiento y minimización.

### 9.1 Modelo de dos etapas con escenarios

Para estudiar políticas de recuperación, generar escenarios s∈S con probabilidades π_s o escenarios equiponderados sintéticos, que representan aceptación, disponibilidad y fallos de transporte comunes. Usar parámetros globales o por condiciones operativas no sensibles, nunca nacionalidad/idioma ni scoring reputacional. La incertidumbre correlacionada importa: un bus averiado afecta simultáneamente a muchos.

Primera etapa: x_e propuestas iniciales antes de conocer s. Segunda etapa: r_{es} propuestas de recuperación solo tras observar eventos permitidos; a_{es}∈{0,1} indica si la oferta inicial se convierte en jornada efectiva en ese escenario, y b_{es}∈{0,1} si la recuperación lo hace. Definir y_{es}=a_{es}x_e+b_{es}r_{es}, binaria por opción, con restricciones de capacidad, recursos, unicidad y tiempo de la política de escenario. Los compromisos iniciales que no han sido liberados ocupan cupo aunque no se materialice asistencia; modelar `locked_{es}` por separado de y. No permitir recuperación retroactiva ni usar información aún desconocida para elegir acciones.

Objetivo ilustrativo:

$$\max\ \sum_s\pi_s\sum_e y_{es}$$

En empate, maximizar cobertura de peor cola (CVaR inferior o mínimo entre escenarios relevantes), luego preferencias y estabilidad. Si se usa CVaR, para Q_s=Σ_e y_es y nivel de cola α∈(0,1], maximizar `η − (1/α) Σ_s π_s ξ_s`, con ξ_s≥η−Q_s y ξ_s≥0. Es una política adicional, no un sustituto de las restricciones. Los escenarios con la misma historia observada deben compartir decisiones de recuperación hasta que se distingan (no anticipatividad); un árbol de escenarios o simulación con política online resuelve esto.

Esta es una extensión conceptual, no el solver ejecutable P0. Requiere modelo de eventos, estimación de escenarios, validación de calibración y revisión de impacto distributivo. Si se omite no anticipatividad, el resultado es un oráculo optimista, no política desplegable. Priorizar primero política determinista con reoptimización real.

### 9.2 Cuándo agregar ML

Solo con suficientes datos de piloto: tasas de aceptación/asistencia agregadas por condición operacional, errores fuera de muestra, drift, cobertura y análisis de equidad. No usar rechazo como etiqueta negativa de calidad laboral. Validar alternativas simples (tasas agregadas suavizadas) antes de modelos complejos. Modelos de predicción de demanda por faena/fecha y de tiempo de respuesta agregado son candidatos preferibles a predicción individual de confiabilidad.

## 10. Contratos API propuestos

Mantener funciones Python puras inicialmente; desplegar como servicio HTTP solo si la arquitectura del equipo lo requiere. Backend es consumidor autenticado; las rutas públicas de trabajador no exponen el solver ni snapshots. Todos los endpoints internos deben aplicar autorización y versión de esquema.

| Operación | Contrato | Semántica |
|---|---|---|
| `POST /internal/optimization/plan` | `PlanRequest -> PlanResult` | Solo cálculo, sin reservas |
| `POST /internal/optimization/what-if` | `WhatIfRequest -> WhatIfResult` | Escenario read-only |
| `GET /internal/optimization/health` | `{status, version}` | Diagnóstico, sin datos personales |
| `POST /internal/plans/{plan_id}/commit` | Backend `CommitRequest -> CommitResult` | Revalida y reserva con transacción |
| `POST /api/offers/{offer_id}/accept` | Backend aceptación explícita | Idempotente, verifica términos |
| `POST /api/offers/{offer_id}/decline` | Backend rechazo | Libera reserva, sin sanción |

Ejemplo de petición de solver de bajo nivel (la capa de preparación del backend construye opciones y verifica elegibilidad):

```json
{
  "schema_version": "1.0",
  "snapshot_id": "s-20261206-001",
  "snapshot_version": 42,
  "scope_id": "territorio-demo",
  "as_of": "2026-12-06T10:00:00Z",
  "residual": {"fundo-a": 1, "fundo-b": 1},
  "resources": {"viaje-b-tramo-1": 1},
  "options": [
    {"id": "o1", "worker": "w1", "shift": "fundo-a", "preference": 70, "wait_min": 30, "travel_min": 20, "continuity": 0, "resources": [], "old_plan": false},
    {"id": "o2", "worker": "w1", "shift": "fundo-b", "preference": 60, "wait_min": 30, "travel_min": 25, "continuity": 0, "resources": [["viaje-b-tramo-1", 1]], "old_plan": false},
    {"id": "o3", "worker": "w2", "shift": "fundo-a", "preference": 60, "wait_min": 60, "travel_min": 15, "continuity": 0, "resources": [], "old_plan": false}
  ],
  "conflicts": [],
  "policy_version": "YOE-P0-v1"
}
```

Respuesta esperada si todas las etapas terminan óptimas (ejemplo de contrato, no medición real):

```json
{
  "schema_version": "1.0",
  "plan_id": "plan-001",
  "snapshot_id": "s-20261206-001",
  "snapshot_version": 42,
  "selected_option_ids": ["o2", "o3"],
  "coverage": 2,
  "coverage_upper_bound": 2,
  "coverage_proven": true,
  "all_objectives_proven": true,
  "has_incumbent": true,
  "status": "OPTIMAL",
  "deficits": {"fundo-a": 0, "fundo-b": 0},
  "stage_values": {"coverage": 2, "balance": 0, "preference": 120, "waiting": 90, "travel": 40, "stability": 0, "continuity": 0},
  "decision_type": "PROPOSAL_ONLY",
  "policy_version": "YOE-P0-v1",
  "requires_backend_commit": true
}
```

La respuesta real añade `stage_statuses`, tiempos, versión exacta del solver, hash de entrada, `generated_at`, código de fallback y advertencias. `all_objectives_proven` es verdadero solo si se ejecutaron y certificaron todas las etapas activas. No despachar planes con `has_incumbent=false`. HTTP 422 para input inválido; 409 para snapshot obsoleto o conflicto transaccional; 503 para dependencia no disponible. Timeout de optimización con incumbente válido es respuesta normal etiquetada, no error 500.

## 11. Estructura de implementación

```text
optimization/
  pyproject.toml
  README.md
  yunta_opt/
    __init__.py
    contracts.py           # Pydantic, timestamps, esquema, validaciones
    eligibility.py         # reglas duras + códigos de motivo
    snapshot.py            # cálculo residual y hash canónico
    options.py             # opciones/itinerarios + conflictos
    solver.py              # CP-SAT puro; objetivos lexicográficos
    validator.py           # verificador independiente
    service.py             # solve_snapshot, respuesta, métricas
    diagnostics.py         # costo de oportunidad, límites y What-If
    policy.py              # configuración versionada, P0 sin ML
  simulation/
    generate.py            # población, demanda, eventos sintéticos
    world.py               # motor DES, reloj y estado independiente
    policies.py            # B0/B1/B2/B3, misma interfaz
    oracle.py              # enumeración pequeña y techo retrospectivo
    metrics.py             # KPIs, IC y brechas
    run.py                 # CLI reproducible
  tests/
    test_solver.py
    test_eligibility.py
    test_validator.py
    test_what_if.py
    test_events.py
    test_oracle.py
    test_simulation.py
  artifacts/               # excluido de git salvo resultados de demo
```

Integración: `backend` aloja transacciones, outbox, scheduler y endpoints. `agents` estructura ofertas en contratos validados; `channels` y `voice` entregan y reciben consentimientos; `frontend` distingue cobertura potencial, confirmada y efectiva. No duplicar estado del backend en optimizer. Revisar estructura real del repo antes de añadir módulos; si existen equivalentes, extenderlos en vez de crear arquitectura paralela.

Dependencias: Python 3.11+ si coincide con runtime del equipo; `ortools`, `pydantic`, `pytest`; `fastapi` solo si servicio separado. `simpy` opcional; para MVP un `heapq` de eventos es suficiente. Fijar versiones tras prueba de instalación en entorno real. No imponer NumPy: el modelo usa estructuras dispersas y listas.

### Comandos objetivo de entrega

```bash
# Desde raíz; adaptar a packaging real antes de ejecutar
python -m pip install -e './optimization[dev]'
python -m pytest optimization/tests -q
python -m optimization.simulation.run --preset demo --replicas 30 --seed 20261206
python -m optimization.simulation.run --preset benchmark --replicas 120 --seed 20261206
```

Los comandos son contratos de implementación, no comandos ya existentes o ejecutados en el repositorio. Crear CLI `--preset`, `--replicas`, `--seed`, `--out`, `--policy` y `--scenario` según se describe abajo. Si `simulation` se empaqueta bajo otro namespace, actualizar comandos y README.

## 12. Simulación y evaluación comercial rigurosa

### 12.1 Políticas y ablación

Mantener los nombres B0/B1/B2 exigidos por Blueprint. Usar subversiones para separar aporte del motor y recuperación sin romper el pitch:

| Política | Implementación |
|---|---|
| B0 | Coordinación manual realista: orden de contacto, múltiples llamadas, verificación de compatibilidad, reemplazo reactivo con latencias realistas |
| B1 | Canal digital y reservas; FCFS por turno compatible, lista de espera y recuperación local; mismos recursos y latencias digitales que B2 |
| B2-static | Optimización global una vez por lote; reemplazo local equivalente a B1 |
| B2 | Optimización global + reoptimización global por eventos, con reconfirmación operativa común cuando corresponda |
| B2-no-balance | B2 sin etapa de equilibrio; mide cobertura y distribución |
| B2-no-stability | B2 sin penalidad de cambios preliminares; mide churn, no mueve confirmados |
| B2-no-recall | B2 sin reconvocatoria prioritaria; mide acceso de nuevos y recurrentes |
| B3 | B2 + intervención What-If autorizada; recursos adicionales declarados y costos separados |
| ORACLE-static | Enumeración exhaustiva de instancias pequeñas; compara óptimo lexicográfico |
| ORACLE-day | Cota retrospectiva con información perfecta y reglas explícitas, nunca presentada como política ejecutable |

Comparación principal: B2 vs B1 aísla optimización; B2 vs B0 mide paquete digital + optimización. B3 no se usa para atribuir mejora a recursos constantes. No elegir solo escenarios favorables. Reportar escenarios donde B2 empata o pierde y explicar.

### 12.2 Mundo de eventos y aleatoriedad

Mundo DES separado de políticas. Estado real invisible al optimizer; este recibe solo eventos observados. Eventos `worker_available`, `shift_publish`, `offer_sent`, `offer_response`, `reservation_expire`, `transport_failure`, `cancel`, `checkin`, `shift_complete`. Orden de eventos simultáneos por `(timestamp, priority, event_id)`; la prioridad debe reflejar reglas operativas y ser idéntica para todas las estrategias (p.ej. vencimiento exacto antes de aceptación exacta).

**Common Random Numbers (CRN):** usar semilla maestra por escenario y réplica y generar draws estables por identificadores semánticos, no consumir un RNG compartido secuencialmente por política (se desalinearía si una convoca más). Ejemplo: `sha256(seed|replica|worker_id|shift_id|event_type|offer_round)` → uniforme [0,1). Los fallos de bus comparten draw por `trip_id`, creando correlación. Usar mismas realizaciones latentes de disponibilidad y aceptación/asistencia condicionada para las alternativas correspondientes; permitir que el tiempo o términos reales cambien resultados según reglas del mundo explícitas. No mostrar variables latentes al solver.

Para B0/B1/B2, igualar demanda, disponibilidad, capacidades, habilidades y condiciones económicas. Las latencias manuales vs digitales pueden diferir solo en comparación paquete completo, justificadas y sujetas a sensibilidad. Para B1 vs B2, todas las latencias de canal deben ser iguales salvo el tiempo real de solver/orquestación medido.

### 12.3 Matriz de escenarios inicial (todos sintéticos)

| Escenario | Trabajadores | Faenas | Demanda total | Condición |
|---|---:|---:|---:|---|
| Demo mínimo | 10 | 2 | 8 | Compatibilidad asimétrica, 1 bus, 1 cancelación |
| Balance | 100 | 5 | 100 | Alta compatibilidad, recursos suficientes |
| Exceso de oferta | 160 | 6 | 100 | Competencia por oportunidades |
| Escasez estructural | 70 | 6 | 100 | Máximo ≤70 si una jornada/persona |
| Escasez localizada | 110 | 8 | 100 | Sectores con desbalance y habilidades |
| Transporte crítico | 120 | 8 | 100 | Capacidad compartida y avería correlacionada |
| Cancelaciones | 120 | 6 | 100 | Cambios en disponibilidad y aceptación tardía |
| Escala | 1000 | 40 | 850 | Grafo disperso, medir latencia y gap |

Supuestos iniciales de sensibilidad, no estadísticas observadas: aceptación condicional 0.60/0.80/0.95, asistencia condicional 0.75/0.90/0.98, cancelación previa 0.02/0.10/0.20, compatibilidad baja/media/alta definida por generador, latencia de respuesta mediana 2/10/30 minutos. No combinar todas las tasas como eventos independientes si representan causas compartidas; documentar orden causal y evitar contar cancelación y no-show dos veces. Usar diseño base más variación un factor a la vez y escenarios adversos correlacionados. Calibrar con entrevistas y piloto cuando existan datos.

### 12.4 Métricas, análisis y objetivos de validación

| KPI | Definición |
|---|---|
| Jornadas efectivas | Σ jornadas completadas y verificadas |
| Cobertura efectiva | Jornadas efectivas / demanda congelada |
| Cobertura potencial | Bloqueados válidos + óptimo residual sobre demanda abierta, por snapshot; no sumarla a lo largo del día |
| Confirmación | Confirmadas únicas / plazas requeridas; deduplicar por turno y persona |
| No-show | Confirmaciones no canceladas y sin llegada / confirmaciones con turno cerrado |
| Recuperación | Vacantes liberadas y cubiertas a tiempo / vacantes liberadas recuperables, criterio previo; también reportar sobre todas |
| Desplazamiento inútil | Viajes iniciados sin plaza efectiva por fallo de coordinación; definir evidencia y no confundir con rechazo previo |
| Tiempo de coordinación | Publicación→cobertura o cierre; reportar mediana/P90 y censura |
| Equidad | Tasa de propuestas y jornadas por elegibles comparables, distribución de espera, nuevos vs recurrentes |
| Estabilidad | Cambios de propuestas preliminares y mensajes por trabajador; cambios no autorizados de confirmación = 0 |
| Calidad de solver | % etapas óptimas, gap de cobertura, P50/P95/P99 latencia, fallback, errores |
| Seguridad | Cero sobrecupos, doble compromiso, transporte sobrecargado, confirmación sin consentimiento |

Metas de hipótesis (no promesas ni criterio de manipular simulación): +15% relativo en jornadas efectivas si el techo lo permite, −30% relativo de plazas sin cubrir, −50% viajes inútiles, ≥80% recuperación de plazas recuperables y cero violaciones. Evitar fijar +15% si baseline ya cubre >86.96% de demanda: incluso cobertura perfecta no puede lograrlo. Usar meta de reducción de brecha al techo y diferencia absoluta.

Para cada escenario ejecutar 30 réplicas en demo, 120 inicialmente en benchmark y aumentar según precisión observada. Reportar promedio por política, diferencia pareada por réplica, intervalo 95% bootstrap pareado (semilla fija, remuestrear réplicas, no eventos individuales) o t pareado si apropiado. Reportar puntos porcentuales y cambio relativo con denominador explícito; si baseline cero, relativo no definido. No presentar IC de datos sintéticos como incertidumbre de campo.

$$\Delta_{pp}=100(K_{B2}-K_{B1}),\qquad
\Delta_{rel}=100\left(\frac{E_{B2}}{E_{B1}}-1\right).$$

Calcular gap al oráculo en jornadas y fracción de brecha cerrada `(B2−B1)/(Oracle−B1)` solo si denominador >0 y oráculo válido. No promediar ratios de distintas demandas sin indicar ponderación. Mostrar valores de todos los escenarios, incluidos negativos.

Resultados reproducibles: `manifest.json` con versión de código, solver, parámetros, seeds, fecha, supuestos, definición de política; `replicas.csv` con una fila por réplica/escenario/política; `summary.csv` con intervalos; `invariants.json` con violaciones; `report.md` con limitaciones. No usar datos personales de campo en artifacts públicos.

## 13. Pruebas de aceptación y auditoría

### 13.1 Casos unitarios obligatorios

| ID | Entrada | Resultado esperado |
|---|---|---|
| T01 | W1 compatible A/B, W2 solo A, cupos 1/1 | Cobertura óptima 2; W1→B, W2→A |
| T02 | 2 opciones usan mismo único asiento | Máximo 1 aunque sobren plazas |
| T03 | W1 dos turnos simultáneos | Máximo 1 para W1 |
| T04 | 1 turno lleno por confirmado | Residual 0, no propuesta |
| T05 | Reserva activa ocupa último asiento | No sobreasignar ni mover |
| T06 | 3 trabajadores, 8 plazas | Cobertura ≤3, déficit explícito |
| T07 | Sin opciones | Plan vacío factible; óptimo 0 |
| T08 | Residual negativo / IDs duplicados | Error de validación; no despacho |
| T09 | Preferencia de 100 vs otra de 0; asignar 2 requiere opción 0 | Cobertura 2 prevalece |
| T10 | Dos planes con igual cobertura | Etapa 2 y 3 respetadas según política |
| T11 | Candidatos equivalentes, espera diferente | Mayor espera antes de continuidad |
| T12 | Ausencia de historial | Sigue siendo elegible; no bloqueo |
| T13 | Opción antigua infactible tras cambio | Se retira solo propuesta preliminar |
| T14 | Forzar opción reduce máximo | Δ de costo oportunidad correcto |
| T15 | Solver FEASIBLE o UNKNOWN por timeout | Etiquetado correcto, no falso óptimo |
| T16 | What-If habilita 3 personas con solo 2 asientos | Aumento ≤2 |
| T17 | Dos What-If benefician mismo trabajador | No sumar mejoras individuales |
| T18 | Usuario no autoriza contacto / rechaza | No generar oferta; otras oportunidades permitidas |
| T19 | Turnos consecutivos sin tiempo de traslado | Incompatibilidad detectada |
| T20 | Transporte cambia para un confirmado | Escalar; no reasignar unilateralmente |

### 13.2 Pruebas de concurrencia e integración (backend)

C1: diez aceptaciones simultáneas para último cupo, solo una reserva/confirmación válida. C2: webhook duplicado, mismo recibo. C3: dos ofertas incompatibles al mismo trabajador en workers concurrentes, no doble compromiso. C4: expiración y aceptación exactamente simultáneas, transición única. C5: snapshot obsoleto tras publicar plan, commit 409, reoptimización. C6: caída tras commit y antes de enviar mensaje, outbox recupera envío. C7: términos modificados, aceptación de versión antigua rechazada y nueva aceptación solicitada. C8: cancellation + replan, oferta alternativa y nueva aceptación. C9: fallo de envío y TTL, no afirmar contacto. C10: cambio de bus, capacidades coherentes y revisión de compromisos. C11: dos planificadores para ámbitos con bus compartido, capacidad nunca excedida. C12: comprobación de roles/tenants, sin exposición de datos fuera de alcance.

### 13.3 Prueba exhaustiva del solver para instancias pequeñas

Para ≤16 opciones, enumerar 2^|E| subconjuntos, aplicar verificador independiente, calcular tupla objetivo, comparar con CP-SAT cuando todas las etapas son OPTIMAL. Esta prueba evita confiar exclusivamente en el solver como su propio oráculo. Para empates verificar valor de tupla, no ID exacto salvo desempate canónico certificado.

```python
# optimization/tests/test_solver.py (adaptar imports)
from yunta_opt.solver import Option, solve
from yunta_opt.validator import validate_plan


def test_opportunity_cost():
    options = [Option('o1', 'w1', 'A', preference=100),
               Option('o2', 'w1', 'B', preference=0),
               Option('o3', 'w2', 'A', preference=0)]
    p = solve(options, {'A': 1, 'B': 1}, {}, budget_s=5)
    assert p.coverage_proven and p.coverage == 2
    assert set(p.ids) == {'o2', 'o3'}
    validate_plan(p, options, {'A': 1, 'B': 1}, {})
    forced = solve(options, {'A': 1, 'B': 1}, {}, forced=('o1',), budget_s=5)
    assert forced.coverage_proven and forced.coverage == 1


def test_shared_bus():
    options = [Option('a', 'w1', 'A', resources=(('bus1', 1),)),
               Option('b', 'w2', 'B', resources=(('bus1', 1),))]
    p = solve(options, {'A': 1, 'B': 1}, {'bus1': 1}, budget_s=5)
    assert p.coverage_proven and p.coverage == 1
    validate_plan(p, options, {'A': 1, 'B': 1}, {'bus1': 1})
```

Property tests: añadir candidato/opción sin quitar restricciones no reduce óptimo de cobertura; aumentar capacidad no reduce óptimo; eliminar opciones no lo aumenta; añadir preferencia secundaria no cambia cobertura; el orden de input no cambia objetivos certificados; cualquier plan retornado con incumbente pasa verificador. Aclaración: propiedades monotónicas solo comparan snapshots con los demás elementos fijos y óptimos certificados.

## 14. Ejemplo manual de demo con 10 trabajadores

Instancia sintética de diseño, no resultado de software en ejecución. Dos fundos con 4 cupos cada uno. W1/W2 flexibles A/B, W3/W4/W5/W6 solo A, W7/W8/W9 solo B, W10 solo B pero inicialmente sin transporte viable. B posee 4 plazas, y W1/W2 pueden viajar con los recursos existentes; los demás candidatos de B también tienen opciones viables salvo W10.

- FCFS desfavorable: W1,W2,W3,W4 ocupan A; W5,W6 no tienen alternativa; W7,W8,W9 ocupan B. Resultado potencial 7/8 (87,5%), un cupo libre.
- Óptimo global: A=W3,W4,W5,W6; B=W1,W7,W8,W9 (W2 queda disponible). Resultado potencial 8/8 (100%). El incremento relativo de plazas propuestas es 1/7=14,29%; no afirmar jornadas realizadas hasta simular aceptación y asistencia.
- Cancelación de W9 antes de cierre: W2 está libre y compatible; se propone una reserva, solo confirma si acepta. La recuperación puede preservar 8 plazas cubiertas.
- Escenario separado: W1 y W2 dejan de estar disponibles antes de planificar. Base 7/8. What-If habilita una parada para W10 si existe asiento y no invalida otras rutas; techo 8/8, +1 plaza potencial. No presentar el escenario alterado como una mejora con exactamente los mismos recursos de transporte.

Para demo: mostrar primero 7/8 vs 8/8 como caso teórico verificable; después flujo real de reserva, cancelación, reconvocatoria y dashboard. En el panel de simulación, mostrar únicamente resultados producidos por scripts efectivamente ejecutados.

## 15. Plan de implementación por prioridad

| Bloque | Entregable | Dependencia | Criterio de salida |
|---|---|---|---|
| P0-1 | Contratos + fixture demo + elegibilidad | Blueprint y backend | Opciones trazables, timestamps y residual correctos |
| P0-2 | CP-SAT + validator + tests | P0-1 | T01–T15 y prueba exhaustiva pequeña; cobertura certificada |
| P0-3 | Integración por eventos + commit | P0-2/backend | C1–C8, sin violaciones; cancelación recuperada |
| P0-4 | What-If read-only | P0-2 | T16/T17; acción con recursos explícitos |
| P0-5 | Simulación B0/B1/B2 | P0-2/P0-3 | CSV reproducible, comparación pareada y sin datos falsos |
| P0-6 | Dashboard + pitch | Resultados P0 | Distinción potencial/confirmada/efectiva, estados de solver |
| P1 | Horizonte multijornada y recursos por tramo extendidos | P0 estable | Pruebas de horas y descansos, conflictos, latencia |
| P2 | Escenarios y predicción agregada | Datos piloto | Calibración, no anticipatividad, revisión de equidad |

Responsabilidad: Álvaro lidera optimizer/simulación; Tomás mantiene transacciones y contratos; Gabriel valida extracción/evidencia; Miguel canal/voz; Matías dashboard, QA y pitch, según Blueprint v6.0. Acordar interfaz primero; no reescribir módulos ajenos. Congelar P0 antes de incorporar extensiones.

## 16. Observabilidad, operación y gobernanza

Registrar `trace_id`, `snapshot_id`, `plan_id`, `policy_version`, `solver_version`, número de trabajadores/turnos/opciones/recursos, estado de cada etapa, incumbente/cota, duración, retries, motivo de no despacho, resultado del commit, latencia de respuesta y eventos de recuperación. Logs con IDs opacos y retención acordada; no audios ni RUT ni atributos sensibles. Métricas agregadas por ámbito; control de acceso a explicaciones individuales.

SLO inicial de demo: medir P95 de cálculo en instancias pequeñas y medianas, verificar tiempo total desde cancelación hasta nueva oferta. No fijar SLA de producción sin benchmark. Alertas por cualquier violación, estados inesperados, backlog de outbox, datos desactualizados y desvío de capacidad. Ante inconsistencia: detener nuevas reservas del ámbito afectado, preservar compromisos existentes, alertar y reparar bajo revisión humana.

El sistema debe permitir revisión y corrección de disponibilidad, competencias, datos y condiciones; informar al trabajador por qué una oferta no es viable y proporcionar mecanismo de atención. No usar el algoritmo como autoridad para contratación, despido, sanción o remuneración. Auditar cambios de política y documentar aprobación. Los criterios de elegibilidad de empleo y tratamiento de datos deben ser revisados por responsables competentes antes de operar con personas reales.

## 17. Definición de terminado y limitaciones

Se considera listo para demo cuando:

- Motor resuelve al menos dos faenas simultáneas y demuestra costo de oportunidad sin crear recursos.
- Todos los planes despachados pasan validación independiente y commit transaccional.
- Se demuestra cancelación, recuperación y aceptación explícita; no hay cambio unilateral de confirmado.
- What-If calcula diferencia real con solver y snapshot modificado; no valores hardcodeados.
- B0/B1/B2 producen métricas reproducibles y claramente etiquetadas como sintéticas.
- Se reporta cobertura y gap, no se oculta timeout, escasez o resultado negativo.
- No se introducen ML de confiabilidad individual ni listas negras.

**Limitación de esta especificación:** no se ha inspeccionado el código actual de `MatiAlevMe/yunta` ni el de OptiFilas para este diseño, ni se ha ejecutado OR-Tools en el entorno de elaboración. Los fragmentos Python son referencia de implementación, no un módulo instalado o certificado. La sintaxis se comprueba por separado; se requiere ejecutar pruebas con OR-Tools y backend reales. Los parámetros, prioridades lexicográficas, TTL, escenarios y metas son decisiones propuestas, revisables y pendientes de validación operacional. No se reportan ganancias empíricas ni resultados de piloto.

## Referencias técnicas

- Yunta / Cuadrilla AI, Blueprint Maestro Completo v6.0 (5 diciembre 2026), secciones 4–7: matching, objetivos e invariantes, alcance y roles.
- Google OR-Tools, CP-SAT Solver: https://developers.google.com/optimization/cp/cp_solver — estados, coeficientes enteros y método de solución.
- Google OR-Tools, Setting solver limits: https://developers.google.com/optimization/cp/cp_tasks — límites de ejecución.
- Google OR-Tools, Assignment as a Minimum Cost Flow Problem: https://developers.google.com/optimization/flow/assignment_min_cost_flow — alternativa para casos de flujo puro, no reemplazo general de CP-SAT con recursos acoplados.

**Tesis técnica final:** no maximizar una puntuación abstracta de trabajadores, sino oportunidades factibles y jornadas efectivas, preservando elección y compromisos. El valor comercial se demuestra mediante cobertura adicional atribuible a coordinación global, no por añadir recursos ocultos ni por contabilizar propuestas como trabajo realizado.
