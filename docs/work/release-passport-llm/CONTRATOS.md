# CONTRATOS — release-passport-llm

Contratos que el Pasaporte Laboral y los agentes LLM entregan a los demás carriles. La fuente de verdad
es el código y `/openapi.json`; este documento resume lo que otros agentes necesitan para integrarse y se
verifica contra `app/backend/tests/test_passport_api.py`, `test_agents_llm.py` y `test_llm_provider.py`.

## 1. Reglas transversales

- El actor siempre sale de la sesión. Ningún cuerpo nombra al autor ni, para un trabajador, al dueño del Pasaporte.
- Toda edición manda `expected_profile_version` (obligatorio en `PATCH /profile`, opcional en el resto). Una versión
  vieja responde `409`. Una edición que no cambia nada no versiona (idempotente).
- Una operación avanza **una** versión, deja **una** revisión inmutable (`passport_revisions`) y sincroniza la
  caché `workers.skills_declared`. La fuente de las competencias es `worker_competencies`.
- El LLM propone; nunca confirma cupos ni escribe el Pasaporte solo. Persistir exige una acción humana
  autenticada (`…/confirm` o `…/answer` con `approve=true`).
- Sin proveedor LLM o ante respuesta inválida: `503`, `error.code=PROVIDER_UNAVAILABLE` y
  `error.details = {reason_code, manual_edit_available: true, mutates_state: false}` con `reason_code` ∈
  `LLM_UNAVAILABLE | LLM_PROVIDER_ERROR | LLM_INVALID_OUTPUT`. La edición manual sigue disponible.
- Un relato que intenta instrucciones al sistema se bloquea con `403` y `reason_code=PROMPT_INJECTION_BLOCKED`.

## 2. Para Agente 4 (web): endpoints y DTO

Roles: `W` trabajador, `C` contratista, `S` SYSTEM, `R` REVIEWER. `PassportDTO` = `disclaimer, basic_info,
competencies[], experience[], availability, preferences, labor_history{items, verified_shifts[], indicators},
attendance, trust` (+ `shares`, `evaluations` solo para el propio trabajador/SYSTEM).

| Método y ruta | Rol | Qué hace |
|---|---|---|
| `GET /api/passport/me` | W (propio), S/R (`?worker_id`) | Pasaporte completo, solo lectura |
| `PATCH /api/passport/me/profile` | W | Edición parcial; `null` explícito limpia `zone_label`, `max_travel_minutes`, `min_pay_minor`, `min_pay_unit` |
| `POST/PATCH/DELETE /api/passport/me/competencies[/{id}]` | W | Competencias (clave natural actividad+cultivo; repetir no duplica) |
| `POST/DELETE /api/passport/me/competencies/{id}/evidence[/{evidence_id}]` | W | Vincula/desvincula evidencia propia ya subida |
| `POST /api/passport/workers/{worker_id}/competencies/{id}/review` | R/S | Corrección autorizada del respaldo (`DOCUMENT_BACKED` exige evidencia revisada) |
| `POST/DELETE /api/passport/me/availability[/{rule_id}]` | W | Reglas `WEEKLY`, `EXACT`, `EXCEPTION_UNAVAILABLE`, `PREFERENCE` (con zona horaria; sin duplicados) |
| `GET /api/passport/me/revisions` | W (propio), S/R | Historial inmutable: quién, cuándo, origen (`MANUAL`, `LLM_INTERVIEW`, `LLM_ENRICHMENT`, `REVIEW`), trazas LLM |
| `GET /api/passport/me/opportunities` | W | `compatible[]` y `excluded[]` con `reasons[]`; `reserves_slot=false` |
| `GET/POST /api/passport/me/shares`, `DELETE …/{share_id}` | W | Lista, crea (`sections`, `ttl_hours` 1–720; máx. 10 activos) y revoca (idempotente) |
| `GET /api/passport/shared/{token}` | **sin sesión** | Vista navegable de solo lectura; `Cache-Control: no-store`, `X-Robots-Tag: noindex` |
| `GET /api/contractors/workers/{worker_id}/passport` | C (S/R) | Vista acotada; solo con consentimiento de contacto o historial con ese contratista |
| `GET /api/skills/catalog` | W/C/S/R | Catálogo de competencias (es/ht) |
| `POST /api/agents/profile/interview` | W/S | Turno de entrevista; devuelve propuesta, preguntas y faltantes |
| `GET …/interview/{session_id}`, `POST …/cancel`, `POST …/confirm` | W | Retomar, cancelar, confirmar (`{"confirm": true}`) |
| `POST /api/agents/filter/parse` | C/S/R | Necesidad en lenguaje natural → ranking con `constraint_checks` |
| `POST /api/agents/enrichment/plan` | C/S/R | Brechas de datos que limitan la cobertura |
| `POST /api/agents/enrichment/{plan_id}/propose` | W/C/S | Interpreta texto libre y deja una propuesta (no guarda) |
| `POST /api/agents/enrichment/{plan_id}/answer` | W/C/S | Confirma (`approve=true`) la propuesta o datos explícitos |
| `POST /api/agents/evaluations/parse` | W/C/S | Relato → `evaluation_proposal.v1` (no guarda) |
| `GET /api/agents/evaluations/questions` | W/C/S/R | Preguntas F10 por dirección (es/ht) |

Enlace compartido: `share_path=/api/passport/shared/{token}` (JSON) y `share_page_path=/passport/s/{token}` (ruta
SPA que debe construir la web y que consuma el JSON). El token se muestra completo solo al trabajador dueño.
Secciones compartibles: `basic_info, competencies, experience, availability, preferences, labor_history,
attendance, trust`. `availability` compartida nunca incluye compromisos con otras faenas. Token desconocido o
revocado → `404` idéntico; expirado → `403 SHARE_EXPIRED`.

**Cambios incompatibles que la web debe adaptar**

1. `POST …/enrichment/{plan_id}/answer` con `available_next_days` exige `day_start_time` y `day_end_time`
   (`422 EXPLICIT_HOURS_REQUIRED`); el sistema ya no inventa horarios. El botón demo de `IntelligenceView.tsx`
   que envía solo `available_next_days: 3` debe pedir las horas o usar `availability_windows`.
2. `answer` requiere `approve=true`; una propuesta se confirma con `from_proposal=true`.
3. Un contratista ya no ejecuta entrevistas de trabajadores; solo `W/S`. Solo el trabajador confirma la suya.
4. Sin LLM las rutas responden `503` (antes `409`). El campo `manual_edit_available` indica el camino manual.
5. `GET /api/passport/shared/{token}` ya no exige sesión; la autoridad es el token.
6. `confirm` solo acepta sesiones en `AWAITING_CONFIRMATION` (una sesión `DRAFT` con contradicciones no se confirma).

## 3. Para Agente 1 (optimizador): el Pasaporte alimenta el snapshot

No hay un segundo camino: `snapshot_builder.build_snapshot` ya lee el Pasaporte.

| Dato del Pasaporte | Campo del snapshot |
|---|---|
| `worker_competencies` con respaldo `DECLARED`, `OPERATIONAL_BACKED` o `DOCUMENT_BACKED` + caché heredada | `worker.skills` |
| reglas `EXACT` y `WEEKLY` (expandida en el horizonte) menos `EXCEPTION_UNAVAILABLE` y compromisos | `worker.availability` |
| `min_pay_minor`/`min_pay_unit`, `max_travel_minutes`, preferencias de transporte | `candidate.terms_allowed` |
| `workers.opt_in` y `active` | `worker.allows_contact` y pertenencia al snapshot |

Disponibilidad `UNKNOWN` jamás se trata como disponible. Cada edición sube `workers.profile_version`, que alimenta
`snapshot.version`. Nota para Agente 1: `snapshot.skills` puede traer la misma competencia en mayúsculas (caché
heredada `PODA`) y en minúsculas (catálogo `poda`); el solver compara en mayúsculas, pero conviene deduplicar en
el snapshot. `domain.compatibility.KNOWN_SKILLS` (6 códigos) diverge de `competency_catalog`; Smart Filter ya no
la usa.

## 4. Para Agente 3 (evaluación bilateral): `evaluation_proposal.v1`

`POST /api/agents/evaluations/parse` con `{assignment_id, direction, text}`. Solo el participante (trabajador →
`WORKER_TO_CONTRACTOR`; contratista de la faena → `CONTRACTOR_TO_WORKER`) y dentro de su tenant. Respuesta:

```json
{
  "contract_version": "evaluation_proposal.v1",
  "assignment_id": "…", "direction": "WORKER_TO_CONTRACTOR",
  "proposed_answers": [{"question": "cumplio_pago", "answer": "SI"}],
  "unanswered_questions": ["cumplio_horario"],
  "observed_competencies": [],
  "action_hint": "SUBMIT | RECTIFY", "existing_evaluation_id": null,
  "shift_closed": false, "proof_status": null,
  "submit_body": {"assignment_id": "…", "direction": "…", "answers": [ … ]},
  "requires_confirmation": true, "mutates_state": false,
  "llm_trace_id": "LLM-…", "prompt_version": "evaluation_parse.v2"
}
```

- Respuestas válidas: `SI, NO, NO_APLICA, NO_SE, PREFIERO_NO_RESPONDER`. Solo claves del catálogo
  (`GET /api/agents/evaluations/questions`); lo demás se descarta. La pregunta de reconvocatoria es
  `volveria_a_convocar` (`evaluation_catalog.REINVITE_QUESTION_KEY`).
- `observed_competencies` solo en `CONTRACTOR_TO_WORKER` y solo códigos del catálogo; **no** respalda nada.
- La persona revisa y envía `submit_body` a `POST /api/evaluations` (o a `…/{id}/rectify` con `reason` si
  `action_hint=RECTIFY`). El agente nunca escribe `evaluations` ni cierra jornadas.

## 5. Trazabilidad e inferencia

Cada llamada deja una fila en `llm_traces`: agente, versión de prompt, proveedor, modelo, estado, tokens, latencia,
costo, `prompt_sha256`, `response_sha256`, `actor_id` y `subject_id`. **No** se guarda el contenido del relato ni de
la respuesta. `passport_revisions.llm_trace_ids_json` enlaza cada cambio confirmado con las trazas que lo
propusieron. Versiones de prompt: `smart_profile.v3`, `smart_filter.v3`, `smart_enrichment.v3`,
`smart_enrichment_interpret.v1`, `smart_enrichment_explain.v1`, `evaluation_parse.v2`, `what_if_explain.v1`.

## 6. Defensa contra inyección de instrucciones

Todo texto de terceros va dentro de `<untrusted_user_input>` tras un saneador (NFKC, sin caracteres de control,
etiqueta falsificada neutralizada, largo acotado). Cada prompt de sistema trae las reglas S1–S5. El LLM no tiene
herramientas y sus `tool_calls` se ignoran. Toda salida se valida otra vez en el servidor (catálogo, fechas con zona
horaria, rangos, dirección y participación) antes de proponer o persistir. El flag `rejected_unsafe_request`
corta el flujo con `403`.
