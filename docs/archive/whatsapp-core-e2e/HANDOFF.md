# HANDOFF — whatsapp-core-e2e

> **Archivado el 2026-12-06.** Integrado en `develop` y verificado con pruebas locales; la prueba live T2
> en Meta/Railway queda en `BACKLOG.md` (B-124, B-010). No se declara canal real probado.
>
> Máximo ~175 líneas. No es bitácora.

**Slug:** `whatsapp-core-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** reconciliación con D16/C04 e integración en `develop`
**Rama / base:** `feat/whatsapp-core-e2e` → integrada en `develop` (sobre `c9eb64c`) · **Repositorio:** Yunta

## Objetivo

Conectar el webhook firmado de WhatsApp Cloud API y ElevenLabs (D23, `es` ↔ `ht`) con `AssignmentService`,
`RecoveryService`, `outbox` y `provider_inbox` del Backend Core READY, verificado con pruebas E2E.

## Estado actual

- **Git:** reconciliada con `origin/develop` (`c9eb64c`, arreglo C04 y acceso demo D16) e integrada en
  `develop` con autorización explícita del usuario.
- **Implementación:** completados T1–T4 sin tocar migraciones SQL (`001`–`004`) ni agregar dependencias.
- **Decisiones:** D1 (oferta no reserva), D4 (cancelación en 2 pasos `CANCELAR A` → `SI CANCELO A`), D16
  (`access_code` derivado de entorno) y D23 (audio nunca confirma sin eco escrito `"1"`, `/api/voice/*` y
  `/static/audio` → 404) verificados en E2E.
- **Pendiente inmediato:** configurar `WHATSAPP_WORKER_MAP` (junto a `DEMO_ACCESS_CODE`, `ELEVENLABS_API_KEY`
  y `WHATSAPP_*`) en el panel web de Railway dev y ejecutar prueba live T2.
- **Pendiente de autorización:** push a `main` o publicación productiva.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` |
| T1 · `WHATSAPP_WORKER_MAP` y plantillas Core `es`/`ht` | Hecho | `config.py` y `translation.py` |
| T2 · `core_bridge.py` (`Bridge` + `OutboxDispatcher`) | Hecho | `ChannelIdentityResolver`, puentes `PortRegistry` |
| T3 · Conexión en `webhook_router.py` y `main.py` | Hecho | `POST /api/jobs/dispatch`, `provider_inbox` I6 |
| T4 · Suite E2E, reconciliación D16 e integración `develop` | Hecho | 151/151 pruebas + `voice_smoke` + `demo smoke` |

## Completado en esta sesión

- Implementado `ChannelIdentityResolver`, `CoreChannelBridge`, `CoreOutboxDispatcher` y puentes `PortRegistry`.
- Conectado `POST /api/webhooks/whatsapp` (texto + eco de voz confirmado `"1"`), `DELIVERY_STATUS` → `provider_inbox`
  y `POST /api/jobs/dispatch` con el Core.
- Reconciliada la suite E2E con el nuevo acceso demo D16 (`seed_demo(..., access_code=...)`, `c9eb64c`).
- Integrado en `develop` y publicado en `origin/develop`.

**No se tocó:** migraciones `001`–`004`, `app/web/`, `optimization/`, `app/backend/requirements.txt`, otros
slugs ni `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests/test_voice.py -k "not live"` (Python 3.12.0 `.venv`) | 6 passed, 1 deselected |
| `pytest -q app/backend/tests` (Core C01–C24 + D16 + `channels-voice` + `whatsapp-core-e2e`) | 97 passed, 0 failed |
| `pytest -q optimization/tests` (motor + recovery + confianza) | 48 passed, 29 subtests passed |
| `python -m yunta.integrations.voice_smoke` (sin red) | Exit 0 |
| `python -m yunta.demo --db <tmp>/demo.sqlite reset --yes` + `smoke` | Exit 0 (`{"estado": "OK", "violaciones": []}`) |

**No verificado:** prueba live con 2 teléfonos reales en Meta (T2 / B-010), `voice_smoke --live --bilingual`
y despliegue en vivo tras cargar variables en Railway dev.

## Problemas conocidos y bloqueos

1. Para probar el flujo E2E en Railway dev, además de `DEMO_ACCESS_CODE`, `WHATSAPP_*` y `ELEVENLABS_API_KEY`,
   se debe cargar `WHATSAPP_WORKER_MAP=W01:<tel1>,W02:<tel2>` en Railway.

## Siguiente acción

`[manual: usuario]` — Cargar `WHATSAPP_WORKER_MAP`, `DEMO_ACCESS_CODE`, `ELEVENLABS_API_KEY` y `WHATSAPP_*`
en el panel web de Railway dev y comprobar `GET /api/salud` + `404` en `/api/voice/health`.

`[agente]` — Tras verificar en vivo en Railway/Meta (o archivar con límites), archivar `channels-voice` y
`whatsapp-core-e2e` en `docs/archive/` y actualizar documentación evergreen (`AGENTS.md`, `PROJECT_CONTEXT.md`).

## Criterios de aceptación pendientes

- [x] `WHATSAPP_WORKER_MAP` y plantillas Core `es`/`ht` implementados.
- [x] `CoreChannelBridge` y `CoreOutboxDispatcher` conectados a `assignments`/`recovery`/`outbox`.
- [x] Suite E2E y 151/151 pruebas del repo en verde sobre `develop`.
- [ ] Prueba live T2 con 2 teléfonos reales en Railway/Meta.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/whatsapp-core-e2e/HANDOFF.md y PLAN.md.
Acción manual: cargar variables en Railway dev y probar /api/salud, /api/voice/health (404) y T2 en Meta.
Acción de agente: registrar evidencia live o archivar slugs y actualizar docs evergreen según decisión.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Guía de integración: `docs/guides/integracion-backend.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Reglas: `AGENTS.md`
