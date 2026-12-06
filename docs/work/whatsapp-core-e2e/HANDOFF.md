# HANDOFF — whatsapp-core-e2e

> Máximo ~175 líneas. No es bitácora.

**Slug:** `whatsapp-core-e2e` · **Actualizado:** `2026-12-06` · **Sesión:** apertura del slug
**Rama / base:** `feat/whatsapp-core-e2e` local → `develop` (`ad97666`) · **Repositorio:** Yunta

## Objetivo

Conectar el webhook firmado de WhatsApp Cloud API y ElevenLabs (D23, `es` ↔ `ht`) con `AssignmentService`,
`RecoveryService`, `outbox` y `provider_inbox` del Backend Core READY, verificado con pruebas E2E.

## Estado actual

- **Git:** rama local `feat/whatsapp-core-e2e` creada desde `develop` (`ad97666`).
- **Documentación:** `PLAN.md` y `HANDOFF.md` creados e indexados en `docs/README.md`.
- **Pendiente inmediato:** ejecutar T1–T4 en `feat/whatsapp-core-e2e`.
- **Pendiente de autorización:** integrar `feat/whatsapp-core-e2e` en `develop` y push a `origin/develop`.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` |
| T1 · `WHATSAPP_WORKER_MAP` y plantillas Core | Pendiente | — |
| T2 · `core_bridge.py` (`Bridge` + `OutboxDispatcher`) | Pendiente | — |
| T3 · Conexión en `webhook_router.py` y `main.py` | Pendiente | — |
| T4 · Suite E2E y verificación total | Pendiente | — |

## Completado en esta sesión

- `develop` sincronizado con `origin/develop` (`ad97666`) y creada rama `feat/whatsapp-core-e2e`.
- Slug `docs/work/whatsapp-core-e2e/` creado e indexado en `docs/README.md`.

**No se tocó:** otros slugs, migraciones SQL `001`–`004`, `app/web/`, `optimization/`, `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `git merge --ff-only origin/develop` | Fast-forward limpio a `ad97666` |

**No verificado:** implementación de T1–T4 y pruebas E2E.

## Problemas conocidos y bloqueos

1. Prueba live T2 con 2 teléfonos reales en Meta queda pendiente de credenciales y autorización.

## Siguiente acción

`[manual: usuario]` — Ninguna por ahora (esperar cierre de T1–T4).

`[agente]` — Ejecutar T1–T4 en `feat/whatsapp-core-e2e` y correr toda la suite de pruebas.

## Criterios de aceptación pendientes

- [ ] `WHATSAPP_WORKER_MAP` y plantillas Core `es`/`ht` implementados.
- [ ] `CoreChannelBridge` y `CoreOutboxDispatcher` conectados a `assignments`/`recovery`/`outbox`.
- [ ] Suite E2E (`test_whatsapp_core_e2e.py`) y todas las suites del repo en verde.
- [ ] Autorización explícita obtenida antes de integrar en `develop`.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/whatsapp-core-e2e/HANDOFF.md y PLAN.md.
Acción manual: ninguna.
Acción de agente: ejecutar T1–T4 en feat/whatsapp-core-e2e manteniendo D1, D4 y D23 estrictos.
Si el prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Plan: `PLAN.md`
- Guía de integración: `docs/guides/integracion-backend.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Reglas: `AGENTS.md`
