# F16 — Captura local sin señal y sincronización idempotente

**Prioridad A transversal · funcionalidad, inclusión, complejidad técnica.** Dependencias 06, 13. Alineada con FR-10 del P0. No confundir mensajería alternativa con operación offline. Sin red no se puede confirmar plaza ni coordinar capacidad global; se puede capturar evento local de llegada/salida y sincronizar después. SMS/llamada solo prometer si canal real probado; Telegram requiere datos.

## Historia de usuario

Encargado en terreno tiene una lista de confirmados previamente sincronizada. Pierde señal. Registra llegada de W03/código de Proof (o captura mínima permitida), ve `pendiente de sincronización`; cierra y abre la interfaz, evento permanece. Al recuperar red se envía una vez, servidor valida y actualiza ASISTIO/Proof. Si la asignación fue cancelada mientras offline, el servidor no la resucita; UI muestra conflicto y revisión humana. No asegurar validez de código offline ni generar nuevo cupo.

## Arquitectura candidata

PWA/cliente web existente si stack aprobado, almacenamiento persistente IndexedDB o equivalente (no solo estado React/localStorage de datos sensibles). Cache de vista mínima autorizada, sin contactos, documentos, audios ni datos innecesarios. Session/tenant-bound; no compartir dispositivo sin política, logout purga cache según política, advertir pendientes antes de logout y facilitar sincronización segura. Sin token de sesión en cola; renovar sesión al sincronizar. No usar service worker para almacenar respuestas privadas indiscriminadamente. Si no hay ADR de almacenamiento/seguridad, proponerlo primero.

`LocalEvent`: `client_event_id` UUID generado una vez, tenant_ref, actor_ref, assignment_id, event_type `CHECKIN|CHECKOUT`, occurred_at_device, device_timezone, expected_assignment_version?, payload_minimal (código si autorizado, proteger y purgar), created_local_at, retry_count, last_error, state `PENDING|SENDING|SYNCED|CONFLICT|FAILED`, server_event_id?, recorded_at_server?, demo_run_id. Guardar en transacción local antes de mostrar éxito local. Asociar evento a versión de snapshot y sesión; nunca confiar en tenant/actor del cliente para autorización.

## Sincronización

API F13 `/checkin` y `/checkout` acepta `client_event_id` como idempotency key estable, payload versionado; si se usa batch `POST /api/sync/events`, máximo configurable, procesar cada evento con auth/validación por separado y retornar `{client_event_id,status,server_event_id?,error?,current_version?}`; no fallar todos silenciosamente. `occurred_at_device` declarado; servidor conserva `recorded_at`, valida ventana y revisa conflictos. Orden por creación/assignment; checkout espera checkin sync o conflicto resuelto. Estados:

```text
PENDING -> SENDING -> SYNCED
SENDING -> PENDING (timeout/red/5xx/429, retry acotado)
SENDING -> CONFLICT (409, versión/cancelación/orden)
SENDING -> FAILED (422/403, requiere intervención; 401 pide reauth)
```

Si app se cierra durante SENDING, al reiniciar volver PENDING con misma clave. Doble pestaña: lease local o estrategia de cola; backend dedup garantiza efecto único. Backoff exponencial con jitter acotado y `Retry-After` si presente; manual «Reintentar», no loop infinito. `online` del navegador es pista, verificar request real. No marcar SYNCED sin ACK del backend. Sync de evento viejo tras reset demo_run_id distinto → conflicto controlado, no contaminar fixture nuevo. Purga de eventos sync según retención acordada, secretos/códigos inmediatamente después de ack.

## UX y conflictos

Mostrar banner «Sin conexión: puedes registrar llegadas, no confirmar cupos». Lista de pendientes con cuenta y última actualización. Para captura offline, «Guardado en este dispositivo; aún no confirmado por Yunta». Si conflicto, mostrar hecho local y estado servidor, permitir revisión autorizada (F13), no sobreescribir automáticamente. Oferta de trabajo y aceptación requieren red; si se cachean, mostrar stale y deshabilitar aceptar offline. Si falta cache previa, no inventar trabajadores. Fallback SMS/llamada como canal separado con evidencia de ida/vuelta y auth.

## Pruebas

O01 modo avión antes de checkin, cierre/reapertura, persiste pending; O02 reconexión → sync una vez y UI; O03 respuesta perdida tras commit → retry idempotente; O04 dos tabs/reintentos simultáneos; O05 cancelación en servidor mientras offline → CONFLICT, sin resurrección; O06 reloj cliente incorrecto → revisión; O07 logout/otro tenant no accede cache; O08 401 reauth sin perder evento autorizado; O09 checkout antes de checkin ordenado; O10 reset demo viejo no contamina; O11 no cache y modo avión → mensaje honesto; O12 proveedor Telegram no presentado como SMS; O13 sin conexión no acepta cupos; O14 revisar que almacenamiento y logs no contienen PII ni tokens innecesarios.

**DoD:** prueba manual real en modo avión, cierre/reapertura, reconexión y un único evento en DB; capturas sintéticas de estado pendiente/sync. No afirmar offline completo ni coordinación de cupos sin red.
