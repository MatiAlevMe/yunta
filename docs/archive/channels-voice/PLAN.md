# PLAN — channels-voice

> Máximo ~300 líneas. Si no cabe, el trabajo son dos slugs.

**Slug:** `channels-voice` · **Actualizado:** `2026-12-06`
**Repositorio:** Yunta · **Rama/base:** `feat/channels-voice` → `develop`

## Objetivo

Integrar el módulo existente de voz con ElevenLabs (`voice/`) como biblioteca interna bajo el ADR 0003
D23 y construir el adaptador y webhook firmado de WhatsApp Cloud API (T2/T5), listos para desplegarse en
el entorno de desarrollo de Railway sin abrir endpoints de voz sin autenticación ni alterar el núcleo de
cupos de `backend-core`.

## Alcance

**Dentro:**

- Desacoplar `voice/__init__.py` (carga diferida de `voice.router`) y `voice/config.py` (`python-dotenv`
  opcional) con autorización del autor (ADR 0003 D20), preservando `create_voice_app` y `tests/test_voice.py`.
- Contratos estrictos y puertos en `app/backend/yunta/integrations/contracts.py` (`VoicePort`,
  `ChannelPort`, `InboundEnvelope`, `OutboundMessage`, `SendResult`, `TranscribeInput/Result`,
  `SynthesizeInput/Result`, `CapabilityReport`).
- `ElevenLabsVoiceAdapter` y `DisabledVoiceAdapter` detrás de `VOICE_ENABLED` (apagado por defecto, D23),
  usando `scribe_v2` con auto-detección de idioma (`language_code=None`) y `eleven_v3` para síntesis en
  español (`es`) y criollo haitiano (`ht`) solo en memoria (`save_to_disk=False`), sin montar `/api/voice/*`
  ni `/static/audio`.
- Parser determinista bilingüe (`es`/`ht`: `SI`/`WI`, `NO`/`NON`, `CANCELAR`/`ANILE`, `ESTADO`/`ESTATI`,
  `IDIOMA`/`LANG`), almacén SQLite de preferencias de idioma (`LanguagePreferenceStore`) y eco escrito
  obligatorio (`VoiceEchoStore`) en el idioma del remitente.
- Traducción bidireccional `es` ↔ `ht` en dos capas: plantillas operacionales canónicas deterministas
  (`es`/`ht`) y `TranslationPort` (`OpenAICompatibleTranslator` con guardia anti-A08 de preservación numérica
  + `DisabledTranslator`), más `BidirectionalRelayService` para mensajes libres contratista ↔ trabajador.
- `WhatsAppCloudAdapter` (firma `X-Hub-Signature-256`, challenge GET, allowlist de números, descarga de
  media con guardias SSRF y tope de tamaño, envío de texto/botones/audio, deduplicación `UNIQUE` en SQLite)
  y `SimulatedChannelAdapter` (`provenance="synthetic"`).
- Router `/api/webhooks/whatsapp` (GET/POST) y `GET /api/capabilities`, más resumen de capacidades sin
  secretos en `GET /api/salud`.
- CLI de smoke `python -m yunta.integrations.voice_smoke [--live]` para verificación controlada.
- Empaquetado en `Dockerfile` (`COPY voice ./voice`), actualización de `.env.example` y `app/backend/README.md`.
- Suite de pruebas unitarias e integración con mocks sin red (C21, I6, I12, A01–A10).

**Fuera:**

- Modificar el núcleo de cupos, migraciones o servicios de `docs/work/backend-core/`.
- Montar `/api/voice/*` sin autenticación o servir `/static/audio` en `yunta.main:app`.
- Agregar dependencias nuevas a `app/backend/requirements.txt`.
- Guardar audios, transcripciones crudas, teléfonos reales o credenciales en Git, disco o logs.
- Integrar en `develop`, hacer push a `origin/develop` o `main`, o desplegar en Railway sin autorización
  explícita en el momento (`AGENTS.md` §7).

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Fases: `docs/ROADMAP.md`
- Mapa: `docs/README.md`
- Decisiones: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`,
  `docs/decisions/0003-arquitectura-mvp-cuadrillas.md` (D6, D12, D17, D19, D20, D22, D23),
  `docs/decisions/0004-alcance-ampliado-por-etapas.md`
- Especificación técnica: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`,
  `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md` §1.1 y
  `docs/work/mvp-cuadrillas/features/02_Agente_WhatsApp_Voz.md`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Backend mínimo con `GET /api/salud` y SQLite `BEGIN IMMEDIATE` en `develop` | `app/backend/yunta/main.py`, `db.py` |
| Módulo autónomo ElevenLabs STT/TTS con pruebas unitarias | `voice/`, `tests/test_voice.py` |
| `Dockerfile` usa `python:3.14-slim`, `/srv`, `/data/demo.sqlite`, Uvicorn IPv4 | `Dockerfile` |
| Puerta D22 de Railway aprobada sobre `app/backend` | `docs/work/mvp-cuadrillas/HANDOFF.md` |
| `backend-core` aún en H0; este slug vive aislado en `yunta/integrations/` | `docs/work/backend-core/HANDOFF.md` |

## Decisiones cerradas

1. Mantener estrictamente ADR 0003 D23: `VOICE_ENABLED=false` por defecto, biblioteca interna sin router
   `/api/voice/*` ni `/static/audio`, cero persistencia en disco y eco escrito obligatorio.
2. Incluir en el mismo slug la integración de ElevenLabs y el adaptador/webhook de WhatsApp Cloud API (T2/T5)
   para habilitar pruebas end-to-end reales por webhook firmado en Railway dev sin exponer endpoints sin auth.
3. Autorizado ajustar `voice/__init__.py` (carga diferida de router) y `voice/config.py` (`dotenv` opcional)
   sin romper `create_voice_app` ni `tests/test_voice.py`.
4. Cero dependencias nuevas en `app/backend/requirements.txt`.

## Decisiones abiertas

- Verificación de teléfonos de prueba (T01–T05) y credenciales reales en Meta para T2 en vivo.
- Autorización explícita para integrar `feat/channels-voice` en `develop` y activar variables en Railway dev.
- Conexión posterior del orchestrator de canal con `AssignmentService` cuando `backend-core` cierre H2/H5.

## Tareas

### T1 · Biblioteca `voice/` segura para Docker y `app/backend`
- **Qué:** Diferir import de `voice.router` en `voice/__init__.py` y hacer `python-dotenv` opcional en `voice/config.py`.
- **Criterio de aceptación:** Importar `voice.service` no crea `static/audio` ni exige `python-multipart`/`python-dotenv`.
- **Verificación:** `pytest -q tests/test_voice.py -k "not live"` pasa 5/5.

### T2 · Contratos, `VoiceAdapter` (D23) y eco escrito
- **Qué:** Crear `contracts.py`, `voice.py` y `command_parser.py` en `app/backend/yunta/integrations/`.
- **Criterio de aceptación:** Audio siempre en memoria (`save_to_disk=False`), fallback a texto ante fallos y eco escrito obligatorio en SQLite.
- **Verificación:** Pruebas unitarias en `app/backend/tests/test_voice_integration.py` (C21, I12, A02, A04, A08, A10).

### T3 · `WhatsAppCloudAdapter`, webhook firmado y `capabilities`
- **Qué:** Crear `whatsapp.py`, `webhook_router.py` y `voice_smoke.py`; conectar en `config.py` y `main.py`.
- **Criterio de aceptación:** Firma `X-Hub-Signature-256` validada antes de parsear (401), deduplicación `UNIQUE`, guardias SSRF y `GET /api/capabilities`.
- **Verificación:** Pruebas en `app/backend/tests/test_whatsapp_webhook.py` y `test_salud.py`.

### T4 · Empaquetado Railway y documentación
- **Qué:** Actualizar `Dockerfile` (`COPY voice ./voice`), `.env.example`, `app/backend/README.md` y `HANDOFF.md`.
- **Criterio de aceptación:** Suite completa en verde, CLI smoke sin errores y checklist de variables Railway listo.
- **Verificación:** `pytest` completo + `python -m yunta.integrations.voice_smoke`.

### T5 · Soporte multilingüe bidireccional `es` ↔ `ht`
- **Qué:** Auto-detección en `scribe_v2` (`language_code=None`), TTS `eleven_v3`, parser bilingüe `es`/`ht`,
  `LanguagePreferenceStore`, `TranslationPort` con guardia anti-A08 y `BidirectionalRelayService`.
- **Criterio de aceptación:** Contratista (`es`) y trabajador (`ht`) intercambian texto/audio en su idioma
  configurado sin alterar montos ni omitir el eco escrito D23.
- **Verificación:** `app/backend/tests/test_bilingual_voice.py` (6/6) y `voice_smoke --live --bilingual`.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Filtración de secretos o teléfonos reales en logs/Git | Incidente de privacidad | Enmascaramiento opaco (`wa_<hash>`), variables solo en entorno, sin `.env` en Git |
| Colisión de archivos con `feat/backend-core` | Conflictos al integrar | Aislar todo en `app/backend/yunta/integrations/` y cambios mínimos compatibles en `config.py`/`main.py` |
| SSRF o saturación de memoria al descargar notas de voz de Meta | Seguridad / OOM en Railway | Allowlist HTTPS de dominios Meta, rechazo de IPs privadas y límite estricto de bytes en streaming |
| Confirmación accidental por error de STT | Falso cupo o cancelación | Invariante D23: audio solo crea `PendingVoiceAction` y exige respuesta escrita explícita (`1`/`2`) |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`. Este plan no acumula historia.
