# F13 — Yunta Proof: registro bilateral de jornadas realizadas

**Prioridad B de alto impacto · impacto y funcionalidad.** Extensión nueva de la conversación, no aprobada por ADR. Depende 06, 16; alimenta 10, 11, 12 y 15. Es registro operacional bilateral, no certificación oficial, asistencia legal, pago ni firma. No introducir biometría, geolocalización permanente o blockchain. Meta: diferenciar cupo confirmado, llegada y jornada completada; medir la variable objetivo correcta.

## Historia y flujo

1. Tras aceptación F06, generar código opaco de llegada asociado a asignación y ventana de faena. Trabajador obtiene código por canal autorizado, preferiblemente QR opcional o texto corto; nunca datos personales en QR. Contratista valida al llegar; si sin señal, captura local F16 y marca pendiente, no verificado hasta servidor.
2. Contratista registra salida con timestamp y confirmación de jornada realizada; trabajador recibe resumen de jornada y acepta o disputa. El trabajador también puede iniciar reporte de salida; falta de respuesta queda pendiente, no se convierte en fraude ni inasistencia. Ambas partes pueden señalar error.
3. `VERIFIED_BILATERAL` solo con llegada/salida válidas y dos ACK explícitos de la misma versión de resumen. Si discrepancia, `DISPUTED` y revisión humana, sin contar como completada bilateral. No requiere confirmar pago; remuneración acordada se muestra como declarada, confirmación de pago es ítem separado de F10.
4. Historial de trabajador y dashboard se actualizan con eventos; si hay corrección se invalida anterior ACK cuando cambien hechos materiales, se preserva historial y se recalcula KPI. Nunca crear prueba si no existe confirmación de cupo válida.

## Estados y modelo

`JornadaProof` único assignment_id, tenant, `status=PENDING_CHECKIN|CHECKIN_PENDING_SYNC|ARRIVED|AWAITING_ACK|VERIFIED_BILATERAL|DISPUTED|CLOSED_UNVERIFIED`; `checkin_at`, `checkout_at`, `checkin_recorded_at`, `checkout_recorded_at`, `device_occurred_at` declarado, `worker_ack_at`, `contractor_ack_at`, `ack_summary_version`, `version`, `dispute_reason_code`, `reviewer_ref`, `provenance`. Reportes de ambos actores separados, no sobreescribir timestamps silenciosamente. Estado `ASISTIO` F06 deriva de llegada aceptada por servidor; `NO_ASISTIO` solo revisión humana, Proof no cancela cupo. Salida y ACK no liberan plazas de jornada ya iniciada. `ProofCode`: token hash/HMAC con nonce, assignment_id, expires_at, redeemed_at, attempts; almacenar hash, no token en logs. Código aleatorio criptográfico de alta entropía; si código manual corto, rate-limit por actor/assignment y ventana; QR con token firmado o aleatorio de al menos 128 bits. No usar ID incremental como secreto. Rotación/revocación, verificación de tenant, rol y faena; posesión del código no prueba identidad ni presencia por sí sola.

## API propuesta

- `GET /api/proof/{assignment_id}/code` solo trabajador propio confirmado, crea/retorna token según política segura sin exponer hashes; evitar persistir token crudo. `POST /api/proof/{id}/checkin` contratista autorizado `{code,client_event_id,occurred_at?,expected_version?}`; valida ventana y cupo, replay idempotente. Si no código (sin teléfono), revisión manual autorizada con motivo y marca `MANUAL_DECLARED`, no etiquetar como verificado por código. Para modo offline capturar código en almacenamiento protegido, borrar tras sync; no validación oficial offline.
- `/checkout` `{client_event_id,occurred_at?,expected_version}`, rol participante según flujo, si no checkin válido → conflicto/revisión; registrar ambos reportes cuando existan.
- `/ack` `{summary_version,decision:"CONFIRM"|"DISPUTE",reason_code?}` actor derivado sesión; prohibir ACK en nombre de otro actor, validar checkout y resumen, dos ACK misma versión; `POST /resolve` reviewer autorizado con motivo, nueva versión y re-ACK si se modifican hechos. No forzar `VERIFIED_BILATERAL` con un solo ACK.
- `GET /api/proof/{id}` resumen por actor, y `/workers/me/proofs` historial propio. Respuesta `{status,version,summary_version,checkin_state,checkout_state,worker_ack,contractor_ack,next_action}` sin información ajena.

## Algoritmo y KPI

Dentro transacción bloquear assignment/proof, validar tenant/actor, dedup client_event_id/hash, verificar ventana (config propuesta inicio−60 min a fin+120 min con revisión para excepciones), no aceptar timestamp cliente imposible sin marcar discrepancia, no asumir `checkout>=checkin` si reloj offline dudoso: revisión. Guardar hora servidor separada. Registrar `proof.verified` solo en transición real a VERIFIED_BILATERAL; si se corrige/disputa emitir evento reversión y proyección derivada del estado actual. `jornadas_bilateralmente_validadas = count(distinct assignment_id with proof.status VERIFIED_BILATERAL)` por fecha operativa, `required=sum capacity de faenas publicadas no anuladas según cohorte fija`; reportar también llegada, confirmados, no completados, pendientes. Tasa de jornada verificada no equivale a asistencia total: faltas de ACK pueden subcontar; mostrar denominador y pendientes. Para simulación F15, ground truth de jornada realizada es evento sintético, ACK proxy separado. No contar checkin como jornada realizada.

## UI y mensajes

Trabajador: código y texto de condiciones, estado «llegada pendiente/registrada», resumen entrada/salida y confirmación/disputa clara. Contratista: selector faena, campo de código o lector QR opcional si ya está autorizado, salida, lista de pendientes/duplicados y revisión. Comprobante operacional con alias, faena, tiempos declarados/registrados, condiciones acordadas, confirmaciones, ID y etiqueta synthetic. Nunca documento legal. Mostrar en dashboard «Jornadas validadas por ambas partes» con pendientes, no «pagadas».

## Casos límite y pruebas

| ID | Caso | Resultado |
|---|---|---|
| Y01 | confirmada, código válido, llegada, salida, dos ACK | una jornada validada |
| Y02 | solo llegada o solo ACK contratista | no sumar jornada bilateral |
| Y03 | código vencido/ajeno/cancelado | rechazo sin filtración |
| Y04 | código replay mismo evento | mismo resultado, un checkin |
| Y05 | replay con payload distinto o otro actor | conflicto/denegado |
| Y06 | checkout antes de entrada/ausente | revisión, no validar |
| Y07 | ACK versión antigua tras corrección | 409 y nuevo resumen |
| Y08 | disputa tras validar | estado disputado, contador ajustado, auditoría |
| Y09 | modo avión, reinicio cliente, sincronización doble | una llegada, fecha declarada separada |
| Y10 | 2 ACK simultáneos | transición verificada una vez |
| Y11 | falta respuesta worker | pendiente, sin penalización |
| Y12 | otro tenant consulta historial/código | denegado |
| Y13 | no-show sin revisión | no inferir NO_ASISTIO |
| Y14 | llegada manual excepcional | marca manual, revisión, no falsa evidencia de QR |

**DoD:** demostración desde confirmación hasta prueba bilateral con eventos reales en DB sintética, diferenciando cupos, llegadas y completadas. Para pitch usar una jornada de escenario sintético preestablecido o reloj demo explícito, nunca afirmar que transcurrió una jornada real durante 90 s. No introducir datos reales hasta revisión.
