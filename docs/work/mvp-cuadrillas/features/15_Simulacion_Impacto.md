# F15 — Simulación reproducible B0/B1/B2 y evidencia cuantitativa de impacto

**Prioridad A máxima · Impacto 35% y complejidad técnica 15%.** Depende de 05–08, 13 y opcionalmente 14. Propiedad optimización + QA. No hacer benchmarking selectivo ni ajustar parámetros para fabricar resultados favorables. Se ejecuta localmente en modo aislado, sin mensajes reales ni cambios en producción. El resultado puede ser positivo, nulo o negativo.

## 1. Pregunta experimental

¿La coordinación multifaena, el control de cupos y la recuperación dinámica de vacantes permiten concretar más jornadas que la coordinación manual o digital sin optimización, manteniendo igual demanda, conjunto de trabajadores, restricciones físicas y capacidad de transporte? ¿Cuánto del beneficio proviene de cada mecanismo? ¿Qué ocurre si el canal falla, la aceptación es baja o hay alta saturación?

No confundir cupos confirmados, llegadas, jornadas trabajadas y jornadas confirmadas bilateralmente. El objetivo principal es jornadas efectivamente trabajadas en el mundo sintético. Yunta Proof mide evidencia operacional, no sustituye el ground truth del simulador.

## 2. Baselines y ablaciones

| Preset | Conducta | Restricciones compartidas |
|---|---|---|
| B0_manual | Convocatoria aislada por faena, orden FIFO de contacto/llegada; confirmación manual, candidatos pueden intentar viajar sin saber cupo; recuperación manual con latencia parametrizada. | Misma capacidad, habilidades, disponibilidad, posibilidad de traslado, oferta, preferencias y realizaciones aleatorias. |
| B1_digital | Cupos transaccionales y lista de espera digital por faena; regla greedy/FIFO local; reemplazo simple con misma latencia de canal parametrizada. | No optimización global; no crear una baseline deliberadamente defectuosa. |
| B2_yunta | F05 global + F06 + F07 recuperación y preferencias, restricciones de transporte; What-If diagnóstico puede evaluarse aparte. | Sin aumentar plazas/bus por defecto. |
| B2_transport | B2 + acción de transporte autorizada con costo; comparar contra B0/B1 con mismo recurso adicional para aislar efecto. | Reportar cambio de capacidad y costo explícitos; no atribuirlo exclusivamente a software. |
| B2_no_recovery | B2 sin recuperación dinámica, mismas demás reglas. | Ablación de recuperación. |
| B2_no_global | B2 con matching local, mismas reglas de cupos/recuperación. | Ablación de optimización global. |

B0 no debe infringir artificialmente restricciones físicas ni simular fraude; distinguir intentos de doble compromiso de jornadas imposibles. Modelar políticas manuales plausibles y parametrizadas, con supuestos documentados y análisis de sensibilidad. Si la latencia manual es desconocida, no presentarla como medida empírica. Comparar B1 con mismo canal, latencias, recursos y oportunidades de reemplazo para aislar el aporte incremental del motor.

## 3. Arquitectura experimental

Crear `optimization/simulation/` si se aprueba; engine puro de eventos discretos con reloj simulado y priority queue (`time, sequence, event_id`), sin sleeps, HTTP, DB real, audio ni pagos. Reutilizar `solve()` y reglas puras de compatibilidad F05/F06; documentar diferencias si el simulador modela una abstracción. Separar generador, políticas, motor de eventos, métricas y reporte. Propuesta CLI desde raíz `python -m optimization.simulation --config <path> --seeds 100 --out <path>`; adaptar a estructura aprobada. No agregar dependencias sin ADR; bootstrap y estadísticas pueden implementarse con biblioteca estándar o librería ya autorizada.

Entidades del mundo: `worker_truth` (disponibilidad real, skills, transporte, preferencias, tiempo de traslado, propensity sintética), `faena` (inicio, fin, cupo, requisitos, transporte), `observed_profile` (puede contener campos desconocidos), `policy_state` (mensajes, ofertas, reservas, confirmaciones, cancelaciones), `truth_events` (llegada, finalización). Eventos: `FAENA_PUBLISHED`, `OFFER`, `MESSAGE_DELIVERED`, `RESPONSE`, `RESERVATION_EXPIRED`, `CANCEL`, `DEPART`, `ARRIVE`, `START`, `FINISH`, `ACK`, `CLOSE`. Prioridad temporal para eventos simultáneos explícita y estable; ejecutar mismo orden en todas políticas. El simulador no puede acceder a futuros resultados aleatorios al decidir (sin oráculo); para B0 viajes sin cupo modelar salida real previa a confirmación, no convertir automáticamente cada aviso en viaje evitado.

## 4. Common random numbers y diseño de escenarios

Generar mundo por `(scenario_id,seed)` una vez y reutilizarlo en todas políticas. Para evitar desalineación de RNG por distinto número de llamadas, generar resultados exógenos con claves estables `hash(seed,worker_id,faena_id,event_kind,attempt_index)` o tablas pre-generadas; no usar hash() de Python dependiente de proceso. Separar seed de solver/desempate y mundo. Decisiones de aceptación dependen de condiciones ofrecidas y disponibilidad, no de preset; mismas draw condicionadas a la misma oferta. No reutilizar resultados reales inventados. Fijar seeds, horizonte, distribuciones, unidades y config versionada. Escenarios propuestos (sintéticos):

- `adversarial_2x4`: fixture F05 exacto para verificar matching (no inferencia estadística).
- `demo_2x10`: dos faenas, 8–10 personas, exceso A, déficit B, cancelación antes del cutoff y parada desbloqueable.
- `balanced`: 2–5 faenas, demanda cercana a oferta, compatibilidad alta; esperar poca mejora si baseline ya eficiente.
- `localized_shortage`: 5–10 faenas, habilidades/transporte heterogéneos, déficit localizado y exceso cercano.
- `cancellations`: variación baja/media/alta (parámetros sintéticos 0%, 10%, 25% como puntos de sensibilidad, no estadísticas de Chile).
- `transport_barrier`: recursos compartidos, parada inaccesible y capacidad fija; separar B2_transport.
- `low_connectivity`: retrasos/pérdidas de entrega, aceptación tardía, falta de ACK; no inferir inasistencia.
- `saturated`: demanda > oferta físicamente disponible; no prometer superar límite de capacidad.

Config JSON/YAML si parser autorizado: `{scenario_id,horizon,worker_count,faena_count,capacity_vector,arrival_model,cancel_rate,acceptance_model,transport_model,manual_latency,channel_latency,seed_start,replicates,policy_versions}`. Validar rangos, incluir supuestos/unidades en output. Empezar con 30 réplicas para smoke; objetivo candidato 100+ pares por escenario si runtime permite; informar número ejecutado, no completar faltantes con promedios. No elegir solo seeds favorables. Configuración final congelada antes de evaluación, separar tuning de holdout.

## 5. Métricas y estimadores

`required_jornadas = sum(capacity)` en cohorte predefinida; políticas comparadas con misma cohorte. `effective_jornadas` = count de asignaciones-tramo con evento FINISH truth válido (sin duplicados ni doble asistencia), no ACK ni cupo. `coverage_actual=effective/required`; si denominator=0 N/A. `confirmed_coverage`, `arrival_coverage`, `bilateral_verified_coverage` por separado. Diferencia absoluta en jornadas, diferencia en puntos porcentuales y mejora relativa `(B2-B0)/B0` solo si B0>0. Viajes inútiles = eventos DEPART sin cupo/trabajo en destino al final, clasificar causas; reducción = diferencia emparejada, no número de mensajes. `recovery_rate=confirmed_replacements/eligible_vacancies`, `recovery_to_finish_rate` adicional. `admin_minutes` = suma de acciones humanas * duración declarada; marcar modelo estimativo, no ahorro medido. `time_to_recover` cancelación a aceptación reemplazo, reportar censurados/no recuperados y tasa. `violations` por sobrecupo/doble compromiso/confirmación sin aceptación/capacidad bus deben ser 0 en B1/B2. Métricas equidad: cobertura por zona/skill operacional, nuevos vs recurrentes si procede, sin atributos sensibles ni score punitivo; informar grupos con n pequeño.

Por escenario, seed y política guardar métrica cruda. Para diferencia paired `d_s=m(B2,s)-m(B0,s)`, reportar media, mediana, n, desviación, IC 95% por bootstrap pareado reproducible (p. ej. 2.000 resamples, seed fija), o t-interval si justificado; documentar método. Reportar también B2-B1 y ablaciones. Para proporciones, declarar si se promedia tasas por réplica o se agregan numeradores/denominadores; no mezclar. Si IC cruza cero, decir no hay evidencia concluyente bajo escenario. Si B2 pierde, investigar causas y reportar. No usar inferencia de piloto a partir de simulación.

## 6. Artefactos y dashboard

Salida por corrida: `manifest.json` (schema_version, commit, config_hash, seeds, timestamps, solver config, synthetic=true, runtime), `runs.csv` (scenario,seed,policy,raw counts, metrics, violations), `summary.json` (comparison, point estimate, interval, n, denominadores, provenance), `events_sample.jsonl` (muestra sintética, sin contacto), `report.md` (supuestos, resultados y limitaciones). Validar schema antes de que F11 lo lea. No guardar datos reales ni API keys; artefactos de demo reproducibles y pequeños, no subir enormes traces a Git. Registrar comando exacto y hashes. Generar gráfica B0/B1/B2 con eje y y unidad claros, no truncar ejes de forma engañosa. UI distingue simulación de eventos en vivo. No inventar resultados iniciales: mostrar `sin corrida`.

## 7. Pruebas obligatorias

- S01 fixture adversarial B2=4/4 factibles y B1 adversarial local=2/4 bajo orden declarado; validar resultado por enumeración.
- S02 mismo seed/config → mismo resultado y world hash (excluir runtime/timestamp del hash lógico).
- S03 invariantes en todos eventos B1/B2; fallo aborta corrida y se reporta, no ignorar.
- S04 todas políticas reciben mismo mundo exógeno y recursos; B2_transport separado.
- S05 cero demanda/cero trabajadores/división por cero → N/A correcto.
- S06 no respuesta/cancelaciones tardías no generan confirmación falsa ni finalización imposible.
- S07 Proof ACK incompleto no cambia ground truth de FINISH.
- S08 baseline eficiente y sin restricciones: B2 no inventa ventaja.
- S09 sin recuperación: no eventos de reemplazo dinámico; verificar ablación.
- S10 prueba de métricas manual con 4 casos conocidos, incluido viaje sin cupo y recuperación parcial.
- S11 seed/resampling reproducible, resultados nulos/negativos reportados.
- S12 artefacto inválido o faltante no muestra datos fake en UI.
- S13 estrés/timeout reporta fallo y tamaño, no elimina corridas silenciosamente.

**DoD:** script ejecutable local, comparación reproducible y auditable, CI no requerida, informe de resultados reales obtenidos en simulación, cero violaciones en B2, evidencia de límites. No fijar +10%, +20% o 97/100 como resultado obligado. El éxito es medir de forma honesta y demostrar mecanismo, no optimizar cifras del pitch.
