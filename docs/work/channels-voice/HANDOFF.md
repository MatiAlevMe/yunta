# HANDOFF — channels-voice

> Máximo ~175 líneas. No es bitácora.

**Slug:** `channels-voice` · **Actualizado:** `2026-12-06` · **Sesión:** implementación T1–T4 y pruebas
**Rama / base:** `feat/channels-voice` local (`afe9495`) → `develop` (`eadb21c`) · **Repositorio:** Yunta

## Objetivo

Integrar ElevenLabs (`voice/`) como biblioteca interna según ADR 0003 D23 y construir el adaptador y
webhook firmado de WhatsApp Cloud API (T2/T5) en `app/backend/yunta/integrations/`, listo para desarrollo
en Railway sin montar `/api/voice/*` ni `/static/audio`.

## Estado actual

- **Git:** rama local `feat/channels-voice` con 5 commits atómicos desde `develop` (`eadb21c`); aún NO
  integrada en `develop` ni publicada en `origin`.
- **Implementación:** completados T1–T4 en `voice/`, `app/backend/yunta/integrations/`, `config.py`,
  `main.py`, `Dockerfile`, `.env.example` y `app/backend/README.md` sin agregar dependencias nuevas.
- **Decisiones:** D23 mantenido estrictamente (`VOICE_ENABLED=false` por defecto, `save_to_disk=False`,
  eco escrito obligatorio en SQLite, `/api/voice/*` y `/static/audio` → 404).
- **Pendiente inmediato:** autorización explícita para integrar `feat/channels-voice` en `develop`, hacer
  push a `origin/develop` y configurar variables en el panel web de Railway.
- **Pendiente de autorización:** merge/push a `develop`, activación de variables en Railway dev y prueba
  live con 2 teléfonos en Meta (T2).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` (`5b07355`) |
| T1 · `voice/` como biblioteca | Hecho | Carga diferida de router y `dotenv` opcional (`a9d8918`) |
| T2 · Contratos, `VoiceAdapter` y eco escrito | Hecho | `contracts.py`, `voice.py`, `command_parser.py` (`11e9dcd`) |
| T3 · `WhatsAppCloudAdapter`, webhook y capabilities | Hecho | `whatsapp.py`, `webhook_router.py`, `voice_smoke.py` (`e7d0085`) |
| T4 · `Dockerfile`, docs y verificación | Hecho | 17/17 en `app/backend/tests`, 6/6 en `tests/test_voice.py` (`afe9495`) |

## Completado en esta sesión

- Desacoplado `voice/__init__.py` (`__getattr__` diferido) y `voice/config.py` (`dotenv` opcional).
- Implementados `VoicePort`, `ChannelPort`, `ElevenLabsVoiceAdapter` / `DisabledVoiceAdapter` (D23),
  `parse_deterministic_command`, `VoiceEchoStore` y `VoiceCommandOrchestrator` (eco escrito en SQLite).
- Implementados `WhatsAppCloudAdapter` (firma `X-Hub-Signature-256`, challenge GET, allowlist enmascarada,
  SSRF + tope de bytes en `fetch_media`, deduplicación I6), `SimulatedChannelAdapter`, router
  `/api/webhooks/whatsapp`, `GET /api/capabilities` y CLI `python -m yunta.integrations.voice_smoke`.
- Actualizados `Dockerfile` (`COPY voice ./voice`), `.env.example` y `app/backend/README.md`.

**No se tocó:** `docs/work/mvp-cuadrillas/`, `docs/work/backend-core/`, `docs/work/frontend-mvp/`,
`docs/work/optimization-engine/`, `app/web/`, `optimization/`, `app/backend/requirements.txt`, `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests/test_voice.py -k "not live"` (Python 3.12.0 `.venv`) | 6 passed, 1 deselected (`test_live_tts_to_stt_roundtrip`) |
| `pytest -v app/backend/tests` (Python 3.12.0 `.venv`) | 17 passed (`test_salud`: 3, `test_voice_integration`: 6, `test_whatsapp_webhook`: 8) |
| `python -m yunta.integrations.voice_smoke` (modo sin red) | Exit 0; `voice: DISABLED`, `channel: MOCK` |
| Seguridad C21/I12 (`/api/voice/*` y `/static/audio`) | 404 verificado en `test_c21_i12_voice_router_and_static_audio_are_never_mounted` |

**No verificado:** build Docker local (Docker Desktop no probado), `voice_smoke --live` contra ElevenLabs,
despliegue en Railway dev y prueba T2 de WhatsApp Cloud API con 2 teléfonos reales.

## Problemas conocidos y bloqueos

1. `backend-core` sigue en H0: el webhook registra y valida comandos y ecos escritos en SQLite, pero no
   muta cupos hasta conectar `AssignmentService` cuando el Core congele H2/H5.
2. La CLI de Railway está bloqueada en Windows; las variables y el branch `develop` se configuran en el
   panel web de Railway.

## Checklist de variables para Railway (entorno desarrollo)

- `VOICE_ENABLED=true` (solo en dev para probar; default en código es `false`)
- `VERIFY_VOICE_PROVIDER=true` (sondea `/v1/voices` al arrancar)
- `ELEVENLABS_API_KEY=<tu clave en Railway, nunca en Git>`
- `CHANNEL_MODE=whatsapp` (cuando conectes Meta; dejar `simulated` si aún no hay credenciales Meta)
- `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`,
  `WHATSAPP_ALLOWED_NUMBERS` (CSV de teléfonos autorizados de prueba)

## Siguiente acción

`[manual: usuario]` — Autorizar la integración de `feat/channels-voice` en `develop` (y push a
`origin/develop`), apuntar el servicio dev de Railway a `develop` y cargar las variables del checklist.

`[agente]` — Tras autorización, hacer merge a `develop`, push a `origin/develop` y verificar `/api/salud`,
`/api/capabilities` y `404` en `/api/voice/health` contra el dominio público de Railway.

## Criterios de aceptación pendientes

- [x] `voice/` seguro como biblioteca sin crear `static/audio` al importar.
- [x] `VoiceAdapter` (D23) y eco escrito obligatorio probados.
- [x] `WhatsAppCloudAdapter`, webhook firmado y `GET /api/capabilities` probados.
- [x] `Dockerfile` actualizado con `COPY voice ./voice` y suite completa en verde.
- [ ] Autorización explícita obtenida, integración en `develop` y verificación en Railway dev.
- [ ] Prueba T2 en vivo con 2 teléfonos reales y conexión posterior con `AssignmentService`.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/channels-voice/HANDOFF.md y PLAN.md.
Acción manual: autorizar merge/push a develop y configurar variables en el panel web de Railway.
Acción de agente: tras autorización, integrar feat/channels-voice en develop, hacer push y verificar Railway.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Integración backend: `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- Reglas: `AGENTS.md`
