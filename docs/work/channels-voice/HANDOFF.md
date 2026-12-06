# HANDOFF — channels-voice

> Máximo ~175 líneas. No es bitácora.

**Slug:** `channels-voice` · **Actualizado:** `2026-12-06` · **Sesión:** apertura del slug
**Rama / base:** `feat/channels-voice` local → `develop` · **Repositorio:** Yunta

## Objetivo

Integrar ElevenLabs (`voice/`) como biblioteca interna según ADR 0003 D23 y construir el adaptador y
webhook firmado de WhatsApp Cloud API (T2/T5) en `app/backend/yunta/integrations/`, listo para desarrollo
en Railway sin montar `/api/voice/*` ni `/static/audio`.

## Estado actual

- **Git:** rama local `feat/channels-voice` creada desde `develop` (`eadb21c`).
- **Documentación:** `PLAN.md` y `HANDOFF.md` creados e indexados en `docs/README.md`.
- **Decisiones:** D23 estricto confirmado; autorizado ajustar `voice/__init__.py` y `voice/config.py`.
- **Pendiente inmediato:** ejecutar T1–T4 en `feat/channels-voice`.
- **Pendiente de autorización:** integrar `feat/channels-voice` en `develop`, push a `origin/develop` y
  configuración de variables en Railway dev.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Apertura del slug | Hecho | `PLAN.md`, `HANDOFF.md` e índice en `docs/README.md` |
| T1 · `voice/` como biblioteca | Pendiente | — |
| T2 · Contratos, `VoiceAdapter` y eco escrito | Pendiente | — |
| T3 · `WhatsAppCloudAdapter`, webhook y capabilities | Pendiente | — |
| T4 · `Dockerfile`, docs y verificación | Pendiente | — |

## Completado en esta sesión

- Rama local `feat/channels-voice` creada desde `develop`.
- Slug `docs/work/channels-voice/` abierto e indexado en `docs/README.md`.

**No se tocó:** `docs/work/mvp-cuadrillas/`, `docs/work/backend-core/`, `docs/work/frontend-mvp/`,
`docs/work/optimization-engine/`, `app/web/`, `optimization/`, `main`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `git status --short` en `develop` antes de abrir rama | Árbol limpio (`eadb21c`) |

**No verificado:** implementación de T1–T4, pruebas `pytest`, CLI smoke y despliegue en Railway.

## Problemas conocidos y bloqueos

1. `backend-core` está en H0: el webhook procesa comandos y ecos en SQLite sin mutar cupos hasta conectar
   `AssignmentService`.
2. La prueba real de WhatsApp (T2) requiere credenciales Meta y teléfonos autorizados en entorno.

## Siguiente acción

`[manual: usuario]` — Ninguna por ahora (esperar cierre de T1–T4).

`[agente]` — Ejecutar T1 en `voice/__init__.py` y `voice/config.py` y verificar `tests/test_voice.py`.

## Criterios de aceptación pendientes

- [ ] `voice/` seguro como biblioteca sin crear `static/audio` al importar.
- [ ] `VoiceAdapter` (D23) y eco escrito obligatorio probados.
- [ ] `WhatsAppCloudAdapter`, webhook firmado y `GET /api/capabilities` probados.
- [ ] `Dockerfile` actualizado con `COPY voice ./voice` y suite completa en verde.
- [ ] Autorización explícita obtenida antes de integrar en `develop`.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/channels-voice/HANDOFF.md y PLAN.md.
Acción manual: ninguna.
Acción de agente: ejecutar T1–T4 en feat/channels-voice manteniendo D23 estricto.
Si el prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- ADR 0003: `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`
- Integración backend: `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- Reglas: `AGENTS.md`
