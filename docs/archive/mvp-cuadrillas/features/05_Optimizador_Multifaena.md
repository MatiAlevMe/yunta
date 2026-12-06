# F05 — Motor matemático determinista de optimización multifaena

**Prioridad A máxima · creatividad y complejidad técnica; impacto medido por F15.** Dependencias 01, 03, 04, 06. Consumidores 07, 08, 14, 15. Propiedad `optimization/`. No crear un motor alternativo en agentes o frontend. El algoritmo propone, backend reserva, trabajador confirma.

## Problema

Dadas varias faenas simultáneas y trabajadores disponibles, evitar que el método greedy llene una faena usando personas que son las únicas compatibles con otra. Maximizar cobertura factible del conjunto y respetar preferencias/continuidad/transporte sin sobrecupos ni doble compromiso. No optimizar número de mensajes ni confirmaciones ficticias. KPI final jornadas efectivamente completadas; el objetivo de asignación es proxy de cobertura, no garantía de asistencia. No usar ML sin históricos, ni estimaciones de asistencia basadas en reputación.

## Contrato puro

`OptimizationInput`: tenant_id, snapshot_version/hash, now UTC, workers (id, intervalos, skills, transport_options, preferencias), faenas publicadas (id, intervalo, capacidad residual, skills, opciones de transporte y restricciones), compromisos/reservas vigentes y ocupación de recursos, horizon_end, config_version. `OptimizationResult`: solver_status `OPTIMAL|FEASIBLE|TIMEOUT|INFEASIBLE|INVALID`, proposals `[{worker_id,faena_id,transport_option_id,reason_codes,preference_score}]`, uncovered_by_faena, excluded_by_reason (personas únicas + múltiples etiquetas), objective_vector, bound/gap si disponible, runtime_ms, input_hash, config_version. Propuesta no es reserva; input inmutable y sin datos de contacto. Endpoint `POST /api/optimization/propose` usa snapshot generado por servidor; no confiar en capacidades recibidas por UI. `solve(input)` sin DB, red ni side effects.

## Compatibilidad y formulación

Construir alternativas `(i,j,k)` trabajador i, tramo/faena j y opción de transporte k; si auto, k=SELF sin bus. Filtro duro: perfil activo y disponibilidad conocida que cubra jornada+traslado declarado necesario, habilidades requeridas declaradas, horario/transportes físicamente viables, faena abierta y cutoff vigente, sin superposición con compromiso existente, sin exclusión por atributos sensibles. Si datos críticos faltan, motivo `UNKNOWN_AVAILABILITY|UNKNOWN_TRANSPORT`, no asumir. Preferencia por horario/zona no dura salvo requisito elegido por trabajador. Croma no altera ranking ni elegibilidad automática; revisión humana de requisitos legales.

Variables binarias `x[i,j,k]`; `u[j]≥0` déficit; `d[j]` cupos residuales después de reservas y confirmados (incluye restricciones transporte ocupadas). Restricciones:

```text
sum_i,k x[i,j,k] + u[j] = d[j]                         para cada j
sum_k x[i,j,k] <= 1                                    para cada i,j
sum_(j,k) activos en clique temporal c x[i,j,k] <= 1    para cada i,c
sum_(i,j,k) que usan recurso r x[i,j,k] <= cap_rest[r]  para cada r/tramo
x[i,j,k]=0 si alternativa incompatible
```

Claves de tiempo: intervalos semiabiertos; si viaje entre faenas no es factible, añadir aristas de conflicto aunque los turnos no se solapen; demo con faenas simultáneas. Recursos bus compartidos se descuentan globalmente, no por faena. En cada snapshot excluir personas con oferta/reserva activa incompatible según política F06; oferta sin reserva no garantiza cupo. No desplazar confirmados para mejorar score. `u` permite solución cero, por tanto déficit no implica problema matemático infeasible; INVALID para datos inconsistentes.

## Objetivo lexicográfico (propuesta)

1. Maximizar `sum x` (o suma de jornadas-tramo; no confundir trabajadores únicos).
2. Manteniendo óptimo del paso 1, maximizar preferencias declaradas y oportunidad justa (normalizar enteros; configurar rangos y documentar). Historial positivo F10 **desactivado por defecto** hasta ADR y evaluación de sesgo; si aprobado, desempate limitado, no barrera.
3. Manteniendo anteriores, maximizar continuidad en turnos compatibles deseados, minimizar desplazamiento conocido; desconocido no recibe puntaje favorable artificial. No inventar tiempo de viaje.
4. Desempate estable por orden de espera, worker_id/faena_id/transport_id y seed fija. Implementar lexicográfico por optimizaciones sucesivas fijando óptimos, no pesos arbitrarios que sacrifiquen cobertura. Si timeout antes de óptimo, indicar FEASIBLE y cota si existe, no etiquetar óptimo. Timeout no puede ejecutar propuestas no validadas.

Solución candidata: CP-SAT/flujo máximo según restricciones y ADR. Con 8–10 personas y 2 faenas, búsqueda exacta/backtracking con poda determinista también viable sin librería nueva; documentar límite de escala y timeout, evitar factorial sin cota. Si librería autorizada, fijar seed, número de threads para reproducibilidad, versión y tiempo. Fallback greedy determinista con `FEASIBLE` y razón; verificar invariantes. No afirmar optimización global si fallback solo heurístico. No añadir OR-Tools sin autorización.

## Fixture adversarial obligatorio

A cap=2, B cap=2, simultáneas, A/B requieren cosecha. W01 y W02 compatibles A/B; W03 y W04 solo A. Un greedy A-first que ocupa W01,W02 deja B vacío (2/4); óptimo asigna W03,W04 a A, W01,W02 a B (4/4). Es prueba matemática sintética, no impacto real. Agregar W05 en espera, W06 incompatible transporte y W07–W10 escenarios adicionales. Para What-If, B cap=3 con 2 elegibles y W06 desbloqueable por parada norte, fixture específico sin conflicto oculto.

## Integración y pruebas

- `build_snapshot` en backend, `validate_solution` independiente del solver, luego `offer` F06 revalida versión, locks y capacidad. Si estado cambió, recomputar; no ejecutar resultados viejos. `solve` se usa en F08 con copia de snapshot y en F15 con simulación aislada.
- Razones auditables: códigos `SKILL_MISMATCH`, `TIME_CONFLICT`, `TRANSPORT_UNAVAILABLE`, `CAPACITY`, `UNKNOWN_DATA`, `NOT_PUBLISHED`, `ALREADY_COMMITTED`; razones múltiples no sumables. Mostrar personas compatibles pero no seleccionadas por capacidad, no etiquetar inaptas.
- Pruebas exactas con enumeración independiente para instancias pequeñas, propiedades random (capacidad, no duplicados, no solapamiento, no atributos sensibles, bus), determinismo, cero cupos, sin candidatos, datos incompletos, opción múltiple, horarios consecutivos con viaje, recurso compartido, concurrencia al aplicar, timeout y fallback. Prueba monotónica: agregar opción manteniendo demás restricciones no reduce óptimo de cobertura (si se reporta menor, revisar estado/cota).
- Medir p50/p95 runtime en máquina local para tamaños demo y escenarios 10/50/100/500 (según límite, no prometer tiempos). Registrar solver status, config y tiempos reales. Comparar con baseline F15 bajo mismas reglas y recursos.

**DoD:** fixture adversarial da 4/4 con prueba de optimalidad o enumeración, no violaciones en tests, integración F06 con rechazo de snapshot stale, What-If reutiliza el mismo `solve`. Mostrar resultado, razón y cobertura potencial, nunca decir 4 trabajadores ya asistieron.
