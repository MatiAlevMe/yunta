# app/backend — backend del MVP

Python 3.14 + FastAPI + SQLite (`sqlite3` estándar), según el ADR 0003. Datos sintéticos de demo.

Incluye **Backend Core READY** (`yunta/contracts/`, `yunta/persistence/migrations/`, invariantes I1–I8,
*country packs* `cl` y `lab`, servicios de dominio `yunta/services/`, API demo `yunta/api/`, outbox/jobs,
demo CLI y OpenAPI congelado) junto con la integración de **canales y voz D23** (`yunta/integrations/`:
ElevenLabs `scribe_v2` auto-detect + `eleven_v3` `es`/`ht`, traducción bidireccional y webhook firmado de
WhatsApp Cloud API).

## Ejecutar en local

El entorno de pruebas completo se crea desde la raíz: `requirements.txt` incluye las dependencias de voz
y de pruebas.

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt -r app/backend/requirements.txt
DATABASE_PATH="$(mktemp -d)/demo.sqlite" .venv/bin/python -m pytest -q app/backend/tests optimization/tests tests
```

En Windows, usar `.venv\Scripts\python.exe`. La prueba live de voz necesita
`ELEVENLABS_API_KEY` con acceso autorizado. Para ejecutar solo la suite local, agregar
`-k 'not live_tts_to_stt_roundtrip'`.

Desde `app/backend`, para levantar la API con el intérprete de la raíz:

```bash
../../.venv/bin/python -m uvicorn yunta.main:app --port 8000
```

Si se ejecuta desde la raíz, fijar `PYTHONPATH=app/backend`:
`PYTHONPATH=app/backend .venv/bin/python -m uvicorn yunta.main:app --port 8000`.

`app/backend/.venv` creado solo con `app/backend/requirements.txt` sirve para el backend, pero **no** para
la suite completa: no incluye `python-multipart` y `tests/test_voice.py` no colecciona.

`tests/conftest.py` agrega `app/backend` y la raíz del repositorio a `sys.path`, así que las pruebas
funcionan sin exportar `PYTHONPATH`.

## Migraciones

Al arrancar la aplicación se aplican las migraciones pendientes de `yunta/persistence/migrations/` en una
transacción cada una. `schema_migrations` guarda versión, checksum y fecha; si el checksum de una migración
aplicada cambia, el arranque falla. Reaplicar es seguro y no reejecuta ni resembra datos.

## Pruebas del Core y de canales/voz

- C01–C24 del Backend Core READY (`test_migrations`, `test_invariants`, `test_core_flow`,
  `test_concurrency`, `test_runtime`, `test_api_security`, `test_country_packs`, `test_demo`, `test_openapi`).
- Integración D23 y multilingüe `es` ↔ `ht` (`test_voice_integration`, `test_whatsapp_webhook`,
  `test_bilingual_voice`, `tests/test_voice.py`).

## Demo: reset, inspect, smoke y voice_smoke

```powershell
python -m yunta.demo --db data/demo.sqlite reset --yes
python -m yunta.demo --db data/demo.sqlite inspect
python -m yunta.demo --db data/demo.sqlite smoke
python -m yunta.integrations.voice_smoke
python -m yunta.integrations.voice_smoke --live --bilingual
```

`reset` exige `DEMO_MODE=true`, una base llamada `demo.sqlite` y `--yes`; no hay endpoint HTTP de reinicio.
Los códigos de `X-Demo-Access` se derivan de `DEMO_ACCESS_CODE` (D16): `<secreto>-C` para el contratista
`C01` y `<secreto>-W01`…`<secreto>-W09` para los trabajadores. Sin un secreto de 16 o más caracteres,
`reset` siembra el escenario sin sesiones y la API queda cerrada (401). La salida de `reset` informa la
cantidad de sesiones, nunca los códigos.
`voice_smoke` valida configuración/capacidades y con `--live --bilingual` ejecuta un roundtrip en memoria
TTS→STT en `es` y `ht` sin exponer rutas HTTP de voz.

## API demo y webhook de WhatsApp

- Rutas del Core bajo `/api` con autenticación demo `X-Demo-Access` (tabla `sessions`); contrato en
  `/openapi.json` (Swagger en `/docs`). `/api/capabilities` lista puertos del Core, funciones futuras y el
  bloque `integrations` (`voice`, `channel`, `translation`).
- `GET /api/webhooks/whatsapp`: handshake `hub.challenge` de Meta (200 o 403).
- `POST /api/webhooks/whatsapp`: valida `X-Hub-Signature-256` (401 si falla), deduplica por
  `UNIQUE(provider, provider_event_id)`, soporta `IDIOMA ES`/`LANG HT`, notas de voz con auto-detección y
  **eco escrito obligatorio** (D23), y relay bidireccional `es` ↔ `ht`.
- `POST /api/jobs/dispatch` (`CONTRACTOR`/`SYSTEM` con `X-Demo-Access`): ejecuta expiración, recuperación
  FIFO y despacho asíncrono del `outbox` por WhatsApp/simulado (en `es`/`ht` + audio TTS opcional).
- `GET /api/demo/dashboard`, `/api/demo/faenas`, `/api/demo/faenas/{id}`,
  `/api/demo/workers/{id}/assignments` y `/api/demo/capabilities`: read model para `app/web`,
  autenticado con `X-Demo-Access`.
- `POST /api/demo/assignments/{id}/accept|decline|cancel` y `/api/demo/faenas/{id}/recover`: mutaciones
  de la demo con versión esperada, idempotencia, roles y DTO para `app/web`.
- `POST /api/arrivals/sync`: sincroniza la cola offline por ítem, idempotente por `local_id` y con
  resultado `SYNCED`/`CONFLICT`/`FAILED`.
- **Seguridad D23:** `/api/voice/*` y `/static/audio` **no** se montan.

## Pasaporte Laboral y agentes

El backend expone el Pasaporte bajo `/api/passport/*` y `/api/contractors/workers/{worker_id}/passport`.
La sesión WORKER modifica su propio pasaporte. CONTRACTOR recibe una vista autorizada. Proof exige
tenant y participación efectiva, y F10 exige un cierre válido antes de aceptar evaluaciones.
`LLM_ENABLED=true` activa Mistral mediante `MISTRAL_API_KEY`. Los fallos de proveedor conservan
la edición manual y se informan como `503` con el motivo en `error.details.reason_code`.

Los contratos de transporte, Proof QR/OTP, dashboard y pasos de despliegue están en la guía de
integración. [Candidato de cierre del backend](../../docs/BACKEND_FINAL_RELEASE.md)

### Smoke real del proveedor LLM

Desde `app/backend`, con la clave exportada en la terminal (nunca en Git ni en el chat):

```powershell
$env:LLM_ENABLED = "true"
$env:MISTRAL_API_KEY = "<clave>"
python -m yunta.agents.live_smoke
```

Hace una llamada real por contrato de agente (seis en total), usando una base SQLite en memoria y datos
sintéticos. Imprime estado, latencia, tokens y la traza con huellas; no imprime el contenido ni la clave.
Sin proveedor configurado sale con código 2 sin llamar a la red. Si un caso falla, sigue con los demás y
sale con código 1.

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `DATABASE_PATH` | `data/demo.sqlite` (`/data/demo.sqlite` en Docker) | Base SQLite; en Railway va en `/data` |
| `DEMO_MODE` | `true` | Habilita operaciones exclusivas de demo |
| `DEMO_ACCESS_CODE` | vacío | Secreto (≥ 16 caracteres) del que se derivan los códigos demo; más corto equivale a vacío. Solo en entorno / Railway, nunca en Git |
| `DEMO_PASSWORD_CONTRATISTA` / `..._TRABAJADOR` / `..._TRABAJADOR2` / `..._TRABAJADOR3` / `..._TRABAJADOR4` / `..._REVISOR` | vacío | Credenciales de los seis usuarios demo (ADR 0006). Nunca en Git; sin valor, ese usuario no se crea |
| `SESSION_TTL_HOURS` / `SESSION_COOKIE_NAME` / `SESSION_COOKIE_SECURE` | `168` / `yunta_session` / `true` | Duración, nombre y flag `Secure` de la cookie de sesión |
| `LOGIN_RATE_LIMIT_MAX_FAILURES` / `..._WINDOW_SECONDS` / `..._IP_MAX_FAILURES` | `5` / `300` / `50` | Mitigación de fuerza bruta en memoria (B-127): fallos por IP+usuario, ventana y tope por IP. `429` con `Retry-After` |
| `TRUST_PROXY_HEADERS` | `false` | Usar `X-Forwarded-For` para el límite de login; activar solo detrás de un proxy que lo reescriba (Railway) |
| `DEMO_SEED_IF_EMPTY` | `false` | Al arrancar, siembra el escenario sintético solo si la base no tiene tenants; nunca reinicia una base con datos. `/api/salud` informa `siembra_demo` |
| `VERIFY_EGRESS` | `true` | Al arrancar, comprueba salida HTTPS |
| `EGRESS_CHECK_URL` | `https://graph.facebook.com/` | Destino de la comprobación, sin token |
| `VOICE_ENABLED` | `false` | Interruptor D23; si es `false`, voz degradada a texto |
| `VERIFY_VOICE_PROVIDER` | `false` | Con `VOICE_ENABLED=true`, sondea `/v1/voices` al arrancar |
| `VOICE_ECHO_TTL_SECONDS` | `180` | Vigencia del eco escrito pendiente de confirmación |
| `VOICE_TTS_REPLY_ENABLED` | `false` | Adjunta audio TTS (`eleven_v3`) en el idioma destino en el relay |
| `ELEVENLABS_API_KEY` | vacío | Clave API de ElevenLabs (solo en entorno / Railway, nunca en Git) |
| `ELEVENLABS_STT_MODEL` | `scribe_v2` | STT con auto-detección de idioma (`ELEVENLABS_STT_LANGUAGE` vacío) |
| `ELEVENLABS_TTS_MODEL` | `eleven_v3` | TTS multilingüe (70+ idiomas, incluye `es` y criollo haitiano `ht`) |
| `TRANSLATION_ENABLED` | `false` | Traducción de mensajes libres `es` ↔ `ht` (plantillas siempre activas) |
| `TRANSLATION_API_KEY` | vacío (o `INKLING_API_KEY`) | Clave API OpenAI-compatible para traducción libre |
| `TRANSLATION_BASE_URL` | `https://inkling.velum.sh/v1` | URL base del traductor OpenAI-compatible |
| `TRANSLATION_MODEL` | `inkling-2-mini` | Modelo de traducción con guardia anti-A08 |
| `CHANNEL_MODE` | `simulated` | `simulated`, `whatsapp` (Meta Cloud API) o `twilio_whatsapp` |
| `WHATSAPP_ACCESS_TOKEN` / `PHONE_NUMBER_ID` / `APP_SECRET` / `VERIFY_TOKEN` | vacío | Credenciales Meta Graph API y firma webhook |
| `WHATSAPP_ALLOWED_NUMBERS` / `WHATSAPP_WORKER_MAP` / `WHATSAPP_CONTRACTOR_NUMBER` | vacío | Teléfonos autorizados y mapeo runtime `W01:<tel>,...` (enmascarados en DB/logs) |
| `WEB_DIST` | vacío | Directorio de la UI compilada; `/srv/web` en la imagen Docker. Vacío no monta estáticos |
| `EGRESS_TIMEOUT_S` | `10` | Tiempo máximo de la comprobación de salida HTTPS |
| `WHATSAPP_GRAPH_VERSION` | `v21.0` | Versión de Graph API usada por el canal |
| `WHATSAPP_WORKER_DEFAULT_LANGUAGE` | `es` | Idioma de las plantillas para un teléfono sin preferencia guardada |
| `CROMA_ENABLED` / `CROMA_BASE_URL` | `false` / `https://api.croma.run` | Consulta normativa F09; sin clave responde `503` (falla cerrado) |
| `OPTIMIZED_WAVES_ENABLED` | `false` | Habilita el despacho de propuestas F05 (ADR 0007, propuesta) |
| `WHAT_IF_APPLY_ENABLED` | `false` | Habilita aplicar escenarios What-If con versión y hash (ADR 0007) |
| `LLM_ENABLED` / `MISTRAL_API_KEY` / `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` | `false` / vacío / vacío / `https://api.mistral.ai/v1` / `mistral-small-latest` | Cliente Mistral estructurado para los cuatro agentes; sin clave o con salida inválida falla cerrado con `503 PROVIDER_UNAVAILABLE` y edición manual disponible. `MISTRAL_API_KEY` tiene prioridad sobre `LLM_API_KEY` |
| `PROOF_CHALLENGE_SECRET` / `PROOF_CHALLENGE_REQUIRED` / `PROOF_CHALLENGE_TTL_SECONDS` | vacío / `false` / `300` | Secreto de al menos 32 bytes, exigencia opcional y vigencia en segundos de QR/OTP |
| `BACKGROUND_JOBS_ENABLED` / `JOBS_POLL_SECONDS` | `false` / `30` | Expiración de ofertas, reintentos de recuperación y drenaje de `outbox` en segundo plano |
| `SIMULATION_ARTIFACTS_DIR` | vacío | Directorio de artefactos F15; vacío usa `/srv/optimization/...` o el del repositorio |
| `ELEVENLABS_BASE_URL` | `https://api.elevenlabs.io` | Base de la API de voz; no suele cambiarse |
| `ELEVENLABS_VOICE_ID` / `ELEVENLABS_STT_LANGUAGE` / `ELEVENLABS_TTS_LANGUAGE` | voz por defecto / vacío / vacío | Voz de TTS e idioma forzado de STT/TTS; vacío activa autodetección |
| `VOICE_AUDIO_DIR` / `VOICE_AUDIO_URL_PREFIX` / `VOICE_MAX_AUDIO_SIZE_BYTES` | `static/audio` / `/static/audio` / `26214400` | Ruta, prefijo y tamaño máximo del audio. Las rutas HTTP de voz **no** se montan (D23) |
| `INKLING_API_KEY` / `INKLING_BASE_URL` / `INKLING_MODEL` | alias | Alias de `TRANSLATION_*`; se usan si la variable principal está vacía |

## Puerta de Railway (ADR 0003, D22)

1. Desplegar este repositorio en Railway desde `develop`; Railway detecta el `Dockerfile`, compila
   `app/web` en un stage Node y lo copia a `/srv/web`. La imagen compila `VITE_API_MODE=http` por
   defecto; para el prototipo mock usar `--build-arg VITE_API_MODE=mock` o la variable de servicio
   `VITE_API_MODE=mock`.
2. Montar un volumen persistente en `/data`.
3. Configurar variables en el panel web de Railway, incluidos `DEMO_ACCESS_CODE` y `DEMO_SEED_IF_EMPTY=true`
   para sembrar la demo en el volumen vacío, y verificar `GET /`, `GET /api/salud` (`siembra_demo`:
   `SEMBRADA` en el primer arranque, `BASE_CON_DATOS` después), `GET /api/capabilities` (con
   `X-Demo-Access`) y `404` en `/api/voice/health`.
