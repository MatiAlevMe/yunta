# HANDOFF — whatsapp-core-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `whatsapp-core-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** conexión E2E WhatsApp/Voz con Backend Core READY
**Rama / base:** `feat/whatsapp-core-e2e` local (`65fbe4a`) → `develop` (`ad97666`) · **Repositorio:** Yunta

## Objetivo

Conectar el webhook firmado de WhatsApp Cloud API y ElevenLabs (D23, `es` ↔ `ht`) con `AssignmentService`,
`RecoveryService`, `outbox` y `provider_inbox` del Backend Core READY, verificado con pruebas E2E.

## Estado actual

- **Git:** rama local `feat/whatsapp-core-e2e` con 5 commits atómicos desde `develop` (`ad97666`); aún NO
  integrada en `develop` ni publicada en `origin`.
- **Implementación:** completados T1–T4 sin tocar migraciones SQL (`001`–`004`) ni agregar dependencias.
- **Decisiones:** D1 (oferta no reserva), D4 (cancelación en 2 pasos `CANCELAR A` → `SI CANCELO A`) y D23
  (audio nunca confirma sin eco escrito `"1"`, `/api/voice/*` y `/static/audio` → 404) verificados en E2E.
- **Pendiente inmediato:** autorización explícita para integrar `feat/whatsapp-core-e2e` en `develop` y
  hacer push a `origin/develop`.
- **Pendiente de autorización:** merge/push a `develop`, configuración de `WHATSAPP_WORKER_MAP` en Railway
  dev y prueba T2 en vivo con 2 teléfonos Meta.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` (`33d0a60`) |
| T1 · `WHATSAPP_WORKER_MAP` y plantillas Core `es`/`ht` | Hecho | `config.py` y `translation.py` (`04a200a`) |
| T2 · `core_bridge.py` (`Bridge` + `OutboxDispatcher`) | Hecho | `ChannelIdentityResolver`, puentes `PortRegistry` (`c08e38a`) |
| T3 · Conexión en `webhook_router.py` y `main.py` | Hecho | `POST /api/jobs/dispatch`, `provider_inbox` I6 (`243a2f8`) |
| T4 · Suite E2E y verificación total | Hecho | 144/144 pruebas + `voice_smoke` + `demo smoke` (`65fbe4a`) |

## Completado en esta sesión

- Implementado `ChannelIdentityResolver` (resuelve `worker_channels` por `wa_<hash>` y mapa runtime
  `WHATSAPP_WORKER_MAP`, nunca teléfonos en claro en DB/Git).
- Implementado `CoreChannelBridge` conectando `SI`/`WI`, `NO`/`NON`, `CANCELAR`/`ANILE` (paso 1 D4),
  `SI CANCELO`/`WI ANILE` (paso 2 D4 + `recovery.recover`), `ESTADO`/`ESTATI` y eco escrito confirmado
  (`"1"` tras audio D23) con `assignments.py` y `recovery.py`.
- Implementado `CoreOutboxDispatcher` despachando `outbox` fuera de `write_tx` en `es`/`ht` (+ audio TTS
  `eleven_v3` opcional) y expuesto `POST /api/jobs/dispatch` (`CONTRACTOR`/`SYSTEM`).
- Conectado `DELIVERY_STATUS` → `provider_inbox` (I6) y registrados puentes de `PortRegistry` en `main.py`.
- Actualizados `.env.example`, `app/backend/README.md` y `docs/guides/integracion-backend.md`.

**No se tocó:** migraciones `001`–`004`, `app/web/`, `optimization/`, `app/backend/requirements.txt`, otros
slugs ni `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests/test_voice.py -k "not live"` (Python 3.12.0 `.venv`) | 6 passed, 1 deselected |
| `pytest -q app/backend/tests` (Core C01–C24 + `channels-voice` + `whatsapp-core-e2e`) | 90 passed, 0 failed |
| `pytest -q optimization/tests` (motor + recovery + confianza) | 48 passed, 29 subtests passed |
| `python -m yunta.integrations.voice_smoke` (sin red) | Exit 0 |
| `python -m yunta.demo --db <tmp>/demo.sqlite reset --yes` + `smoke` | Exit 0 (`{"estado": "OK", "violaciones": []}`) |

**No verificado:** prueba live con 2 teléfonos reales en Meta (T2 / B-010), `voice_smoke --live --bilingual`
y despliegue de esta rama en Railway dev.

## Problemas conocidos y bloqueos

1. Para probar el flujo E2E en Railway dev, además de `WHATSAPP_*` y `ELEVENLABS_API_KEY`, se debe cargar
   `WHATSAPP_WORKER_MAP=W01:<tel1>,W02:<tel2>` en las variables de entorno de Railway y sembrar la base demo.

## Siguiente acción

`[manual: usuario]` — Autorizar la integración de `feat/whatsapp-core-e2e` en `develop` (y push a
`origin/develop`) para desplegar en Railway dev.

`[agente]` — Tras autorización, integrar en `develop`, hacer push a `origin/develop` y verificar que todas
las suites pasen sobre `develop`.

## Criterios de aceptación pendientes

- [x] `WHATSAPP_WORKER_MAP` y plantillas Core `es`/`ht` implementados.
- [x] `CoreChannelBridge` y `CoreOutboxDispatcher` conectados a `assignments`/`recovery`/`outbox`.
- [x] Suite E2E (`test_whatsapp_core_e2e.py`) y 144/144 pruebas del repo en verde.
- [ ] Autorización explícita, integración en `develop` y prueba live T2 en Railway dev.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/whatsapp-core-e2e/HANDOFF.md y PLAN.md.
Acción manual: autorizar merge/push a develop y cargar WHATSAPP_WORKER_MAP en Railway dev.
Acción de agente: tras autorización, integrar feat/whatsapp-core-e2e en develop y hacer push.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Guía de integración: `docs/guides/integracion-backend.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Reglas: `AGENTS.md`
