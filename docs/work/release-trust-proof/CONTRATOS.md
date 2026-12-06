# Contratos de confianza, Proof, evaluación y sincronización (para el consumidor de frontend)

> Entrega del slug `release-trust-proof` al Agente 4. Describe el HTTP real que existe hoy en
> `app/backend`. No promete verificación oficial de identidad, ni pago, ni cumplimiento legal.
> Todos los errores usan `{error:{code,message,details,request_id,retryable}}`. El actor siempre
> sale de la sesión; nunca del payload. Alcance autorizado por `docs/decisions/0010-etapa-confianza-verificacion-yunta-proof.md`.

## Errores comunes

| Código | HTTP | Cuándo |
|---|---|---|
| `UNAUTHORIZED` | 401 | Sin sesión o sesión expirada → reautenticar. |
| `FORBIDDEN` | 403 | Rol/actor sin permiso o no participante. |
| `NOT_FOUND` | 404 | Recurso inexistente o de otro tenant. |
| `CONFLICT` | 409 | Replay con payload distinto, versión vieja, orden causal, reloj imposible. |
| `INVALID_STATE` | 409 | Transición no permitida (asignación no confirmada, evidencia revocada, etc.). |
| `VALIDATION_ERROR` | 422 | Payload inválido (p. ej. respuesta de evaluación fuera de catálogo). |
| `PROVIDER_UNAVAILABLE` | 503 | Croma sin clave/deshabilitado → tratar como «no verificable». |

## Evidencia (F09)

**Tipos (`kind`)** — nunca se fusionan en un sello global:
`IDENTITY`, `WORK_AUTHORIZATION`, `DOCUMENT_REVIEW`, `COMPETENCY`, `OPERATIONAL_HISTORY`,
`BILATERAL_EVALUATION`, `NORMATIVE_REFERENCE`, `AUTHORIZED_REGISTRY`.
`NORMATIVE_REFERENCE` **no** es verificación de identidad; el ítem expone `not_identity_verification`.

Cada registro expone `source{provider,title,reference,provenance,retrieved_at}`, `scope`,
`valid_from`, `valid_until`, `effective_status`, `reviewer_ref`, `responsible_ref`, `limitations`,
`version`, `supersedes_id`, `revoked`, `accreditation_pending`.

- `POST /api/evidence/requests` `{subject_type,subject_id,kind,purpose,summary,source_provider,source_title,source_reference,source_provenance?,scope?,valid_from?,valid_until?,limitations?,responsible_ref?}` → `201` (estado `PENDIENTE`).
- `POST /api/evidence/{id}/review` (rol `REVIEWER`/`SYSTEM`) `{summary?,valid_from?,valid_until?,limitations?}` → `200` (`EVIDENCIA_REVISADA`).
- `POST /api/evidence/{id}/correct` (contratista/system/reviewer) `{new_summary,reason}` → nueva `version`.
- `POST /api/evidence/{id}/appeal` (trabajador incluido) `{reason}` → `REQUIERE_ACLARACION` + `APPEAL_PENDING`.
- `POST /api/evidence/{id}/revoke` (rol `REVIEWER`/`SYSTEM`) `{reason}` → `REVOKED` (histórico intacto).
- `GET /api/evidence/{subject_type}/{subject_id}` → `records`, `evidence_types`, `expiry_alerts`, `new_alerts_recorded`.
- `GET /api/evidence/id/{id}/history` → todas las versiones.

**Identidad**: con revisión manual el registro devuelve `accreditation_status: "ACREDITACION_EXTERNA_PENDIENTE"`.
No existe proveedor de identidad autorizado; la UI no debe mostrar «identidad verificada».

**Alertas de vencimiento**: umbrales `30/14/7` días, deduplicadas por evidencia/versión/umbral
(`new_alerts_recorded`). El vencimiento **no** cancela cupos: exige revisión humana.

**Croma**: `POST /api/evidence/normative-query {query,jurisdiction?,per_page?}`. Sin `CROMA_ENABLED`
y clave devuelve `503`. Con proveedor: `status ∈ OK|NO_RESULTS|NO_VERIFIABLE|RATE_LIMITED|UNAVAILABLE|SCHEMA_ERROR`.
`NO_RESULTS` **no** significa «cumple»; bloquea PII (RUT/correo/teléfono) localmente.

## Yunta Proof (F13)

- `POST /api/proof/{assignment_id}/code` `{worker_id,ttl_hours?}` (contratista/system) → `{code,code_prefix,expires_at}`.
  El token se devuelve una vez; el servidor solo guarda su hash.
- `POST /api/proof/{assignment_id}/event` `{kind,occurred_at?,summary_version?,client_event_id?,reason?,code?}`.
  `kind ∈ CHECKIN|CHECKOUT|WORKER_ACK|CONTRACTOR_ACK|DISPUTE`.
  - `CHECKIN`/`CHECKOUT`: solo asignación `CONFIRMADA`/`ASISTIO`. `CHECKOUT` exige `CHECKIN` previo y hora ≥ entrada.
  - ACK: exige `summary_version` = versión vigente; un solo ACK no verifica; dos de la misma versión → `VERIFIED_BILATERAL`.
  - `client_event_id` con el mismo payload = replay idempotente; con otro payload = `409`.
- `GET /api/proof/{assignment_id}` → `{status,version,summary_version,summary_hash,arrived,completed_bilateral,worker_ack,contractor_ack,next_action,...}`.
- `GET /api/proof/{assignment_id}/events` → historial inmutable.
- `POST /api/proof/{assignment_id}/correct` (contratista/system/reviewer) `{reason}` → `DISPUTED`, `summary_version+1`, ACK limpiados.
- `POST /api/proof/{assignment_id}/resolve` (rol `REVIEWER`/`SYSTEM`) `{reason,new_checkin?,new_checkout?}` → `AWAITING_ACK`, nuevo ACK requerido.
- `GET /api/workers/{worker_id}/labor-history` (trabajador propio o contratista/system/reviewer) → jornadas con `completed_bilateral`.

**Reglas de UI**: `arrival_is_not_completion: true`. Mostrar «Jornadas validadas por ambas partes»,
nunca «pagadas» ni «asistencia total». Una llegada no es jornada completada.

## Evaluación bilateral (F10)

- `POST /api/evaluations` `{assignment_id,direction,answers[{question,answer}],source_proposal_id?,agent_trace_id?}` → `201`.
  `direction` derivado del rol. Requiere jornada cerrada en Proof. Única por dirección/asignación.
  `answer ∈ SI|NO|NO_APLICA|NO_SE|PREFIERO_NO_RESPONDER`.
- Envío desde propuesta del agente: el LLM propone (`POST /api/agents/evaluations/parse`, no persiste);
  al confirmar, el frontend envía las respuestas elegidas con `source_proposal_id` y `agent_trace_id`.
- `POST /api/evaluations/{id}/rectify` `{answers,reason}` → nueva versión.
- `POST /api/evaluations/{id}/withdraw` `{reason}` → `WITHDRAWN`, sin penalización.
- `POST /api/evaluations/{id}/appeal` `{reason}` → `UNDER_REVIEW`, excluida del agregado.
- `POST /api/evaluations/{id}/resolve-appeal` (rol `REVIEWER`/`SYSTEM`) `{uphold,reason}`.
- `GET /api/evaluations/aggregates/{subject_id}?min_sample=` → `aggregates[{question,n,yes,distinct_assignments,rate}]`,
  `insufficient_sample`, `excluded_disputed_or_withdrawn`, `no_individual_score: true`.
  `n` es denominador; `rate` es `null` si `n<k` o hay menos de `k` personas distintas. No hay ranking ni puntaje individual.

## Sincronización offline (F16)

- `POST /api/sync/proof-events` (trabajador propio / contratista / system) `{events:[...]}` (máx. 50).
  Cada evento: `client_event_id` (UUID estable), `assignment_id`, `event_type ∈ CHECKIN|CHECKOUT`,
  `occurred_at_device?`, `device_timezone?`, `expected_proof_version?`, `code?`, `demo_run_id?`, `payload_version`.
- Respuesta: `{as_of,demo_run_id,server_is_authority:true,confirms_capacity_offline:false,results:[{client_event_id,assignment_id,event_type,status,server_event_id,server_version,current_state,requires_review,message}]}`.
  - `status ∈ SYNCED|CONFLICT|FAILED`; un ítem en conflicto no descarta los demás.
  - Replay con el mismo payload → mismo `status`/`server_event_id`.
  - Payload distinto, época distinta, `CHECKOUT` sin `CHECKIN`, o reloj futuro → `CONFLICT`.
  - `requires_review:true` cuando el reloj declarado queda fuera de tolerancia.

**Reglas de UI**: sin conexión mostrar «Guardado en este dispositivo; aún no confirmado por Yunta».
Nunca confirmar cupos ni aceptar ofertas offline. Reintentar con backoff; `409`/`INVALID_STATE` = intervención.
En `401` reautenticar sin perder la cola autorizada.

## Métricas verificadas (F11/F13)

- `GET /api/trust/metrics?faena_id=&min_sample=` (contratista/system/reviewer) →
  `jornadas_bilateralmente_validadas` (conteo distinto por `assignment_id`), `jornadas_disputadas`,
  `jornadas_solo_llegada`, `jornadas_pendientes_ack`, `capacity_required`, `total_proofs`,
  `disputed_evaluations`. Una disputa/corrección retira la jornada del conteo y del historial laboral.
  `count_method` documenta el denominador; no hay doble conteo.

## Invariantes que el frontend puede asumir

1. No hay Proof válido para asignaciones no confirmadas ni canceladas.
2. Un solo ACK nunca marca `VERIFIED_BILATERAL`.
3. Un cambio material invalida ACK previos y sube `summary_version`.
4. Reutilizar `client_event_id` con otro payload es `409`.
5. La llegada no cuenta como jornada completada.
6. Evidencia normativa / identidad manual nunca se muestran como verificación oficial.
7. Las evaluaciones no producen puntaje individual, ranking ni listas negras.
8. El servidor es la autoridad final; offline no confirma cupos.
