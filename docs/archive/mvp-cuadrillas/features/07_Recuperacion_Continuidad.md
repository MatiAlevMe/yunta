# F07 — Recuperación dinámica de vacantes y continuidad laboral

**Prioridad A · impacto, funcionalidad y creatividad.** Dependencias 05, 06. Backend orquesta, optimización calcula. No crear cupos confirmados sin respuesta. No inferir inasistencia a partir de silencio.

## Flujo principal

Una cancelación explícita o expiración legítima libera una plaza antes del cutoff; el servicio identifica `vacancy_id`, consulta candidatos actuales compatibles, prioriza espera voluntaria y cobertura global, ofrece reserva temporal a la siguiente persona; si acepta, se registra reemplazo, si rechaza/expira, se intenta otra persona sin repetir indefinidamente. Si no quedan candidatos o no hay tiempo para desplazarse, dejar déficit visible al contratista. La persona cancelada puede recibir alternativas voluntarias si actualiza disponibilidad y lo solicita; nunca reasignar confirmados unilateralmente. Para continuidad, buscar ofertas que comiencen después del fin de un compromiso y viaje factible; enviar recomendación, no confirmar ni fragmentar contratos.

## Datos y contrato

`Vacancy`: id, tenant_id, faena_id, opened_by_event_id único, cause `CANCELLED|RESERVATION_EXPIRED|CAPACITY_INCREASE`, opened_at, cutoff_at, status `OPEN|OFFERING|RECOVERED|UNFILLED|CLOSED`, current_offer_id, attempts, recovered_assignment_id, version. `RecoveryAttempt`: vacancy_id, worker_id, attempt_no, assignment_id, created_at, expires_at, outcome, reason; único vacancy+attempt_no y una oferta activa por vacante. `POST /api/faenas/{id}/recover` manual idempotente para déficit legítimo sin duplicar vacantes existentes; comando consume `vacancy.opened` (F06/F04). `GET /api/faenas/{id}/recovery` proyección autorizada. Eventos `recovery.offered`, `recovery.completed`, `recovery.exhausted`; `recovery.completed` solo por `assignment.confirmed` correlacionado, no envío.

## Algoritmo

1. Procesar evento deduplicado tras commit; si ya no hay capacidad o faena cerrada, cerrar vacante sin oferta. Recalcular `cutoff=min(start_at - traslado_min - margen, departure_at - margen)` por candidato, si traslado desconocido solicitar aclaración o excluir por inviabilidad no determinada. No ofrecer después de cutoff. Para demo usar tiempos declarados en fixture.
2. Construir snapshot F05 para todas faenas activas, respetar compromisos/reservas. Para vacante, preferir solución que mantenga cobertura global máxima; lista de espera FIFO es desempate dentro de candidatos compatibles que preservan objetivo. No tomar trabajador indispensable de otra faena si reduce cobertura. Registrar motivo.
3. En transacción F06 crear RESERVADA con TTL `min(config_TTL, cutoff-now)`, registrar intento y outbox. Si conflicto de snapshot, recalcular con número de reintentos acotado. No mantener dos reservas para la misma vacante; si la vacante se llena por otra vía, cerrar y cancelar oferta no confirmada con aviso.
4. Respuesta: aceptación confirma por F06; recuperar una vez; rechazo/expiración abre siguiente intento sin duplicar plaza. Un intento rechazado no penaliza futuras faenas; en esta vacante no insistir sin nueva disponibilidad/consentimiento. Al superar `max_attempts` (propuesta 5 configurable) o cutoff, UNFILLED y alerta con motivo.
5. Recordatorio de reconfirmación opcional previo a traslado; `reconfirm_status=REQUESTED|ACKNOWLEDGED|UNKNOWN`; silencio genera alerta de riesgo, jamás cancela automáticamente una confirmación. No reemplazar después del inicio sin protocolo laboral y revisión humana.

## UI y métricas

Tarjeta de faena con déficit, vacantes en recuperación, candidato/estado solo autorizado, tiempo transcurrido, próximo paso. Timeline cancelación → liberación → nueva oferta → aceptación. Trabajador recibe mensaje breve con plazo real y condiciones. Métricas: `recovered_vacancies/eligible_opened_vacancies` con ventana y denominador; tiempo cancelación a confirmación p50/p90; intentos por recuperación; `UNFILLED` razones. No contar plaza originalmente no cubierta como «recuperada por cancelación»; separar causas. No prometer asistencia.

## Tareas y pruebas

- Suscriptor/outbox idempotente y máquina de vacantes; clock/job inyectable, sin loops infinitos ni llamadas a proveedor bajo lock.
- Integrar solver y F06, filtro corte/espera, manual retry y proyección UI. Probar con mock solver y solver real.
- R01 cancelación A antes del cutoff y W05 acepta: una plaza recuperada; R02 rechazo y siguiente acepta; R03 expiración, candidato siguiente; R04 duplicado/reordenamiento no duplica reserva; R05 cancelaciones simultáneas múltiples no sobrecupo; R06 candidato incompatible descartado con razón; R07 sin transporte/tiempo → UNFILLED; R08 ausencia de respuesta reconfirmación conserva CONFIRMADA; R09 no-show tardío no activa reemplazo automático; R10 caída de proceso después de commit retoma outbox; R11 snapshot stale no reasigna confirmados; R12 faena B recibe recomendación futura con disponibilidad real.

**DoD:** flujo en vivo cancelación → reserva nueva → aceptación explícita → panel, evidencia de tiempo y cero duplicados; mostrar déficit honesto si no hay solución. No implementar ML de no-show ni penalización.
