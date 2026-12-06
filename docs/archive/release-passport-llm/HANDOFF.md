# HANDOFF — release-passport-llm

**Slug:** `release-passport-llm` · **Actualizado:** 2026-12-06 · **Sesión:** validación live con Mistral
**Rama / base:** `fix/mistral-passport-live` integrada en `develop` (backend validado `088a27e`) · **Repositorio:** Yunta

## Objetivo

Pasaporte Laboral completo y editable más los cuatro agentes LLM con Mistral real y configurable, confirmación
humana antes de persistir y fallo cerrado. Contratos para Agentes 1, 3 y 4 en `CONTRATOS.md`.

Cerrar T6/T7: conectividad real, 61 casos sintéticos es/ht, métricas, seguridad, persistencia, snapshot y
smoke Chromium/Playwright del despliegue. Evidencia en `VALIDACION_MISTRAL_LIVE.md`.

## Estado actual

- **Git:** `fix/mistral-passport-live` se integró y publicó en `develop`; backend validado en `088a27e`.
  El informe final está en `VALIDACION_MISTRAL_LIVE.md`. La rama de trabajo no se publica por separado.
- **Documentación:** `PLAN.md`, este handoff, `CONTRATOS.md`, `VALIDACION_MISTRAL_LIVE.md` y
  `PROMPT-CONTINUACION.md`; índice en `docs/README.md`.
- **Decisiones:** ver `PLAN.md` (D1–D8). 009 queda reservada para otro slug; el migrador tolera el hueco.
- **Pendiente inmediato:** adaptar la web a los contratos (§2) y que Agente 3 consuma `evaluation_proposal.v1`.
- **Pendiente de autorización:** promover a `main` (pull request revisado por otra persona).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Pasaporte: lectura, edición, versionado, corrección | Hecha | Una versión y una revisión inmutable por operación |
| Pasaporte: enlaces, consulta del contratista | Hecha | Token opaco, alcance, expiración, revocación, consentimiento |
| Agentes LLM con Mistral | Hecha y verificada live | 61/61 casos, F1 1.00, Playwright 9/9 |
| Contratos Agentes 1/3/4 | Hecha | `CONTRATOS.md`; consumo pendiente en web y evaluación |
| Verificación con proveedor real | **Hecha** | Railway `088a27e`, 11 migraciones, 0 errores en la corrida final |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Smoke real de los cuatro agentes con Mistral | Antes de la demo | Quien tenga la clave | Una llamada por agente aceptada por el esquema estricto; trazas con huellas; sin secretos en Git |
| Adaptar `IntelligenceView.tsx` y el flujo de enlace (`/passport/s/{token}`) | Próxima sesión de Agente 4 | Agente 4 | Botón de disponibilidad envía horas; página de enlace consume el JSON |
| Deduplicar habilidades por mayúsculas en `snapshot_builder` | Próxima sesión de Agente 1 | Agente 1 | `snapshot.skills` sin `PODA`/`poda` duplicados |
| Hash de tokens de enlace en reposo | Después de la demo | Pasaporte + Agente 4 | Token se muestra una sola vez y se guarda su hash |

## Completado en esta sesión

- Migración 010: `passport_revisions` (append-only por triggers), huellas y actor en `llm_traces`, base de versión
  y trazas en `interview_sessions`, contadores en `passport_shares`.
- `passport_edit`: edición atómica con `expected_profile_version`, competencias idempotentes por clave natural,
  evidencia, reglas de disponibilidad validadas y deduplicadas, parches confirmados de entrevista y enriquecimiento.
- `passport_history`: historial, asistencia y jornadas bilateralmente verificadas, solo desde eventos registrados;
  corrige la lectura de la pregunta de reconvocatoria con `volveria_a_convocar`.
- `passport_share`: enlaces con token `secrets.token_urlsafe(24)`, 1–720 h, máx. 10 activos, revocación idempotente.
- `passport.py`: proyección de solo lectura, vista autorizada del contratista (consentimiento o historial),
  oportunidades compatibles desde el snapshot del optimizador.
- `llm_client`: esquema estricto autocontenido, reintentos 408/429/5xx con tope total, salida inválida o truncada
  rechazada, `tool_calls` ignoradas, entrada acotada, saneador de texto no confiable, trazas con huellas.
- Agentes: Smart Profile (entrevista adaptativa con contexto persistente y confirmación atómica), Smart Filter
  (`constraint_checks` MET/UNMET/UNKNOWN sobre el mismo snapshot), Smart Enrichment (plan → propuesta → confirmación)
  y `evaluation_parser` (contrato `evaluation_proposal.v1`).
- Corrección encontrada en pruebas: un parche del LLM ya no borra temporadas ni tareas declaradas.

### Esta sesión (validación live)

- `tools/live_eval/`: runner y 61 casos sintéticos (es/ht) con resultados esperados antes de llamar al LLM.
- `app/web/scripts/e2e-passport-live.cjs` y `npm run e2e:passport:live`: smoke Chromium del despliegue.
- `llm_client`: tarifas verificadas de Mistral Small 4 (0.15/0.60 USD por millón), modelo real en la traza y
  `llm_metrics` (tokens, latencia, costo) en las respuestas de los agentes.
- Smart Profile: `preferred_shift_types` (jornada completa/media/por hora/trato/nocturna); las preguntas
  aclaratorias no bloquean confirmar lo ya declarado y una contradicción sí lo bloquea.
- `.env.example`: variables de tarifas para auditar costos sin hardcodear precios.

**No se tocó:** `engines/`, `integrations/` (WhatsApp, voz), `optimization/`, `app/web/src/` ni ADR.

## Verificación real

| Verificación | Resultado |
|---|---|
| Backend completo en `develop` | **300 pruebas** al cerrar el componente (271 + merges posteriores) |
| Optimización | 77 pruebas + 29 subtests en el release de confianza; sin cambios de este slug |
| Corpus live desplegado (Railway `088a27e`) | **61/61**, F1 1.00, 0 errores, 11 migraciones |
| Corpus limpio por atributo (SQLite sintética + Mistral real) | **61/61**, precisión/recall/F1 1.00, alucinación 0.00 |
| Latencia desplegada p50 / p95 / máx | 4.098 / 11.160 / 13.828 ms |
| Tokens y costo desplegado | 117.827 / 39.380 · US$0.041298 |
| Campaña completa | US$0.28 medidos (≈US$0.30 con smokes); tope US$5 |
| Playwright/Chromium | **9/9 checks**, 0 5xx, captura en `app/web/e2e-artifacts/` |
| Seguridad | 0 cross-worker/cross-tenant, 5/5 inyecciones bloqueadas |
| Persistencia | 4/4 casos; confirmación duplicada idempotente; snapshot actualizado |
| `git diff --check`, archivos ≤1000 líneas | Sin hallazgos |

**No verificado:** persistencia entre redespliegues (B-135), login de UI con password (se usó
`X-Demo-Access`), WhatsApp/voz/Croma/Proof/motores y revisión lingüística humana del criollo sintético.

## Problemas conocidos y bloqueos

1. La base del despliegue es compartida y no conserva `/data` entre redespliegues (B-135). La persistencia
   demostrada es SQLite dentro del mismo proceso.
2. «Excepto los miércoles» y otras indisponibilidades recurrentes sin horas no tienen regla semanal
   negativa en el snapshot. Smart Profile pide horas y no inventa ventanas; extensión para Agente 1.
3. Cambios incompatibles de web (detalle en `CONTRATOS.md` §2): `available_next_days` exige horas,
   `answer` exige `approve=true`, contratista sin entrevistas, enlace compartido sin sesión y
   `confirm` solo sobre `AWAITING_CONFIRMATION`.
4. Los tokens de enlace se guardan en claro (la web los muestra). Mitigado con TTL, revocación y tope.
5. La UI aún no consume la página `/passport/s/{token}` ni el nuevo contrato de enriquecimiento.
6. Agente 3 aún no consume `evaluation_proposal.v1` desde el flujo de evaluación.

## Siguiente acción

`[manual: usuario]` — Decidir si se abre el PR de `develop` a `main`; no se publica `main` sin revisión.

`[agente]` — Tras archivar este slug, Agente 4 adapta la web a `CONTRATOS.md` y Agente 3 consume
`evaluation_proposal.v1`; la deuda quedó en `BACKLOG.md`.

## Criterios de aceptación

- [x] Smoke real de Smart Profile, Smart Filter, Smart Enrichment y evaluación con Mistral.
- [x] 61 casos live ejecutados con métricas reales y F1 de actividades ≥ 0.95.
- [x] 0 mutaciones sin confirmación y 0 competencias/certificaciones inventadas.
- [x] 0 accesos cross-tenant; aislamiento entre trabajadores y roles verificado.
- [x] Persistencia y snapshot verificados después de confirmar.
- [x] Playwright/Chromium contra el despliegue con captura y sin errores 5xx.
- [ ] Web adaptada a los cambios incompatibles y a la página de enlace compartido (deuda B-139).
- [x] Integración en `develop` autorizada y registrada.
- [ ] Agente 3 consume `evaluation_proposal.v1` (deuda B-140).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/archive/release-passport-llm/HANDOFF.md.
El slug está cerrado; el informe live es VALIDACION_MISTRAL_LIVE.md.
Deuda abierta: web/contratos (B-139), Agente 3 (B-140), disponibilidad semanal negativa (B-141).
No reabras el slug sin una decisión nueva; no publiques main sin autorización.
```

## Adenda post-cierre (2026-12-06) — sobre inválido y smoke CLI

Trabajo posterior al cierre del slug, integrado en `develop` desde `fix/llm-envelope-fail-closed`. Se registra
aquí para no reabrir un slug cerrado.

- `agents/llm_client.py`: un `200` con sobre JSON que no es objeto (p. ej. `[]`), o con `choices`/`usage` de
  tipo inesperado, responde `503 LLM_INVALID_OUTPUT` con `manual_edit_available=true` y deja traza
  `INVALID_OUTPUT`; ya no puede escapar un `KeyError`/`AttributeError` sin tipar.
- `python -m yunta.agents.live_smoke` (desde `app/backend`): una llamada real por contrato de agente (seis)
  con datos sintéticos y SQLite en memoria; imprime estado, latencia, tokens y huellas, nunca el contenido ni
  la clave. Sin proveedor sale con código 2 sin tocar la red; un caso fallido no corta los demás.
- `.env.example` y `app/backend/README.md`: `MISTRAL_API_KEY` tiene prioridad sobre `LLM_API_KEY` y ya no se
  declara un cliente inexistente.
- Verificación: `pytest app/backend/tests optimization/tests` 388 pasan + 29 subtests. El smoke real sigue
  pendiente de una clave autorizada (B-138): lo ejecutado usa `httpx.MockTransport`.

