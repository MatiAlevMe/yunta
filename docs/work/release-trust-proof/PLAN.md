# PLAN — release-trust-proof

> Máximo ~300 líneas. Si no cabe, el trabajo son dos slugs.

**Slug:** `release-trust-proof` · **Actualizado:** `2026-12-06`
**Repositorio:** Yunta · **Rama/base:** `feat/release-trust-proof` desde `develop` (`431714e`)

## Objetivo

Completar y verificar la etapa de confianza (F09), verificación, Yunta Proof (F13), evaluación bilateral
(F10) y sincronización offline backend (F16) con datos sintéticos, banderas externas apagadas y límites
explícitos, dejando contratos y evidencia reproducible para el consumidor de frontend.

## Alcance

**Dentro:**

- Evidencia tipada por clase (identidad, habilitaciones laborales, evidencia documental, competencias
  declaradas/ respaldadas, historial operacional, evaluaciones bilaterales, evidencia normativa), con
  fuente, alcance, fecha, vigencia, procedencia, responsable, limitaciones e historial.
- Flujo de evidencia: solicitud, revisión autorizada, corrección, apelación y revocación versionada.
- Alertas de vencimiento 30/14/7 días con deduplicación persistida.
- Adaptador Croma Limitado a capacidades documentadas; identidad en revisión manual con acreditación
  externa pendiente declarada.
- Yunta Proof: código opaco, expiración/replay, check-in/check-out, ACK bilateral sobre la misma versión,
  disputa, corrección, historial inmutable, invalidación de ACK y actualización del historial laboral.
- Evaluación bilateral en ambas direcciones, integración con Proof, rectificación, retiro, apelación,
  versionado, agregados y denominadores; integración de propuestas del agente como borrador confirmable.
- Sincronización offline backend ampliada a check-in y check-out con idempotencia, orden causal,
  reintentos, conflictos, validación de reloj, sesiones expiradas y aislamiento.
- Contratos HTTP para Proof, evaluación, sincronización y métricas verificadas.

**Fuera:**

- Datos personales reales, documentos crudos, identidad de proveedor real, consultas normativas live.
- Frontend, autenticación, motor de asignación, agentes LLM y WhatsApp (no se modifican).
- Rankings públicos, penalizaciones automáticas, listas negras o discriminación.
- Integración en `develop`, push, publicación o merge (requiere autorización en el momento).

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Fases: `docs/ROADMAP.md`
- Mapa: `docs/README.md`
- Decisión que autoriza la etapa: `docs/decisions/0009-etapa-confianza-verificacion-yunta-proof.md`
- Especificaciones: `docs/work/mvp-cuadrillas/features/09_Confianza_Croma.md`, `10_Evaluacion_Bilateral.md`,
  `13_Yunta_Proof.md`, `16_Offline_Sincronizacion.md`

## Contexto técnico

Hechos del repositorio que el plan asume. Se verifican contra los archivos, no contra este texto.

| Hecho | Evidencia |
|---|---|
| Motor puro de confianza existe | `optimization/yunta_confianza/` (`contracts.py`, `engine.py`, `providers.py`) |
| Adaptador transaccional existe y es parcial | `app/backend/yunta/engines/confidence_adapter.py`, `evaluation_service.py` |
| Croma fail-closed | `app/backend/yunta/engines/croma_adapter.py`; `CROMA_ENABLED=false` |
| Sync offline solo admite llegadas | `app/backend/yunta/services/arrivals.py`, `api/routes.py` `/arrivals/sync` |
| Tablas de extensión ya existen | migración `005_extensions.sql` (`evidence_records`, `proof_summaries`, `proof_events`, `evaluations`) |
| No hay proveedor de identidad ni API key live | `.env.example`, `BACKLOG.md` `B-123` |

## Decisiones cerradas

1. Alcance y puertas fijados por ADR 0009 (etapa implementable con datos sintéticos).
2. Trabajo en worktree independiente sobre rama local `feat/release-trust-proof`; no se integra ni se
   publica sin autorización.
3. Migración aditiva `011` si hace falta; nunca se editan migraciones aplicadas (`005`).
4. Cambios de `engines_routes.py` se coordinan con el Agente 1; no se rompen contratos existentes.

## Decisiones abiertas

- Coordinación concreta con el Agente 1 sobre `engines_routes.py` (ver handoff).

## Tareas

### T1 · Certificar línea base

- **Qué:** ejecutar la suite actual en el worktree con venv local.
- **Criterio:** backend y optimization verdes antes de tocar código.
- **Verificación:** `pytest app/backend/tests` y `pytest optimization/tests`.

### T2 · Evidencia tipada y flujo de revisión

- **Qué:** clases de evidencia, campos de alcance/responsable, solicitud→revisión→corrección→apelación→
  revocación; identidad con acreditación externa pendiente.
- **Criterio:** cada registro expone fuente, alcance, fecha, vigencia, procedencia, responsable,
  limitaciones e historial. Una evidencia normativa no cambia el estado de identidad.
- **Verificación:** pruebas unitarias del motor y de servicio; cross-tenant y PII.

### T3 · Alertas de vencimiento persistidas

- **Qué:** alertas 30/14/7 días una sola vez por evidencia/umbral, sin cancelar cupos.
- **Criterio:** emitir exactamente una alerta por umbral y deduplicar reintentos.
- **Verificación:** prueba de idempotencia y de expiración.

### T4 · Adaptador Croma acotado e identidad manual

- **Qué:** mantener Croma limitado a capacidades documentadas; declarar `ACREDITACION_EXTERNA_PENDIENTE`
  para identidad.
- **Criterio:** 429/timeout/vacío → `NO_VERIFICABLE`; cita ausente rechazada; sin PII en payload.
- **Verificación:** pruebas con `httpx.MockTransport` y prueba de PII.

### T5 · Yunta Proof completo

- **Qué:** código opaco con hash, expiración, replay-idempotente y conflicto por payload distinto;
  check-in/out; ACK bilateral de la misma versión; disputa; corrección; historial inmutable; invalidación
  de ACK; actualización del historial laboral.
- **Criterio:** no se crea Proof válido para asignación no confirmada/cancelada; un solo ACK no verifica;
  cambios materiales invalidan ACK y fuerzan nueva versión; la llegada no cuenta como jornada completada.
- **Verificación:** pruebas Y01–Y14 y de concurrencia (dos ACK simultáneos).

### T6 · Evaluación bilateral completa

- **Qué:** ambas direcciones tras cierre de Proof; rectificación/retiro/apelación versionadas; agregados
  con denominador, umbral k y excluir disputados; integración de propuestas del agente.
- **Criterio:** duplicado no suma; NA/silencio fuera del denominador; retiro no penaliza; disputa excluye
  del agregado y recalcula; no hay ranking ni puntaje individual.
- **Verificación:** pruebas E01–E12.

### T7 · Sincronización offline backend ampliada

- **Qué:** eventos `CHECKIN`/`CHECKOUT` con orden causal, idempotencia, reintentos, conflictos,
  validación de reloj, sesión expirada y aislamiento; el servidor es autoridad final.
- **Criterio:** replay devuelve mismo resultado; payload distinto → conflicto; checkout sin checkin →
  conflicto; reloj imposible → revisión; nunca confirma cupos offline.
- **Verificación:** pruebas O01–O14 adaptadas a backend.

### T8 · Contratos y métricas verificadas

- **Qué:** documentar contratos de sincronización, Proof, evaluación y métricas para el consumidor de
  frontend; medir jornadas bilateralmente validadas sin doble conteo.
- **Criterio:** una jornada cuenta una sola vez; disputa ajusta el contador; métricas muestran denominador.
- **Verificación:** prueba de no-doble-conteo y de ajuste por disputa.

### T9 · Regresión y handoff

- **Qué:** correr suite completa, corregir errores, registrar SHA y hechos en `HANDOFF.md`.
- **Criterio:** suite verde y handoff con contratos, cambios, pruebas y bloqueos.
- **Verificación:** regresión backend + optimization.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Confundir llegada con jornada completada | KPI inflado | Estados separados y KPI solo en `VERIFIED_BILATERAL` |
| Doble conteo tras corrección/disputa | Métricas falsas | Proyección derivada del estado actual, `count(distinct assignment_id)` |
| Croma reportado como verificación de identidad | Promesa falsa | Limitación explícita y prueba de separación |
| Replay con payload distinto silencioso | Integridad rota | Conflicto por hash de payload |
| Datos personales filtrándose | Privacidad | Datos sintéticos, guard de PII, sin documentos crudos |
| Romper contratos de `engines_routes.py` | Integración con Agente 1 | Cambios aditivos y coordinación |
| Archivos > 1000 líneas | Mantenibilidad | Dividir por responsabilidad |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`. Este plan no acumula historia.
