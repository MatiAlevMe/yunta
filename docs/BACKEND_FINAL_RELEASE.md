# Contratos y verificación del backend de Yunta

Integrado en `develop`; el estado de despliegue y los pendientes viven en el handoff del slug
`backend-final-release`.

La API y sus contratos se publican en `/openapi.json` y `/docs` desde el backend. Esta guía cubre
el flujo que consume el frontend y las condiciones para verificarlo.

## Sesión y errores

- `POST /api/auth/login` recibe `username` y `password` y establece `yunta_session` con
  `HttpOnly`. En Railway usar HTTPS y `SESSION_COOKIE_SECURE=true`. Consultar la sesión con
  `GET /api/auth/me` y revocarla con `POST /api/auth/logout`. El navegador envía cookies a
  la misma procedencia. Un `Origin` distinto del host produce `403` en las mutaciones.
- El backend resuelve rol, actor y tenant desde la sesión. Los clientes de pruebas admiten
  `Authorization: Bearer`. `X-Demo-Access` corresponde al modo demo y al entorno autorizado.
- Errores de dominio en `error` con `code`, `message`, `details`, `request_id` y `retryable`.
  Las validaciones de esquema HTTP devuelven `422` con `detail`. Ante `409`, volver a leer
  el estado y la versión o el hash antes de pedir una nueva confirmación. Reutilizar la clave
  de idempotencia únicamente al repetir la misma operación con el mismo payload.
- `401` indica sesión ausente, revocada o vencida. `403` indica rol, actor u origen sin permiso.
  `404` cubre recursos inexistentes o fuera del ámbito de la ruta. `429` indica límite de
  intentos. `503` indica una dependencia o capacidad indisponible.
- Si una entrevista cambia mientras el proveedor responde, `409 INTERVIEW_CHANGED` se identifica
  en `error.details.reason_code`. Volver a leer la sesión antes de reenviar el mensaje.

## Flujo de punta a punta

| Paso | Operaciones HTTP | Permisos y resultado |
|---|---|---|
| Alta y perfil | `POST /api/workers`, `GET /api/workers/me`, `GET /api/passport/me` | CONTRACTOR/SYSTEM dan de alta trabajadores. WORKER consulta su perfil. El aprovisionamiento de usuarios demo se rige por ADR 0006. |
| Entrevista | `POST /api/agents/profile/interview`, `POST /api/agents/profile/interview/{session_id}/confirm` | WORKER propone y luego confirma con `confirm: true`. El pasaporte incrementa versión y el snapshot deriva competencias de sus registros. El proveedor indisponible responde `503` y permite continuar con edición manual. |
| Inteligencia | `POST /api/agents/filter/parse`, `POST /api/agents/enrichment/plan`, `POST /api/agents/enrichment/{plan_id}/propose`, `POST /api/agents/enrichment/{plan_id}/answer` | Filtro y planificación con roles operativos autorizados. El participante responde con su sesión. Persistir una propuesta exige aprobación explícita y acceso al trabajador. |
| Pasaporte y privacidad | `PATCH /api/passport/me/profile`, `GET /api/passport/me/revisions`, `GET /api/passport/me/opportunities`, `/api/passport/me/shares`, `GET /api/contractors/workers/{worker_id}/passport` | Edición versionada del titular. El contratista accede con consentimiento o historial según contrato. Los enlaces compartidos tienen alcance, vencimiento y revocación. |
| Crear y administrar la faena | `POST /api/faenas`, `PATCH /api/faenas/{id}`, `POST /api/faenas/{id}/publish`, `/close` y `/cancel` | CONTRACTOR/SYSTEM gestionan `DRAFT` → `PUBLISHED` → `CLOSED` o `CANCELLED`. La edición de transporte exige ser dueño o SYSTEM. |
| Optimizar y convocar | `POST /api/optimization/propose`, `POST /api/optimization/proposals/dispatch`, `POST /api/assignments/offer[-batch]` | Operador autorizado. El despacho gobernado pide `expected_snapshot_hash`, `approve: true` y la bandera F05. Cada propuesta contiene `option_id`, `worker_id`, `faena_id` y, cuando existe, `transport_option_id`. |
| Gestionar el cupo | `GET /api/workers/me/assignments`, `POST /api/assignments/{id}/accept`, `/decline`, `/cancel` y `/waitlist` | WORKER titular. Enviar `expected_version` para comprobar la versión al aceptar, rechazar o cancelar. Para aceptar enviar `terms_version`, `explicit_acceptance` y el transporte convenido si la oferta aún permite elegirlo. Las ofertas compiten por cupos y recursos al confirmar. |
| Recuperar | `GET /api/faenas/{id}/recovery-plan`, `POST /api/faenas/{id}/recover`, `POST /api/jobs/run-cycle` | Lectura de F07 y ciclo operativo. El ciclo periódico también procesa vacantes si `BACKGROUND_JOBS_ENABLED` está habilitado. Primero se convoca a quienes esperan y siguen siendo elegibles. |
| Registrar jornada | `POST /api/arrivals/sync`, `/api/proof/{assignment_id}/challenges`, `GET /api/proof/{assignment_id}`, `POST /api/proof/{assignment_id}/event` | Captura offline, validación de QR/OTP y ACK de cada parte. El resumen expone el estado bilateral y la evidencia criptográfica por evento. |
| Evaluar y consultar confianza | `POST /api/agents/evaluations/parse`, `POST /api/evaluations`, `GET /api/trust-card/{subject_type}/{subject_id}` | El agente propone respuestas del catálogo. El envío por cada participante requiere cierre Proof válido. El historial depende del estado vigente de Proof. |
| Consultar normas | `POST /api/evidence/normative-query` | Contexto normativo Croma con referencias y jurisdicción. El frontend presenta las fuentes y sus limitaciones. |
| Evaluar escenarios | `POST /api/scenarios/diagnose`, `POST /api/scenarios`, `POST /api/scenarios/{id}/economics`, `POST /api/scenarios/{id}/apply` | Simulación aislada de la operación. Aplicar requiere bandera, aprobación y hash vigente. F14 recibe supuestos económicos explícitos. |
| Consultar resultados | `GET /api/dashboard`, `GET /api/demo/dashboard`, `GET /api/faenas/{id}/roster.csv`, `GET /api/simulation/latest` | Dashboard de operación, CSV con permiso de la faena y simulación F15 de procedencia sintética. |

El chat web conserva los contratos de `/api/channel/chat/*`. WhatsApp usa webhooks firmados y el outbox
transaccional. La confirmación de una acción por voz requiere el eco escrito previsto por D23.

## DTO de transporte

| Campo | Contrato |
|---|---|
| `transport_options` | Lista de hasta 50 opciones en `POST` y `PATCH`. En `PATCH`, omitirla conserva opciones y `[]` las retira. En lecturas cada opción activa devuelve un `id` del servidor. |
| `mode` | `BUS`, `VAN` o `SELF`. SELF exige declaración de transporte propio del trabajador. |
| `pickup_zone` | Texto de la parada o del acceso para SELF. La preferencia de parada ordena alternativas compatibles. |
| `departure_at` | Fecha y hora ISO 8601 con offset, anterior o igual al inicio de la faena. Las rutas gestionadas reservan la ventana desde la salida declarada hasta el término del turno. |
| `seats`, `resource_id` | Asientos positivos y un recurso compartido opcional existente en el tenant. Su modo y capacidad deben ser compatibles. SELF usa su propia capacidad. |

El backend conserva el identificador de una opción que llega con los mismos datos. Las opciones
retiradas quedan asociadas a referencias históricas y dejan de ser elegibles. Una edición material
crea nuevos términos, invalida ofertas y revisa la lista de espera. Si hay compromisos, devuelve
`409 TERMS_CHANGED` para resolverlos antes de cambiar el traslado. Las ofertas previas mantienen
sus recibos. Una faena con transporte gestionado requiere una opción vigente para confirmar.
El backend conserva la comparación existente de preferencias y disponibilidad. Un máximo de viaje
declarado que depende de una fuente de rutas sigue sin cubrirse cuando faltan tiempos verificables.

## Proof QR y OTP

Rutas relativas a `/api/proof/{assignment_id}`.

| Método y ruta | Solicitud y respuesta |
|---|---|
| `POST /challenges` | Dueño de la faena o SYSTEM del tenant. Recibe `kind: CHECKIN\|CHECKOUT`. Devuelve `201` con `challenge_id`, `kind`, `expires_at`, `qr_payload` y `manual_code`. La respuesta lleva `Cache-Control: no-store`. Una nueva emisión invalida la anterior del mismo evento. |
| `POST /challenges/{challenge_id}/validate` | WORKER titular. Envía `kind`, `method: QR\|MANUAL` y `credential` como string. Para QR se envía el payload escaneado completo. Para OTP se envían los ocho dígitos, incluidos ceros iniciales. Devuelve `status: VERIFIED`, `verified_at` y `proof`. |
| `POST /challenges/{challenge_id}/revoke` | Emisor o SYSTEM del tenant. Devuelve `status: REVOKED` y `revoked_at`. Una revocación repetida conserva la marca original. |
| `GET /`, `POST /event` | En la ruta base, el resumen incluye `cryptographic_checks`, con la hora de validación por evento. En `/event` cada parte envía su ACK con la misma `summary_version`. El estado llega a `VERIFIED_BILATERAL` al recibir ambos ACK. Una disputa cambia la proyección a `DISPUTED`. |

El QR contiene versión, identificador opaco y secreto aleatorio. El backend vincula el desafío
a la asignación, el trabajador, el tenant, el emisor y el evento. La emisión y validación requieren
una aceptación vigente. CHECKIN abre 60 minutos antes del inicio, CHECKOUT abre al inicio y ambos
cierran dos horas después del término programado. El reloj del servidor registra la validación.

El backend almacena HMAC-SHA-256 y audita emisión, revocación, validación y rechazos. OTP admite cinco
intentos fallidos por desafío y un límite de diez en una ventana de diez minutos por trabajador.
Reuso, vencimiento y revocación devuelven `409`. La credencial errónea devuelve `422`. El límite
manual devuelve `429`. Un token consumido verifica una sola operación, incluso con solicitudes
concurrentes. El resultado documenta una confirmación operacional de las partes.

Con `PROOF_CHALLENGE_REQUIRED=true`, un CHECKIN/CHECKOUT directo responde `409` con
`error.details.proof_status=PENDING_VALIDATION`. En `/arrivals/sync` el ítem retorna
`status=CONFLICT` y `proof_status=PENDING_VALIDATION`, sin registro de llegada. La misma regla se
aplica a CHECKIN o CHECKOUT de `/api/sync/proof-events`. El cliente
conserva la captura en su cola local hasta validar en línea. Si el desafío vence, el operador
puede emitir otro dentro de la ventana. La política por defecto permite conservar las capturas
declaradas mediante las rutas existentes, incluidos los códigos de llegada de `/code`.
`cryptographic_checks` registra el historial de cada
validación, y `status` indica el estado bilateral vigente.

## Dashboard operacional

`GET /api/dashboard?date=YYYY-MM-DD` usa una lectura SQLite consistente. La fecha opcional filtra
por día de inicio en la zona de cada faena. La ruta demo conserva el DTO anterior y adjunta el DTO
consolidado como `operational` para todas las faenas de la demo. El dashboard recibe el estado
transaccional y las capacidades del proceso, sin ejecutar F05 ni consultar proveedores.

| Campo | Fuente y cálculo |
|---|---|
| `as_of`, `snapshot_version`, `demo_run_id`, `provenance` | Tiempo de lectura, contador de eventos del tenant, época sintética si existe y origen `synthetic\|operational`. |
| `coverage`, `remaining`, `available` | `requested` = capacidad. `confirmed` cuenta `CONFIRMADA`, `ASISTIO` y `NO_ASISTIO` como cupos comprometidos. `deficit` y `remaining` = máximo entre cero y capacidad menos comprometidos. `rate` = comprometidos/capacidad, o null con denominador cero. `available` muestra el déficit en faenas publicadas cuyo inicio aún es futuro. El agregado de cobertura abarca faenas publicadas cuyo fin aún es futuro. |
| `waiting`, `offers`, `cancellations`, `no_shows` | Espera vigente. Estados de oferta activa, aceptada, rechazada o expirada por el reloj/estado. Cancelaciones de cupos que tuvieron recibo, y no-show marcado explícitamente. |
| `recovery` | `recovered` cuenta vacantes `FILLED`. `resolved` incluye `FILLED`, `UNFILLED` y `CLOSED`. `rate` = recuperadas/resueltas. Para vacantes recuperadas con marcas válidas, `total_seconds` suma aceptación del reemplazo menos apertura, `timed` es el denominador y `mean_seconds` su promedio. La falta de denominador se expresa como null. |
| `proof_counts` | `attended` registra llegada o check-in. `completed` cuenta checkout en jornadas sin disputa. `verified_bilateral` exige el estado de ambos ACK. `disputed` cuenta jornadas en disputa. |
| `transport_constraints` | Opciones, capacidad, asientos ocupados y disponibles. Disponibles respeta la capacidad de la opción y del recurso en esa salida, y cae a cero cuando ya salió. Las opciones comparten recursos y sus asientos disponibles pueden superponerse. |
| `documentary_alerts` | Referencias de documentos vigentes en historial de cada faena, con alertas de vencimiento a 30, 14 y 7 días o estado expirado. |
| `capabilities`, `outbox_by_state` | Las capacidades distinguen configuración y sondeo. El outbox agrupa estados persistidos del tenant. `UNKNOWN` indica entrega ambigua y requiere reconciliación. `SENT` indica envío registrado por el adaptador activo, que puede ser simulado. |
| `economic_indicators`, `economic_outcomes`, `what_if` | Pago declarado por jornada y presupuesto = pago × capacidad en unidades menores de la moneda. Horas/trato requieren insumos adicionales. Los resultados económicos observados quedan indisponibles sin costos e ingresos efectivos. Los escenarios se consultan por separado con procedencia `projection`. |

## Operación y verificación reproducible

En PowerShell, desde la raíz:

```powershell
$env:PYTHONPATH = 'app/backend;optimization'
$env:DATABASE_PATH = Join-Path $env:TEMP ("yunta-qa-" + [Guid]::NewGuid().ToString('N') + "/demo.sqlite")
uv run --no-project --python 3.14 --with-requirements requirements.txt --with-requirements app/backend/requirements.txt -m pytest app/backend/tests optimization/tests tests -q
uv run --no-project --python 3.14 --with-requirements requirements.txt --with-requirements app/backend/requirements.txt -m pytest app/backend/tests/test_backend_final_release.py -q
docker build -t yunta-backend-final:local .
```

Las dependencias del backend incluyen `tzdata` para Windows. La suite raíz incluye un roundtrip
con ElevenLabs que requiere credencial autorizada. Las pruebas HTTP locales usan adaptadores
de pruebas para los servicios externos y SQLite con datos sintéticos.

Para reproducir el arranque y reinicio con un volumen nuevo en Docker local:

```powershell
$yuntaQaName = 'yunta-qa-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)
$yuntaQaVolume = "$yuntaQaName-data"
docker volume create $yuntaQaVolume
docker run -d --name $yuntaQaName -p 127.0.0.1:8000:8000 -v "${yuntaQaVolume}:/data" -e DEMO_SEED_IF_EMPTY=true -e VERIFY_EGRESS=false yunta-backend-final:local
Invoke-RestMethod http://127.0.0.1:8000/api/ready
$yuntaBefore = Invoke-RestMethod http://127.0.0.1:8000/api/salud
docker restart $yuntaQaName
Invoke-RestMethod http://127.0.0.1:8000/api/ready
$yuntaAfter = Invoke-RestMethod http://127.0.0.1:8000/api/salud
$yuntaBefore.base.primer_arranque -eq $yuntaAfter.base.primer_arranque
$yuntaAfter.base.arranques -eq ($yuntaBefore.base.arranques + 1)
```

Esperar a que readiness responda después de iniciar o reiniciar. Para probar login local con
HTTP, configurar `SESSION_COOKIE_SECURE=false` y pasar las variables de contraseña de las
cuentas sintéticas al contenedor. Para comprobar jobs y outbox en esa demo, habilitar
`BACKGROUND_JOBS_ENABLED=true` con `CHANNEL_MODE=simulated` e inspeccionar
`capabilities.background_jobs.last_success_at` y `outbox_by_state` en el dashboard.

Para Railway, desplegar una revisión aprobada con el Dockerfile de la raíz, montar un volumen
en `/data`, fijar `DATABASE_PATH=/data/demo.sqlite` y configurar el healthcheck a `/api/ready`.
`/api/salud` informa arranques, migraciones y capacidades. `/api/capabilities` permite ver
banderas e integraciones con sesión de contratista. Sobre `011_trust_proof_offline`, las migraciones
nuevas son `012_faena_transport` y `013_proof_challenges`. El migrador comprueba checksums antes
de completar el arranque.

| Variables | Efecto |
|---|---|
| `LLM_ENABLED`, `MISTRAL_API_KEY`, `LLM_MODEL` | Agentes vía Mistral. Los fallos conservan el flujo manual. |
| `CROMA_ENABLED`, `CROMA_API_KEY`, `CROMA_BASE_URL` | Consulta contextual y fuentes. |
| `OPTIMIZED_WAVES_ENABLED`, `WHAT_IF_APPLY_ENABLED` | Mutaciones gobernadas. Los defaults siguen apagados de acuerdo con ADR 0007. |
| `BACKGROUND_JOBS_ENABLED`, `JOBS_POLL_SECONDS` | Expiración, recuperación y despacho periódico. Configuración por defecto apagada, intervalo de 30 segundos. |
| `PROOF_CHALLENGE_SECRET`, `PROOF_CHALLENGE_TTL_SECONDS`, `PROOF_CHALLENGE_REQUIRED` | Secreto aleatorio exclusivo de al menos 32 bytes, TTL de 30 a 900 segundos con 300 por defecto y política opcional. Readiness devuelve `503` si la política exige desafíos y falta el secreto. Rotar el secreto invalida los desafíos pendientes. |
| `VOICE_ENABLED`, `ELEVENLABS_API_KEY`, `CHANNEL_MODE` y credenciales del canal | Capacidad de voz y WhatsApp. El smoke real usa únicamente teléfonos y audios sintéticos autorizados. |

Para respaldar SQLite, usar `sqlite3.Connection.backup()` hacia un archivo separado con acceso
restringido. En la copia ejecutar `PRAGMA integrity_check` y `PRAGMA foreign_key_check`, y
comprobar migraciones, filas y arranque en un entorno aislado. Antes de restaurar un servicio,
conservar el archivo original y coordinar el corte de escrituras con su operador. En despliegue
verificar `primer_arranque`, incremento de `arranques`, conservación de los datos sintéticos y
revocación de sesión después de un reinicio o redespliegue autorizado.

### Comprobaciones live

Con una demo sintética autorizada, cargar `DEMO_ACCESS_CODE` sin mostrar su valor y usar
una copia limpia para cada ejecución completa del corpus. La confirmación de casos escribe
en los pasaportes sintéticos y debe ejecutarse con control exclusivo del escenario:

```powershell
$env:PYTHONPATH = 'app/backend;optimization'
uv run --no-project --python 3.14 --with-requirements app/backend/requirements-dev.txt -m tools.live_eval.runner --base-url $env:BASE_URL --env-file .env.validation --out (Join-Path $env:TEMP 'yunta-mistral-live.json')
uv run --no-project --python 3.14 --with-requirements app/backend/requirements-dev.txt -m tools.live_eval.railway_smoke --base-url $env:BASE_URL --env-file .env.validation --evaluation-assignment $env:YUNTA_TEST_ASSIGNMENT --out (Join-Path $env:TEMP 'yunta-railway-smoke.json')
```

El primer comando ejecuta los 61 casos de Smart Profile. El segundo sondea Smart Filter,
Smart Enrichment, Evaluation Parser, Croma, F05, F07 y What-If con sesión autorizada. El parser
requiere un identificador de asignación sintética del contratista. Los escenarios y extractos
del smoke son lecturas o propuestas. Para verificar WhatsApp y voz, usar el procedimiento y
dispositivos autorizados. [Guía del canal WhatsApp](guides/canal-whatsapp-live.md)

El estado de ejecución, la matriz y el benchmark están en el handoff del slug.
[Handoff](work/backend-final-release/HANDOFF.md)
