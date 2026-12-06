# F14 — What-If económico: costo incremental, rentabilidad y punto de equilibrio

**Prioridad B de alto impacto · impacto, creatividad y argumento B2B.** Extensión nueva de F08, no aprobada por ADR. No es otro solver ni motor de pagos; utiliza resultados potenciales del mismo optimizador. No dar consejo financiero/legal ni ejecutar gasto real. Hipótesis económicas declaradas por contratista o fixture synthetic; ninguna cifra de ahorro se afirma como real.

## Historia

Al simular habilitar una parada, el sistema muestra +Δ cupos potenciales y pregunta cuánto costaría la acción y cuál es la contribución marginal de una jornada adicional (ingreso incremental menos costos variables de esa jornada, incluida remuneración si corresponde). Estima beneficio neto, punto de equilibrio, costo por jornada adicional y sensibilidad a realización efectiva. Permite comparar 2–3 alternativas factibles si están soportadas por F08 (demo añadir parada vs. no actuar, o diferentes paradas/capacidades). Contratista elige y autoriza acción; no reservar bus, contratar o desembolsar dinero automáticamente.

## Modelo/contrato

`EconomicsInput`: scenario_id, scenario_version, currency, `incremental_action_cost_minor` entero ≥0 (bus, combustible, cambio de horario u otros costos directos de acción), `contribution_per_extra_jornada_minor` entero con signo (neto de costos variables, explicar), `realization_rate_bps` 0..10000 (supuesto del usuario, no modelo de inasistencia), `assumptions_source=DECLARED|SYNTHETIC`, `note`, `cost_scope` (evitar doble conteo), opcional costo incremental sobre jornadas existentes (ej. alza pago a todos) como campo separado si aplicable. Si falta información crítica, estado INCOMPLETE, no inventar default. Escenarios comparables misma moneda, cohorte, horizonte y alcance. `POST /api/scenarios/{id}/economics` calcula y persiste resultado versionado sin side effects, `GET /api/scenarios/{id}/economics`, `POST /api/scenarios/compare` opcional con IDs vigentes. F08 apply no depende de rentabilidad, puede exigir nueva confirmación humana si cambian costos/versiones.

## Fórmulas y unidades

Sea `d = C1 - C0` de cobertura potencial global (puede ser 0 o negativo, no truncar pérdidas). `q` supuesto tasa realización [0,1] para delta positivo; para delta negativo reportar pérdida potencial y supuesto explícito, no maquillar. Para caso simple d≥0:

```text
expected_additional_jornadas = d * q
expected_incremental_contribution = expected_additional_jornadas * m
net_benefit = expected_incremental_contribution - c_action - c_existing
ROI = net_benefit / (c_action + c_existing)   si costo > 0
cost_per_expected_jornada = (c_action + c_existing) / expected_additional_jornadas  si > 0
break_even_completed_jornadas = ceil((c_action + c_existing)/m)  si m>0
break_even_realization_rate = (c_action+c_existing)/(d*m)   si d>0 y m>0
```

Usar `Decimal` o aritmética racional de enteros/bps, redondeo de moneda explícito, no floats para dinero, no redondear jornadas esperadas a enteros antes del cálculo. Si costo=0 ROI N/A, si m≤0 equilibrio N/A (explicar), si d=0 costo por jornada N/A; si tasa equilibrio >100% acción no recupera costo bajo supuestos. Si d<0 mostrar pérdida de cobertura y usar tasa supuesta para valor perdido con signo, marcar opción dominada por cobertura salvo razón documentada. Si cambiar remuneración de personas existentes, `c_existing` contabiliza todos los afectados, no solo extras; no restar remuneración dos veces cuando m ya es neto. Para m heterogéneo, extensión suma por faena `Σ delta_j*q_j*m_j`, no usar promedio arbitrario; demo homogénea. Diferenciar capacidad potencial de jornadas esperadas y efectivas.

## Ejemplo comprobable (sintético)

Parada desbloquea 3 jornadas potenciales; contribución marginal 50.000 CLP/jornada, costo 80.000 CLP, q=0,8. Jornadas esperadas 2,4; contribución esperada 120.000; beneficio neto 40.000; ROI 50%; equilibrio 2 jornadas completadas; tasa equilibrio 53,33%. Con q=0,5: contribución 75.000; neto −5.000. Es ejercicio hipotético; no cifra de piloto ni utilidad garantizada.

## UI/decisión

Tarjeta de escenario con entradas etiquetadas (CLP, costo total acción, contribución neta por jornada, tasa supuesta). Mostrar tres sensibilidades configurables (p. ej. q−20 puntos, q, q+20 acotadas) o slider, resultado derivado del backend; UI no decide. Tabla alternativas con Δ global, costos, neto, ROI o N/A, equilibrio, solver status y fecha. Orden opcional: mayor cobertura factible primero y beneficio como criterio secundario; si usuario pide maximizar beneficio, filtrar acciones que cumplan umbral de cobertura declarado y mostrar tradeoff. No sacrificar seguridad, pago justo o preferencias; no recomendar bajar remuneración ni cambiar compromiso vigente. Si no hay datos o solver FEASIBLE, mostrar estimación condicionada, no «óptimo económico».

## Pruebas y DoD

EC01 ejemplo 40.000 y 50%; EC02 q=0,5 da −5.000; EC03 costo cero ROI N/A; EC04 d=0 y c>0 neto negativo; EC05 m=0/negativo sin equilibrio; EC06 q fuera rango rechazo; EC07 monedas diferentes rechazo comparación; EC08 snapshot stale no aplicar; EC09 alza pago cuenta costo existente una vez; EC10 cifras grandes/redondeo determinista; EC11 desconocido no default inventado; EC12 simular no cambia cupos ni envía mensajes; EC13 aplicación usa F08 y espera aceptación. Unit tests de función pura + contrato backend + UI. **DoD:** tarjeta económica funciona sobre resultado real F08, modificar supuesto recalcula, comparar y aprobar alternativa con trazabilidad. Etiqueta «estimación bajo supuestos» visible. Medir valor comercial en piloto, no afirmar disposición a pagar probada.
