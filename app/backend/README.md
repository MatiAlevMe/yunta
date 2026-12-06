# app/backend — backend del MVP

Python 3.14 + FastAPI + SQLite (`sqlite3` estándar), según el ADR 0003. Datos sintéticos de demo.
Expone `/api/salud`, `/api/capabilities` y `/api/webhooks/whatsapp` (GET/POST firmado), además de la
integración interna de ElevenLabs detrás de `VOICE_ENABLED` (D23).

## Ejecutar en local (Windows, desde la raíz del repositorio)

```powershell
$env:PYTHONPATH="E:\Hackatones\yunta;E:\Hackatones\yunta\app\backend"
.\.venv\Scripts\python.exe -m pytest -q tests\test_voice.py -k "not live" app\backend\tests
.\.venv\Scripts\python.exe -m uvicorn yunta.main:app --port 8000
```

## Smoke controlado de voz (sin exponer endpoints HTTP)

```powershell
$env:PYTHONPATH="E:\Hackatones\yunta;E:\Hackatones\yunta\app\backend"
# Verifica configuración y capacidades sin red:
.\.venv\Scripts\python.exe -m yunta.integrations.voice_smoke
# Roundtrip real en memoria TTS -> STT contra ElevenLabs (requiere VOICE_ENABLED=true y ELEVENLABS_API_KEY):
.\.venv\Scripts\python.exe -m yunta.integrations.voice_smoke --live
```

## Variables de entorno

| Variable | Por defecto | Uso |
|---|---|---|
| `DATABASE_PATH` | `data/demo.sqlite` (`/data/demo.sqlite` en Docker) | Base SQLite; en Railway va en el volumen `/data` |
| `DEMO_MODE` | `true` | Habilita operaciones exclusivas de demo |
| `VERIFY_EGRESS` | `true` | Al arrancar, comprueba salida HTTPS |
| `EGRESS_CHECK_URL` | `https://graph.facebook.com/` | Destino de la comprobación, sin token |
| `VOICE_ENABLED` | `false` | Interruptor D23; si es `false`, voz degradada a texto |
| `VERIFY_VOICE_PROVIDER` | `false` | Si es `true` con `VOICE_ENABLED=true`, sondea `/v1/voices` al arrancar |
| `VOICE_ECHO_TTL_SECONDS` | `180` | Vigencia en segundos del eco escrito pendiente de confirmación |
| `ELEVENLABS_API_KEY` | vacío | Clave API de ElevenLabs (solo en entorno / Railway, nunca en Git) |
| `CHANNEL_MODE` | `simulated` | `simulated` (rotulado) o `whatsapp` (Meta Cloud API) |
| `WHATSAPP_ACCESS_TOKEN` | vacío | Token Bearer de Meta Graph API |
| `WHATSAPP_PHONE_NUMBER_ID` | vacío | ID del número de prueba de WhatsApp Cloud API |
| `WHATSAPP_APP_SECRET` | vacío | Secreto de la app de Meta para validar `X-Hub-Signature-256` |
| `WHATSAPP_VERIFY_TOKEN` | vacío | Token para el handshake GET `/api/webhooks/whatsapp` |
| `WHATSAPP_GRAPH_VERSION` | `v21.0` | Versión de Meta Graph API |
| `WHATSAPP_ALLOWED_NUMBERS` | vacío | Lista CSV de teléfonos de prueba autorizados (enmascarados en DB/logs) |

## Endpoints activos

- `GET /api/salud`: estado de proceso, versión, SQLite, arranques persistidos, salida HTTPS y resumen de
  capacidades (`voz` y `canal`) sin secretos.
- `GET /api/capabilities`: reporte estructurado (`DISABLED | MOCK | LIVE_UNVERIFIED | LIVE_TESTED | DEGRADED`)
  de `voice` y `channel` sin efectos externos ni credenciales.
- `GET /api/webhooks/whatsapp`: validación de `hub.challenge` de Meta (200 o 403).
- `POST /api/webhooks/whatsapp`: valida `X-Hub-Signature-256` (401 si falla), deduplica por
  `UNIQUE(provider, provider_event_id)` en SQLite y procesa texto, botones o notas de voz en memoria con
  **eco escrito obligatorio** (D23).

**Seguridad D23:** `/api/voice/*` y `/static/audio` **no** están montados en esta aplicación.

## Puerta de Railway (ADR 0003, D22) y entorno de desarrollo

1. Desplegar este repositorio en Railway desde `develop` (con autorización previa); Railway detecta el `Dockerfile`.
2. Montar un volumen persistente en `/data`.
3. Configurar en el panel web de Railway las variables de entorno (`ELEVENLABS_API_KEY`, `VOICE_ENABLED=true`
   si se prueba voz en dev, y las variables `WHATSAPP_*` cuando se pruebe el webhook con Meta).
4. Verificar `GET /api/salud` (`arranques` sube tras redespliegue, `salida_https.alcanzable: true`) y
   `GET /api/capabilities`.
5. Confirmar que `/api/voice/health` responde `404`.
