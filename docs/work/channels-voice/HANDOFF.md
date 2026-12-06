# HANDOFF — channels-voice

> Máximo ~175 líneas. No es bitácora.

**Slug:** `channels-voice` · **Actualizado:** `2026-12-06` · **Sesión:** soporte bidireccional `es` ↔ `ht`
**Rama / base:** `feat/channels-voice` local (`3a35204`) → `develop` (`eadb21c`) · **Repositorio:** Yunta

## Objetivo

Integrar ElevenLabs (`voice/`) como biblioteca interna según ADR 0003 D23 con auto-detección de idioma
(`scribe_v2`), síntesis multilingüe (`eleven_v3`, español y criollo haitiano), traducción bidireccional
`es` ↔ `ht` y webhook firmado de WhatsApp Cloud API (T2/T5) listos para Railway desarrollo.

## Estado actual

- **Git:** rama local `feat/channels-voice` con commits atómicos desde `develop` (`eadb21c`); aún NO
  integrada en `develop` ni publicada en `origin`.
- **Implementación:** completados T1–T5 en `voice/`, `app/backend/yunta/integrations/`, `config.py`,
  `main.py`, `Dockerfile`, `.env.example` y `app/backend/README.md` sin dependencias nuevas.
- **Decisiones:** D23 estricto mantenido (`VOICE_ENABLED=false` por defecto, `save_to_disk=False`, eco
  escrito obligatorio en `es`/`ht`, `/api/voice/*` y `/static/audio` → 404). ElevenLabs Scribe detecta
  idioma y transcribe, pero no traduce; la traducción libre vive en `TranslationPort` con guardia anti-A08.
- **Pendiente inmediato:** autorización explícita para integrar `feat/channels-voice` en `develop`, hacer
  push a `origin/develop` y configurar variables en el panel web de Railway.
- **Pendiente de autorización:** merge/push a `develop`, activación de variables en Railway dev y pruebas
  live de ElevenLabs (`--live --bilingual`) y Meta (T2).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` (`5b07355`) |
| T1 · `voice/` como biblioteca y modelos `scribe_v2`/`eleven_v3` | Hecho | Carga diferida, `dotenv` opcional y auto-detección (`a9d8918`, `38ed628`) |
| T2 · Contratos, `VoiceAdapter` y eco escrito | Hecho | `contracts.py`, `voice.py`, `command_parser.py` (`11e9dcd`) |
| T3 · `WhatsAppCloudAdapter`, webhook y capabilities | Hecho | `whatsapp.py`, `webhook_router.py`, `voice_smoke.py` (`e7d0085`) |
| T4 · `Dockerfile`, docs y verificación base | Hecho | `Dockerfile`, `.env.example`, `README.md` (`afe9495`) |
| T5 · Bidireccional `es` ↔ `ht` y relay de voz | Hecho | `translation.py`, `relay.py`, parser creole y 6 tests (`f72374f`–`3a35204`) |

## Completado en esta sesión

- Configurados `scribe_v2` con auto-detección (`language_code=None`) y `eleven_v3` (soporta `es` y `ht`).
- Implementados `LanguagePreferenceStore` (SQLite), plantillas deterministas `es`/`ht`, `TranslationPort`
  (`OpenAICompatibleTranslator` compatible con Inkling 2 Mini + guardia numérica anti-A08) y `BidirectionalRelayService`.
- Extendido `command_parser.py` a comandos y negaciones en criollo haitiano (`WI`, `AKSEPTE`, `ANILE`,
  `ESTATI`, `LANG HT`/`IDIOMA ES`) con eco escrito D23 en el idioma del remitente.
- Conectado en `webhook_router.py`, `config.py`, `main.py` y `voice_smoke.py --live --bilingual`.

**No se tocó:** `docs/work/mvp-cuadrillas/`, `docs/work/backend-core/`, `docs/work/frontend-mvp/`,
`docs/work/optimization-engine/`, `app/web/`, `optimization/`, `app/backend/requirements.txt`, `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests/test_voice.py -k "not live"` (Python 3.12.0 `.venv`) | 6 passed, 1 deselected |
| `pytest -v app/backend/tests` (Python 3.12.0 `.venv`) | 23 passed (`salud`: 3, `voice_integration`: 6, `whatsapp_webhook`: 8, `bilingual_voice`: 6) |
| `python -m yunta.integrations.voice_smoke` (modo sin red) | Exit 0; `voice: DISABLED`, `channel: MOCK`, `translation: DISABLED` |
| Seguridad C21/I12 (`/api/voice/*` y `/static/audio`) | 404 verificado en tests de integración |

**No verificado:** build Docker local, precisión en vivo de criollo haitiano en `scribe_v2` / `eleven_v3`
(`voice_smoke --live --bilingual`), traducción live con Inkling 2 Mini, despliegue en Railway dev y prueba
T2 de WhatsApp Cloud API con 2 teléfonos reales.

## Problemas conocidos y bloqueos

1. ElevenLabs Scribe no publica WER oficial para criollo haitiano; validar con audio real antes del pitch.
2. `backend-core` sigue en H0: el webhook valida comandos y ecos en SQLite sin mutar cupos hasta conectar
   `AssignmentService`.
3. La CLI de Railway está bloqueada en Windows; las variables y el branch `develop` se operan en el panel web.

## Checklist de variables para Railway (entorno desarrollo)

- `VOICE_ENABLED=true`, `VERIFY_VOICE_PROVIDER=true`, `VOICE_TTS_REPLY_ENABLED=true` (solo en dev)
- `ELEVENLABS_API_KEY=<clave en Railway>`, `ELEVENLABS_STT_MODEL=scribe_v2`, `ELEVENLABS_TTS_MODEL=eleven_v3`
- `TRANSLATION_ENABLED=true`, `TRANSLATION_API_KEY=<o INKLING_API_KEY>`, `TRANSLATION_BASE_URL=https://inkling.velum.sh/v1`, `TRANSLATION_MODEL=inkling-2-mini`
- `CHANNEL_MODE=whatsapp` + `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`,
  `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_ALLOWED_NUMBERS`, `WHATSAPP_CONTRACTOR_NUMBER`

## Siguiente acción

`[manual: usuario]` — Autorizar merge de `feat/channels-voice` en `develop` (y push a `origin/develop`),
apuntar Railway dev a `develop` y cargar las variables del checklist.

`[agente]` — Tras autorización, integrar en `develop`, hacer push y verificar `/api/salud`, `/api/capabilities`
y `404` en `/api/voice/health` en Railway.

## Criterios de aceptación pendientes

- [x] `voice/` con `scribe_v2` (auto-detect) y `eleven_v3` (`es`/`ht`) seguro como biblioteca.
- [x] `VoiceAdapter` (D23), eco escrito `es`/`ht`, `TranslationPort` anti-A08 y `BidirectionalRelayService` probados.
- [x] `WhatsAppCloudAdapter`, webhook firmado y `GET /api/capabilities` probados (29/29 tests en verde).
- [ ] Autorización explícita, integración en `develop` y verificación en Railway dev.
- [ ] Prueba live `--live --bilingual` (ElevenLabs `es`/`ht`) y T2 con 2 teléfonos en Meta.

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
