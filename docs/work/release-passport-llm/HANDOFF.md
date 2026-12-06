# HANDOFF — release-passport-llm

**Slug:** `release-passport-llm` · **Actualizado:** 2026-12-06 · **Sesión:** Pasaporte Laboral y agentes LLM
**Rama / base:** `feat/release-passport-llm` (local) integrada en `develop` por merge `05ddfba`; base previa `origin/develop` cc281b6 · **Repositorio:** Yunta

## Objetivo

Pasaporte Laboral completo y editable más los cuatro agentes LLM con Mistral real y configurable, confirmación
humana antes de persistir y fallo cerrado. Contratos para Agentes 1, 3 y 4 en `CONTRATOS.md`.

## Estado actual

- **Git:** código y pruebas en `679ad46`, documentación en `caef54e`, merge `--no-ff` en `develop` `05ddfba`
  (autorizado por el usuario en el momento; antes se avanzó `develop` a `origin/develop` 431714e por fast-forward).
  La rama de trabajo sigue local y no se publicó en `origin`.
- **Documentación:** `PLAN.md`, este handoff, `CONTRATOS.md` y `PROMPT-CONTINUACION.md` (prompt autocontenido para
  que otro agente retome el trabajo); índice en `docs/README.md`.
- **Decisiones:** ver `PLAN.md` (D1–D8). 009 queda reservada para otro slug; el migrador tolera el hueco.
- **Pendiente inmediato:** verificación en vivo con Mistral (T6) y adaptación de la web a los cambios incompatibles.
- **Pendiente de autorización:** promover a `main` (pull request revisado por otra persona).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Pasaporte: lectura, edición, versionado, corrección | Hecha | Una versión y una revisión inmutable por operación |
| Pasaporte: enlaces, consulta del contratista | Hecha | Token opaco, alcance, expiración, revocación, consentimiento |
| Agentes LLM con Mistral | Hecha en código | Sin verificación en vivo |
| Contratos Agentes 1/3/4 | Hecha | `CONTRATOS.md`; consumo pendiente en web y evaluación |
| Verificación con proveedor real | Pendiente | Requiere clave autorizada (B-138) |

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

**No se tocó:** `engines/`, `integrations/` (WhatsApp, voz), `optimization/`, `app/web/` ni ADR.

## Continuación 2026-12-06

- `llm_client`: un `200` con un sobre JSON que no es objeto (o `choices`/`usage` con un tipo inesperado) ya no
  provoca un error sin tipar; responde `503 LLM_INVALID_OUTPUT` con `manual_edit_available=true` y deja traza
  `INVALID_OUTPUT`. El contrato de fallo cerrado no cambia: ahora también se cumple en ese borde.
- Documentación: `app/backend/README.md` y `.env.example` dejan de declarar un cliente OpenAI inexistente y
  describen el cliente Mistral (`MISTRAL_API_KEY` con prioridad sobre `LLM_API_KEY`).
- `python -m yunta.agents.live_smoke` (desde `app/backend`): una llamada real por contrato de agente con
  datos sintéticos, base SQLite en memoria, salida sin contenido ni clave y verificación de huellas en
  `llm_traces`. Sin proveedor sale con código 2; un fallo no corta los demás casos.
- Rama local `fix/llm-envelope-fail-closed`; no integrada en `develop` ni publicada.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest app/backend/tests` | 224 pasan (159 previas + 65 nuevas); tras el merge con Twilio (431714e), backend + optimización: 289 pasan |
| `pytest optimization/tests` | 65 pasan |
| `test_llm_provider.py` en `fix/llm-envelope-fail-closed` | 22 pasan (19 + 3 nuevas de sobre y contadores inválidos) |
| `test_llm_live_smoke.py` en `fix/llm-envelope-fail-closed` | 3 pasan con cliente falso; no tocan la red |
| Smoke CLI con `httpx.MockTransport` | 6/6 OK y 6 filas en `llm_traces` con huellas; sin red |
| `pytest app/backend/tests optimization/tests` en `fix/llm-envelope-fail-closed` | 295 pasan |
| `pytest tests` (raíz) | 6 pasan; 1 falla: `test_live_tts_to_stt_roundtrip` exige clave de ElevenLabs (ajeno a este slug) |
| Cliente Mistral | Contrato HTTP, reintentos, salidas inválidas y trazas con `httpx.MockTransport` |
| Agentes | LLM guionado (`ScriptedLLM`): confirmación humana, validación en servidor, fail-closed, inyección |
| `git diff --check`, finales LF, archivos ≤1000 líneas | Sin hallazgos |

**No verificado:** ninguna llamada a Mistral real (sin credenciales autorizadas); por tanto no se afirma que el
proveedor acepte `response_format: json_schema` estricto ni que interprete bien. Tampoco se corrió `npm`/Playwright
(la web no se modificó y no hay `node_modules` en el worktree).

## Problemas conocidos y bloqueos

1. Sin clave de Mistral no se puede cerrar T6. Configurar `MISTRAL_API_KEY` (o `LLM_API_KEY`), `LLM_ENABLED=true`
   y, si aplica, `LLM_MODEL`/`LLM_BASE_URL`; no pegar la clave en el chat ni en Git.
2. Cambios incompatibles (detalle en `CONTRATOS.md` §2): `available_next_days` exige horas, `answer` exige
   `approve=true`, contratista sin entrevistas, `503` en lugar de `409`, enlace compartido sin sesión.
3. `confirm` solo acepta sesiones `AWAITING_CONFIRMATION`: el atajo de WhatsApp "CONFIRMO PERFIL" sobre una sesión
   `DRAFT` ahora no confirma. El canal (`integrations/`) no es de este slug; avisar a su responsable.
4. Los tokens de enlace se guardan en claro (la web los muestra). Mitigado con TTL, revocación y tope.
5. `develop` local quedó detrás de `origin/develop`; esta rama nació de `origin/develop`. Al integrar, usar esa base.

## Siguiente acción

`[manual: usuario]` — Antes de la demo, desde `app/backend` y con la clave exportada en su terminal:

```powershell
$env:LLM_ENABLED = "true"
$env:MISTRAL_API_KEY = "<clave>"
python -m yunta.agents.live_smoke
```

No pegar la clave en el chat ni en Git; compartir solo la salida (OK/FAIL por agente, latencia y traza).

`[agente]` — Con esa salida, registrar el resultado por agente en este handoff; si Mistral rechaza un esquema,
ajustar `provider_schema()` y repetir el smoke. Si el proveedor responde pero la interpretación es deficiente,
registrarlo como hallazgo de calidad, no como fallo de esquema.

## Criterios de aceptación pendientes

- [ ] Smoke real de Smart Profile, Smart Filter, Smart Enrichment y evaluación con Mistral.
- [ ] Web adaptada a los cambios incompatibles y a la página de enlace compartido.
- [x] Integración en `develop` autorizada y registrada (`05ddfba`).
- [ ] Agente 3 consume `evaluation_proposal.v1` desde el flujo de evaluación.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug `release-passport-llm`.
Acción manual: desde `app/backend`, ejecutar `python -m yunta.agents.live_smoke` con `LLM_ENABLED=true` y
`MISTRAL_API_KEY` exportados en la terminal; compartir solo la salida.
Acción de agente: registrar el resultado por agente; si el esquema falla, ajustar `provider_schema()`.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```
