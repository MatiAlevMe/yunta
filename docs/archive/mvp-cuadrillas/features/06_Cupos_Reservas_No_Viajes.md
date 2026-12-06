# F06 — Cupos transaccionales, reserva, aceptación, lista de espera y «no viajes»

**Prioridad A crítica · funcionalidad.** Dependencias 01, 03, 04. Dueño backend. Esta feature es la única autoridad de capacidad y compromiso; F05 propone, F07 solicita reemplazo, F02 transporta. Reutilizar FR-05–08 del MVP y ampliar `RESERVADA` sin romper compatibilidad.

## Historias y estados

Un trabajador recibe oferta con condiciones, expresa interés, reserva temporal si hay cupo o queda voluntariamente en espera. Solo su aceptación explícita vigente confirma; obtiene comprobante operacional con fecha, condiciones, faena, punto de encuentro y estado. Si no hay cupo: «No tienes un cupo confirmado en A. No viajes por esta convocatoria. Te avisaremos si se libera uno.» Ofrecer B si compatible, nunca confirmar automáticamente. Distinguir reserva de confirmación: «Cupo reservado hasta HH:mm; confirma antes de viajar.»

| Origen | Comando | Destino/efecto |
|---|---|---|
| sin intento activo | offer | OFERTA_ENVIADA o RESERVADA si se retiene cupo conforme política; emite aviso |
| OFERTA_ENVIADA | reserve/interés | RESERVADA si hay capacidad; EN_ESPERA si no |
| OFERTA_ENVIADA/RESERVADA | accept | CONFIRMADA si actor, versión, plazo y capacidad válidos |
| EN_ESPERA | offer (F07) | RESERVADA/OFERTA_ENVIADA con nueva ventana y mensaje; no confirmación |
| OFERTA_ENVIADA/RESERVADA/EN_ESPERA | decline | RECHAZADA, libera reserva si existe |
| OFERTA_ENVIADA/RESERVADA | expire | EXPIRADA, libera una vez; no equivale a rechazo o no asistencia |
| CONFIRMADA | cancel | CANCELADA antes de inicio/cutoff; F07 evalúa reemplazo; después revisión humana |
| CONFIRMADA | arrival | ASISTIO tras evento válido de F13/16 |
| CONFIRMADA | reviewed_no_show | NO_ASISTIO solo por revisión humana tras jornada; no por silencio |

Estados terminales no vuelven a activos; nuevo intento conserva `replaced_assignment_id`/parent. Si aceptación directa no tiene reserva, consumir capacidad atómicamente; si compite por última plaza, perdedor `EN_ESPERA` solo con opt-in, en otro caso `RECHAZADA` motivo `NO_CAPACITY`; registrar intento y aviso. Espera por fecha de entrada y empate estable, filtrada por compatibilidad actual; no cobrar ni penalizar. Reservas incompatibles simultáneas prohibidas; ofertas no reservadas pueden coexistir pero se invalidan/revisan tras confirmación.

## API y datos

`POST /api/assignments/offer` `{worker_id,faena_id,transport_option_id?,snapshot_version?,reserve:boolean,expected_faena_version}`; solo contratista/sistema autorizado. `POST /api/assignments/{id}/accept` `{terms_version,terms_hash,explicit_acceptance:true,source_event_id?}`, actor trabajador de sesión o identidad canal validada. `/decline`, `/cancel` motivo opcional/confirmación humana, `/waitlist` opt-in; `GET /api/assignments/{id}`, `/workers/me/assignments`. `reserved_until`/`offer_expires_at` UTC servidor; demo propuesta 120 s configurable y cutoff de traslado; nunca más allá del inicio. Respuesta `{assignment_id,state,version,reason,remaining_capacity,receipt_id?,next_action}`. Si conflicto 409, devolver estado actual autorizado y motivo. Recibo inmutable `accepted_at`, `terms_version`, `terms_hash`, snapshot pago/horario/ubicación/transporte, actor y canal; no consentimiento legal, firma ni contrato.

## Transacción y concurrencia

```text
accept(cmd):
  autenticar actor; dedup command_id/hash
  begin transaction; lock worker -> faena -> transporte (orden de 01)
  cargar assignment/version, materializar expiraciones pertinentes
  si ya CONFIRMADA con misma aceptación: devolver recibo original
  validar estado, plazo, términos, compatibilidad actual, ausencia de conflicto
  calcular ocupación persistida y recursos compartidos (excluir reserva propia al convertir)
  si no hay cupo: registrar resolución/espera y outbox no-viaje; commit; retornar estado
  consumir cupo y asiento, marcar CONFIRMADA, insertar recibo único
  invalidar ofertas no reservadas incompatibles (sin liberar confirmados)
  insertar eventos y outbox confirmación; guardar idempotencia; commit
  enviar notificaciones fuera de la transacción
```

Usar constraints únicas para recibo, evento, intento activo por par; si DB no soporta exclusión de intervalos, revalidar bajo lock de worker. Evitar read-modify-write fuera de transacción. Reserva expiración se materializa por job idempotente y antes de toda mutación; no depende del frontend abierto. `now` inyectable en tests. No contar una reserva vencida como ocupada; su evento de expiración no debe liberar dos veces. Cierre de faena conserva histórico. Las notificaciones se reintentan con dedupe y se construyen a partir de estado/version; evitar enviar no-viaje obsoleto si entretanto confirmó; si mensaje ya enviado, enviar corrección clara. Callback de entrega no cambia asignación.

## Pruebas de aceptación

| ID | Test | Resultado |
|---|---|---|
| C01 | 2 cupos, 3 aceptaciones simultáneas con barrera, conexiones DB independientes | 2 confirmados, 1 sin cupo, 0 sobrecupos |
| C02 | misma persona acepta A y B simultáneas | una confirmación, otra conflicto |
| C03 | última plaza con reserva propia y aceptación | convertir sin doble consumo |
| C04 | reintentos mismo webhook, misma clave | mismo recibo, un evento |
| C05 | misma clave con otro payload | 409 |
| C06 | aceptar a `now==expiry`, términos obsoletos o actor ajeno | no confirmar |
| C07 | bus compartido capacidad 1, dos faenas | no exceder asiento |
| C08 | expirar y aceptar concurrente | resultado conforme reloj/lock; una liberación |
| C09 | cancelación duplicada o tardía | una apertura legítima; revisión tardía |
| C10 | fallo proveedor después de commit | estado correcto y outbox pendiente, no falso envío |
| C11 | acceso cross-tenant | 403/404; no fuga |
| C12 | aviso no-viaje antiguo tras confirmar | suprimir antes de enviar o corregir explícitamente |

Probar DB real de demo, no solo mocks, y repetir carrera varias veces; fixture de reloj congelado. **DoD:** grabación de dos teléfonos concurrentes y DB/panel coherentes, cero violaciones, evidencia por evento. El número de avisos enviados no equivale a viajes evitados reales.
