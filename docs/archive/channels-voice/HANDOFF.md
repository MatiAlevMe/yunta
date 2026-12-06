# HANDOFF — channels-voice

> **Archivado el 2026-12-06.** Integrado en `develop`; la configuración en Railway dev y la prueba live
> `es`/`ht` quedan en `BACKLOG.md` (B-124, B-010). No se declara canal real probado.
>
> Máximo ~175 líneas. No es bitácora.

**Slug:** `channels-voice` · **Actualizado:** `2026-12-06` · **Sesión:** reconciliación con Backend Core READY e integración en `develop`
**Rama / base:** `feat/channels-voice` → integrada en `develop` (sobre `03b87dc`) · **Repositorio:** Yunta

## Objetivo

Integrar ElevenLabs (`voice/`) como biblioteca interna según ADR 0003 D23 con auto-detección de idioma
(`scribe_v2`), síntesis multilingüe (`eleven_v3`, español y criollo haitiano), traducción bidireccional
`es` ↔ `ht` y webhook firmado de WhatsApp Cloud API (T2/T5), conciliados con Backend Core READY y listos
para desarrollo en Railway.

## Estado actual

- **Git:** reconciliada con `origin/develop` (`03b87dc`, Backend Core READY H1–H6 y `smart-recovery-engine`)
  e integrada en `develop` con autorización explícita del usuario.
- **Implementación:** `voice/` seguro como biblioteca (`scribe_v2` auto-detect + `eleven_v3`),
  `app/backend/yunta/integrations/` conciliado con `PortRegistry` del Core, `/api/capabilities` unificado
  bajo autenticación demo (`X-Demo-Access`), `/api/webhooks/whatsapp` firmado y `Dockerfile` con `COPY voice`.
- **Decisiones:** D23 estricto mantenido (`VOICE_ENABLED=false` por defecto, `save_to_disk=False`, eco
  escrito obligatorio en `es`/`ht`, `/api/voice/*` y `/static/audio` → 404).
- **Pendiente inmediato:** configurar variables de entorno en el panel web de Railway (entorno dev) y
  verificar `/api/salud`, `/api/capabilities` y `404` en `/api/voice/health`.
- **Pendiente de autorización:** push a `main` o publicación productiva.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 · `voice/` biblioteca + `scribe_v2`/`eleven_v3` | Hecho | Carga diferida, `dotenv` opcional y auto-detección |
| T2 · Contratos, `VoiceAdapter` D23 y eco escrito | Hecho | Memoria pura (`save_to_disk=False`), parser `es`/`ht` |
| T3 · `WhatsAppCloudAdapter`, webhook y capabilities | Hecho | Unificado con `api/routes.py` y `PortRegistry` del Core |
| T4 · `Dockerfile`, docs y pruebas completas | Hecho | 132 pruebas en verde sin regresiones |
| T5 · Reconciliación con Backend Core READY e integración `develop` | Hecho | Sin conflictos pendientes; listo para Railway dev |

## Completado en esta sesión

- Reconciliados `main.py`, `integrations/__init__.py`, `api/routes.py`, `api/deps.py`, `app/backend/README.md`
  y `docs/README.md` con Backend Core READY (`03b87dc`).
- Eliminada colisión de `GET /api/capabilities`: mantenido el endpoint autenticado del Core en `api/routes.py`
  ampliado de forma aditiva con `integrations.{voice,channel,translation}`.
- Ajustado `get_db` en `api/deps.py` para respetar `app.state.settings` inyectado por `create_app(...)`.
- Renombrados `reason_code` internos para cumplir `test_c19_salud_no_expone_secretos`.

**No se tocó:** `docs/work/mvp-cuadrillas/`, `docs/work/optimization-engine/`, `docs/work/smart-recovery-engine/`,
`app/web/`, `optimization/`, `app/backend/requirements.txt`, `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests/test_voice.py -k "not live"` (Python 3.12.0 `.venv`) | 6 passed, 1 deselected |
| `pytest -q app/backend/tests` (Core C01–C24 + `channels-voice`) | 85 passed, 0 failed |
| `pytest -q optimization/tests` (motor + `smart-recovery-engine`) | 41 passed, 29 subtests passed |
| `python -m yunta.integrations.voice_smoke` (modo sin red) | Exit 0 (`voice: DISABLED`, `channel: MOCK`, `translation: DISABLED`) |

**No verificado:** build Docker local, precisión en vivo de criollo haitiano en `scribe_v2`/`eleven_v3`
(`voice_smoke --live --bilingual`), traducción live con Inkling 2 Mini, despliegue en Railway dev y prueba
T2 de WhatsApp Cloud API con 2 teléfonos reales.

## Problemas conocidos y bloqueos

1. ElevenLabs Scribe no publica WER oficial para criollo haitiano; validar con audio real antes del pitch.
2. La CLI de Railway está bloqueada en Windows; las variables y el branch `develop` se operan en el panel web.

## Checklist de variables para Railway (entorno desarrollo)

- `VOICE_ENABLED=true`, `VERIFY_VOICE_PROVIDER=true`, `VOICE_TTS_REPLY_ENABLED=true` (solo en dev)
- `ELEVENLABS_API_KEY=<clave en Railway>`, `ELEVENLABS_STT_MODEL=scribe_v2`, `ELEVENLABS_TTS_MODEL=eleven_v3`
- `TRANSLATION_ENABLED=true`, `TRANSLATION_API_KEY=<o INKLING_API_KEY>`, `TRANSLATION_BASE_URL=https://inkling.velum.sh/v1`, `TRANSLATION_MODEL=inkling-2-mini`
- `CHANNEL_MODE=whatsapp` + `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_APP_SECRET`,
  `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_ALLOWED_NUMBERS`, `WHATSAPP_CONTRACTOR_NUMBER`

## Siguiente acción

`[manual: usuario]` — En el panel web de Railway, confirmar rama `develop`, cargar las variables del
checklist y comprobar `GET /api/salud`, `GET /api/capabilities` (con `X-Demo-Access`) y `404` en `/api/voice/health`.

`[agente]` — Conectar las respuestas confirmadas del webhook (`SI A`/`WI A`, cancelación) con `AssignmentService`
del Core cuando se active T2 en vivo.

## Criterios de aceptación pendientes

- [x] `voice/` con `scribe_v2` (auto-detect) y `eleven_v3` (`es`/`ht`) seguro como biblioteca.
- [x] `VoiceAdapter` (D23), eco escrito `es`/`ht`, `TranslationPort` anti-A08 y `BidirectionalRelayService` probados.
- [x] Reconciliado con Backend Core READY e integrado en `develop` (132/132 pruebas en verde).
- [ ] Verificación del despliegue en Railway dev y prueba live `--live --bilingual` / T2 en Meta.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/channels-voice/HANDOFF.md y PLAN.md.
Acción manual: configurar variables en Railway dev (rama develop) y verificar /api/salud y /api/voice/health (404).
Acción de agente: conectar el webhook confirmado con AssignmentService del Core tras validar T2 en vivo.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Integración backend: `docs/guides/integracion-backend.md`
- Reglas: `AGENTS.md`
