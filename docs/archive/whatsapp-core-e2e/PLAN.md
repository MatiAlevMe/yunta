# PLAN — whatsapp-core-e2e

> Máximo ~300 líneas. Si no cabe, el trabajo son dos slugs.

**Slug:** `whatsapp-core-e2e` · **Actualizado:** `2026-12-06`
**Repositorio:** Yunta · **Rama/base:** `feat/whatsapp-core-e2e` → `develop`

## Objetivo

Conectar el webhook firmado de WhatsApp Cloud API y el adaptador de voz ElevenLabs (D23, `es` ↔ `ht`)
directamente con el Backend Core READY (`yunta.services.assignments`, `yunta.services.recovery`, `outbox`
y `provider_inbox`), logrando un flujo E2E real verificable desde oferta hasta confirmación, no viaje,
cancelación en dos pasos y recuperación FIFO.

## Alcance

**Dentro:**

- Mapeo runtime `WHATSAPP_WORKER_MAP` (`W01:<tel>,...`, nunca en Git ni DB) y resolución por `worker_channels`
  con identificadores opacos `wa_<hash>` (`ChannelIdentityResolver`).
- Plantillas operacionales bilingües `es`/`ht` para todos los desenlaces reales del Core (`CONFIRMADA`,
  `EN_ESPERA` + "NO VIAJES", `BLOQUEADA`, `EXPIRADA`, `CANCELAR` en 2 pasos D4, `CANCELADA`, `ESTADO`).
- `CoreChannelBridge` conectando comandos de texto y ecos escritos confirmados (`"1"` tras audio D23) con
  `assignments.accept`, `decline`, `cancel` y `recovery.recover`.
- `CoreOutboxDispatcher` despachando `outbox` del Core fuera de transacciones SQLite por `WhatsAppCloudAdapter`
  (o simulado D17 para trabajadores sin teléfono real) en `es`/`ht` y audio TTS `eleven_v3` opcional.
- Endpoint autenticado `POST /api/jobs/dispatch` (`CONTRACTOR`/`SYSTEM`) para expiración, recuperación y
  despacho de outbox; registro de `DELIVERY_STATUS` en `provider_inbox` (I6).
- Puentes `CoreVoicePortBridge` y `CoreChannelPortBridge` registrados en `PortRegistry` solo cuando estén
  habilitados por entorno.
- Suite E2E completa (`app/backend/tests/test_whatsapp_core_e2e.py`) sobre `seed_demo` y SQLite real.

**Fuera:**

- Modificar migraciones SQL aplicadas (`001`–`004`) o alterar invariantes I1–I8.
- Montar `/api/voice/*` o `/static/audio` (D23).
- Agregar dependencias nuevas a `app/backend/requirements.txt`.
- Datos/teléfonos reales en Git, push a `main` o integración en `develop` sin autorización explícita.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Fases: `docs/ROADMAP.md`
- Mapa: `docs/README.md`
- Guía: `docs/guides/integracion-backend.md`
- Decisiones: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`,
  `docs/decisions/0003-arquitectura-mvp-cuadrillas.md` (D1–D23)

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Backend Core READY integrado en `develop` con C01–C24 | `docs/archive/backend-core/HANDOFF.md` |
| Adaptador ElevenLabs D23 (`scribe_v2`/`eleven_v3`), traductor `es`/`ht` y webhook firmado en `develop` | `docs/work/channels-voice/HANDOFF.md` |
| `assignments.py`, `recovery.py`, `outbox.py` y `worker_channels` ya operativos en `app/backend/` | `app/backend/yunta/services/`, `jobs/` |

## Decisiones cerradas

1. Mantener estrictamente D1 (oferta no reserva), D4 (cancelación en 2 pasos `CANCELAR A` → `SI CANCELO A`)
   y D23 (audio nunca muta cupos sin eco escrito `"1"`).
2. El mapeo teléfono → `worker_id` vive solo en entorno (`WHATSAPP_WORKER_MAP`) o en `worker_channels` con
   hash opaco `wa_<hash>`; nunca teléfonos en claro en Git ni logs.
3. Todo envío HTTP de `outbox` ocurre fuera de `write_tx`.

## Decisiones abiertas

- Validación live con 2 teléfonos reales en Meta (T2 / B-010) y autorización para integrar en `develop`.

## Tareas

### T1 · Mapeo runtime y plantillas Core `es`/`ht`
- **Qué:** Agregar `WHATSAPP_WORKER_MAP` en `config.py` y plantillas de desenlaces del Core en `translation.py`.
- **Verificación:** Parsing seguro y sin teléfonos en logs.

### T2 · `CoreChannelBridge`, `CoreOutboxDispatcher` y puentes `PortRegistry`
- **Qué:** Implementar `app/backend/yunta/integrations/core_bridge.py`.
- **Verificación:** Transacciones atómicas del Core, despacho fuera de `write_tx` y C01–C24 intactos.

### T3 · Conexión en `webhook_router.py`, `main.py` y documentación
- **Qué:** Conectar comandos/ecos confirmados, `DELIVERY_STATUS` → `provider_inbox` y `POST /api/jobs/dispatch`.
- **Verificación:** OpenAPI válido con `operationId` únicos y auth C12/C19.

### T4 · Suite E2E (`test_whatsapp_core_e2e.py`) y verificación total
- **Qué:** Probar E2E oferta → outbox → aceptación texto/voz creole → espera/no viaje → cancelación 2 pasos → recovery FIFO → doble compromiso → auth/OpenAPI.
- **Verificación:** Todas las suites del repositorio (`voice`, `app/backend`, `optimization`, `voice_smoke`, `demo smoke`) en verde.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Bloqueo SQLite durante HTTP a Meta/ElevenLabs | Timeout / `SQLITE_BUSY` | Cerrar conexión SQLite antes de cualquier llamada HTTP y reabrir solo para actualizar estado |
| Confirmación accidental por audio o cancelación en 1 paso | Incumple D23 / D4 | Audio solo crea `PendingVoiceAction`; `CANCELAR A` pide confirmación `SI CANCELO A` |
| Regresión en tests C01–C24 del Core | Rompe Backend Core READY | Registrar puentes en `PortRegistry` solo cuando flags están activos; correr suite completa |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`. Este plan no acumula historia.
