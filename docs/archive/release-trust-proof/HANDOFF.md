# HANDOFF — release-trust-proof

> Máximo ~175 líneas. No es bitácora. **Slug cerrado y archivado.**

**Slug:** `release-trust-proof` · **Actualizado:** `2026-12-06` · **Sesión:** integración en `develop` y cierre
**Rama / base:** `feat/release-trust-proof` desde `develop` · **Repositorio:** Yunta

## Objetivo

Completar y verificar confianza (F09), verificación, Yunta Proof (F13), evaluación bilateral (F10) y
sincronización offline backend (F16) con datos sintéticos, banderas externas apagadas y límites explícitos.

## Estado actual

- **Estado:** cerrado e integrado en `origin/develop` el 2026-12-06.
- **Git:** rama `feat/release-trust-proof` publicada en `origin`; `origin/develop` incluye el módulo.
  La rama se integró por merge con `origin/develop` y se resolvieron conflictos (ADR 0010 por choque con
  0009, migraciones 009/010/011 y bloque de evidencia Croma delegado a `evidence_service`).
- **Documentación:** ADR 0010, `PLAN.md`, `HANDOFF.md` y `CONTRATOS.md`; slug archivado en `docs/archive/`.
- **Pendiente de datos reales:** acreditación externa de identidad, Croma live y revisión legal (`B-123`).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 línea base | Hecho | 159 backend + 65 optimization al abrir |
| T2 evidencia tipada | Hecho | `engines/evidence_service.py`; 8 tipos; solicitud→revisión→corrección→apelación→revocación; historial versionado; identidad con `ACREDITACION_EXTERNA_PENDIENTE` |
| T3 alertas 30/14/7 | Hecho | `evidence_alerts`, dedupe por evidencia/versión/umbral; no cancela cupos |
| T4 Croma + identidad manual | Hecho | Croma fail-closed (`503`); PII bloqueada; normativo ≠ identidad probado |
| T5 Yunta Proof | Hecho | código opaco hash, expiración, replay vs conflicto de payload, ACK misma versión, disputa, corrección/resolución, historial inmutable, invalidación de ACK, historial laboral |
| T6 evaluación bilateral | Hecho | ambas direcciones tras cierre Proof; rectify/withdraw/appeal/resolve; denominador + umbral k; integración de propuesta del agente |
| T7 offline backend | Hecho | `services/proof_sync.py` + `POST /api/sync/proof-events`: idempotencia, orden causal, conflicto de payload/época, reloj, aislamiento |
| T8 contratos y métricas | Hecho | `CONTRATOS.md`; `GET /api/trust/metrics` sin doble conteo; disputa ajusta indicador |
| T9 regresión y handoff | Hecho | suite completa verde |

## Completado en esta sesión

- Motor puro: `optimization/yunta_confianza/engine.py`, `codes.py`, `contracts.py` (IDENTITY, WORK_AUTHORIZATION,
  COMPETENCY, OPERATIONAL_HISTORY, BILATERAL_EVALUATION; estado REVOKED; `resolve_dispute`, `summarize_proof`,
  `assess_clock`, `generate_proof_code`, `hash_event_payload`, `question_counts`).
- Servicios: `evidence_service.py`, `evaluation_service.py` (reescrito), `trust_metrics.py`, `proof_sync.py`.
- Adaptador: `confidence_adapter.py` (evidencia delegada, Proof ampliado, código, resolución) y `croma_adapter.py` sin cambios.
- API: `api/trust_routes.py` (10 endpoints nuevos); `main.py` registra el router; `engines_routes.py` recibe
  solo cambios aditivos (`code`, `source_proposal_id`, `agent_trace_id`).
- Migración aditiva `011_trust_proof_offline.sql` (reconstruye `evidence_records` para ampliar `kind`;
  agrega `evidence_alerts`, `proof_codes`, `offline_sync_events`, `proof_metrics_snapshots`, columnas de Proof/evaluación).
- `demo/reset.py` limpia las tablas nuevas.

**No se tocó:** frontend, autenticación, motor de asignación, agentes LLM, WhatsApp.

## Contratos entregados (Agente 4)

Ver `CONTRATOS.md`. Resumen: evidencia `POST /api/evidence/requests|/{id}/review|correct|appeal|revoke`,
`GET /api/evidence/{type}/{id}`, `/id/{id}/history`; Proof `POST /api/proof/{a}/code|event|correct|resolve`,
`GET /api/proof/{a}`, `/events`, `GET /api/workers/{w}/labor-history`; evaluación `POST /api/evaluations…`,
`GET /api/evaluations/aggregates/{subject}`; offline `POST /api/sync/proof-events`; métricas `GET /api/trust/metrics`.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q app/backend/tests` (venv local) | **188 passed** |
| `pytest -q optimization/tests` (`PYTHONPATH=optimization`) | **77 passed** (+29 subtests) |
| `test_trust_stage.py` (integración) | **29 escenarios**: Proof Y01–Y14, evidencia, evaluación E01–E12, offline O01–O14, cross-tenant, replay, disputa ajusta métrica, no doble conteo |
| `test_trust_stage.py` (engine puro) | códigos, reloj, hash de payload, alertas, denominadores, disolución de ACK |
| OpenAPI | 100 operation IDs únicos; 10 rutas nuevas documentadas |
| `yunta.demo reset --yes`, `smoke`, `inspect` | reset OK; `{"estado":"OK","violaciones":[]}`; 9 migraciones, última 11 |

**No verificado:** proveedor de identidad real, Croma live, datos personales, Playwright independiente, Docker.

## Problemas conocidos y bloqueos

1. `develop` local se adelantó por fast-forward a `origin/develop` (`431714e`), sin merge ni push.
2. En Windows falta la base de zonas horarias del sistema; el venv instala `tzdata`.
3. Acreditación externa de identidad pendiente (D4); Croma legal pendiente (`B-123`).
4. Una disputa/corrección retira la jornada del conteo y del historial laboral (verificado en pruebas).

## Siguiente acción

`[manual: usuario]` — revisar `ADR 0010` y `CONTRATOS.md`; decidir si se coordina con el Agente 1 la
migración de las rutas nuevas de confianza hacia `engines_routes.py` y la integración de frontend.

`[agente]` — sobre la rama, ejecutar la verificación de Playwright/Docker cuando existan herramientas y
credenciales; no integra ni publica sin autorización.

## Criterios de aceptación pendientes

- [x] Evidencia tipada con fuente, alcance, fecha, vigencia, procedencia, responsable, limitaciones e historial.
- [x] Alertas 30/14/7 deduplicadas y sin cancelar cupos.
- [x] Croma acotado e identidad en revisión manual con acreditación externa pendiente.
- [x] Proof completo con ACK bilateral de la misma versión e invalidación por cambio material.
- [x] Evaluación bilateral con rectificación, retiro, apelación, versionado y denominadores.
- [x] Sincronización offline backend con check-in/check-out y conflictos.
- [x] Contratos y métricas sin doble conteo entregados.
- [x] Regresión verde y handoff cerrado.
- [ ] Integración en `develop`, push y merge (requieren autorización explícita).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/archive/release-trust-proof/{PLAN.md,HANDOFF.md,CONTRATOS.md} y el ADR 0010.
Acción manual: revisar el ADR 0010 y los contratos; decidir la coordinación con el Agente 1 y el frontend.
Acción de agente: ejecutar Playwright/Docker cuando existan herramientas; no integrar en develop ni hacer push sin autorización.
Si el prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Plan: `PLAN.md` · Contratos: `CONTRATOS.md`
- Decisión: `docs/decisions/0010-etapa-confianza-verificacion-yunta-proof.md`
- Contexto: `docs/PROJECT_CONTEXT.md` · Roadmap: `docs/ROADMAP.md` · Reglas: `AGENTS.md`
