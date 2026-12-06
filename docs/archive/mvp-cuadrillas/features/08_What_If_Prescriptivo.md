# F08 — Simulador What-If prescriptivo conectado a ejecución

**Prioridad A máxima · creatividad, funcionalidad, complejidad.** Depende 05, 06, 07, 04; F14 extensión económica. Propiedad optimización (simulación pura) + backend (aplicación) + frontend. Propuesta fuera de P0 actual, requiere aprobación. No crear otra función objetivo ni modificar estado al simular.

## Historia y valor

Contratista ve que B requiere 3 cupos y solo 2 son alcanzables. El sistema explica que W06 es compatible en habilidad/horario pero no tiene acceso a paradero existente. Simula añadir parada norte con capacidad y horario declarados, recalcula cobertura con mismo motor, muestra diferencia y afectados; al aprobar, aplica cambio de faena, vuelve a validar snapshot y lanza convocatorias reales a candidatos liberados. El incremento es potencial hasta aceptación y jornada validada. No autorizar automáticamente gasto ni prometer trabajadores.

## Modelo y API

`ScenarioRequest` `{faena_ids,changes:[{kind:"ADD_PICKUP",faena_id,pickup_zone,departure_at,seats,resource_id?}],expected_snapshot_version}`. Demo soporta ADD_PICKUP; otros tipos `ADJUST_START_END`, `ADJUST_PAY`, `INCREASE_SEATS` solo si F04 y autorización lo permiten, no añadir alcance inútil. `ScenarioResult` `{scenario_id,snapshot_hash,baseline:{covered,required,uncovered_by_faena,solver_status},proposed:{...},delta_potential,affected_worker_ids,reason_codes,assumptions,expires_at,status,version,optimality}`. Mostrar candidatos solo con autorización, no domicilios. `POST /api/scenarios` valida cambios, ejecuta solve en snapshot original y copia, registra resultado sin mutaciones operacionales; `POST /api/scenarios/{id}/apply` `{expected_version,expected_snapshot_hash,approve:true}` rol contratista, idempotente; `GET /api/scenarios/{id}`. Estado `SIMULATED|APPLIED|STALE|EXPIRED|REJECTED`. `apply` nunca acepta por trabajador.

## Diagnóstico y motor

Clasificar brecha con códigos F05 por persona y alternativas; no sumar razones solapadas como trabajadores distintos. Mostrar `missing_data`, `known_incompatible`, `eligible_not_selected`, `declined`, `pending_response` separados. Una causa no se infiere de «no respondió». Calcular baseline con mismos compromisos vigentes y mismo horizonte, `C0=occupied_confirmed+max_proposals` (reportar reservas y confirmados por separado, evitar doble conteo; cobertura potencial incluye reservas vigentes solo como capacidad retenida, no asistencia). Comparar `C1` después del cambio; objetivo global, no subir B a costa de A sin mostrar efecto. Si solución no óptima, reportar cota/heurística y advertencia; no afirmar diagnóstico causal garantizado.

Aplicación:
```text
snapshot S -> solve(S) -> S' = copy(S) + validated change -> solve(S')
show baseline, proposed, delta, constraints, affected, assumptions
human approve -> transaction verify snapshot/versions and unchanged commitments
  apply resource change through F04; event scenario.applied, outbox for replan
commit -> recompute on fresh snapshot -> F06 offers -> F07 recovery -> explicit accept
```

Si versión stale, 409, simular nuevamente y volver a confirmar; no aplicar resultado viejo. Para cambio material de pago/horario, invalidar ofertas no confirmadas y proteger compromisos (no cambiar confirmados sin nueva aceptación/revisión). Solo agregar transporte si se declara disponible; aprobación es registro operacional, no reserva real de bus con terceros. Mantener coste y restricciones reales como inputs, no inventar. Un escenario sin mejora puede mostrarse, no disparar convocatorias innecesarias.

## UI

Vista déficit `2/3 potencial` y `confirmados 1/3` por separado. Botón «Simular parada Norte», formulario editable de horario/cupos/costo opcional F14, resultado antes/después global y por faena, causas y supuestos, «Aplicar cambio y convocar» con confirmación humana. Carga/timeout/stale/error explícitos. Tras aplicar, estado `convocatorias pendientes` y evolución de respuestas; no animar confirmación inexistente. Demo con fixture fijo que da delta 1 verificable, no hardcodear porcentajes en frontend.

## Pruebas

W01 simulación no cambia DB/outbox; W02 W06 desbloqueado y +1 global sin romper A; W03 añadir parada no útil → delta 0; W04 bus compartido respeta capacidad; W05 versiones cambiadas por aceptación → STALE, sin efectos; W06 apply duplicado genera un cambio; W07 cambio de términos materiales no reescribe recibos; W08 solver timeout muestra FEASIBLE/no recomendación categórica; W09 otro tenant no lee/aplica; W10 apply real dispara oferta, no confirmación hasta aceptación; W11 causas múltiples no sumadas; W12 F14 no modifica solver; W13 volver a simular tras aplicación no reutiliza baseline viejo.

**DoD:** demo de diagnóstico, simulación real, autorización, convocatoria por canal y aceptación; guardar snapshot hash, resultado y eventos. Si el transporte no se implementó, no afirmar que la acción está conectada a ejecución. No prometer ahorro/ROI sin F14 inputs.
