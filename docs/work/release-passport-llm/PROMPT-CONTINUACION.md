# PROMPT-CONTINUACION — release-passport-llm

Prompt autocontenido para que otro modelo o agente (por ejemplo DeepSeek) retome el trabajo con todo el
contexto. No contiene secretos ni datos personales. Si el prompt y `HANDOFF.md` discrepan, manda el handoff.

```text
Eres un ingeniero senior que continúa un trabajo ya hecho en el repositorio Yunta. Responde en español. Lee este contexto completo antes de proponer o cambiar nada. No inventes datos, métricas, resultados ni tecnologías: si falta evidencia, dilo y pregunta.

## 1. Qué es Yunta
Base pública de investigación y experimentación de agentes de IA para industrias esenciales y desatendidas. El MVP es un demo de coordinación de cupos para cuadrillas agrícolas (trabajadores, contratistas, faenas, asignaciones, optimizador multi-faena). Backend FastAPI + SQLite (WAL) en `app/backend/yunta`, web en `app/web`, optimizador en `optimization/`. Las prioridades del proyecto son presentar y demostrar la idea; los datos son sintéticos.

## 2. Reglas no negociables (AGENTS.md es la fuente de verdad)
- Los documentos versionados y el código son la fuente; el chat no es estado.
- Commits atómicos, `tipo(scope): descripción` en español.
- En `origin` solo existen `main` y `develop`. Las ramas de trabajo son locales.
- Integrar en `develop` (merge o push), hacer push a `main`, publicar ramas, cambiar visibilidad o tocar repos externos requiere autorización explícita del usuario en el momento. Nunca force-push ni reescribir historial.
- Sin secretos (`.env`, claves, tokens), sin audios/capturas ni datos personales (RUT, nombres, teléfonos, correos) en Git.
- Archivos ≤ 1000 líneas. `PLAN.md` ≤ 300 líneas y `HANDOFF.md` ≤ 175.
- Distinguir lo ejecutado de lo asumido; no presentar simulaciones como integraciones reales.
- No agregar dependencias, runtime, CI ni servicios externos sin autorización.
- Al integrar en `develop`, actualizar el `HANDOFF.md` del slug tocado.
- Arranque de sesión: leer `AGENTS.md`, `docs/README.md` y el `PLAN.md`/`HANDOFF.md` del slug.

## 3. Qué se hizo (slug `release-passport-llm`)
Se completó el Pasaporte Laboral y los agentes LLM. Quedó integrado en `develop` con el merge `05ddfba` (código `679ad46`, docs `caef54e`, registro `7df9aca`) y publicado en `origin/develop`. La rama `feat/release-passport-llm` sigue local.

**Pasaporte Laboral**
- Es una proyección de solo lectura. Las fuentes son `workers`, `worker_passport_profiles`, `worker_competencies`, `worker_availability_rules` y los eventos de asignación, Proof y evaluación.
- `workers.skills_declared` es solo una caché derivada para el optimizador; se reconstruye con `sync_skills_cache`.
- `services/passport_edit.py`: cada edición sube una versión (`profile_version`), deja una revisión inmutable en `passport_revisions` (append-only por triggers) y acepta `expected_profile_version` (409 si está vieja). Es idempotente.
- Las competencias usan clave natural actividad+cultivo. `DOCUMENT_BACKED` exige evidencia revisada.
- Un parche propuesto por un LLM hace merge y no borra lo ya declarado; la edición manual reemplaza.
- `services/passport_history.py`: historial, asistencia y jornadas bilateralmente verificadas, solo desde eventos registrados.
- `services/passport_share.py`: enlaces con token `secrets.token_urlsafe(24)`, 1–720 h, máx. 10 activos, revocación idempotente. Token desconocido y revocado responden 404 idéntico; expirado responde 403 `SHARE_EXPIRED`. Los tokens se guardan en claro (la web los muestra).
- `services/passport.py`: proyección, vista autorizada del contratista (solo con `opt_in` o historial con ese contratista) y oportunidades compatibles construidas sobre `snapshot_builder.build_snapshot`.
- Migración `010_passport_revisions_traceability.sql`. La 009 está reservada para otro slug y el migrador tolera huecos.

**Agentes LLM (Mistral configurable, fail-closed)**
- `agents/llm_client.py`: cliente Mistral con JSON Schema estricto autocontenido, reintentos 408/429/5xx con tope total, salida inválida o truncada rechazada, `tool_calls` ignoradas, entrada acotada y saneador de texto no confiable (`<untrusted_user_input>`). Las trazas en `llm_traces` guardan solo huellas SHA-256, actor y sujeto, nunca el contenido.
- Smart Profile (`smart_profile.py`): entrevista adaptativa con contexto persistente; propone un parche y solo el trabajador dueño lo confirma, de forma atómica.
- Smart Filter (`smart_filter.py`): necesidad en lenguaje natural → ranking con `constraint_checks` (MET/UNMET/UNKNOWN/NOT_SPECIFIED) sobre el mismo snapshot del optimizador.
- Smart Enrichment (`smart_enrichment.py`): plan de brechas → propuesta → confirmación con `approve=true`. Exige horas explícitas.
- `evaluation_parser.py`: contrato `evaluation_proposal.v1`; no guarda nada y la persona envía `submit_body` a `POST /api/evaluations`.
- Sin proveedor o con salida inválida: 503 `PROVIDER_UNAVAILABLE` con `details.reason_code` (`LLM_UNAVAILABLE` | `LLM_PROVIDER_ERROR` | `LLM_INVALID_OUTPUT`) y `manual_edit_available=true`.
- Inyección de instrucciones: el modelo devuelve `rejected_unsafe_request` y la ruta responde 403 `PROMPT_INJECTION_BLOCKED`.
- Principio central: el LLM interpreta y propone; nunca confirma cupos ni escribe el Pasaporte solo.
- No hay regex, palabras clave ni árboles de intención que reemplacen la interpretación semántica. No los introduzcas.

**Rutas** (detalle en `docs/work/release-passport-llm/CONTRATOS.md`)
- Pasaporte: `/api/passport/me` y sus subrutas (profile, competencies, evidence, availability, revisions, opportunities, shares), `/api/passport/shared/{token}` (sin sesión, `no-store`, `noindex`) y `/api/contractors/workers/{id}/passport`.
- Agentes: `/api/agents/profile/interview[...]`, `/api/agents/filter/parse`, `/api/agents/enrichment/{plan,propose,answer}`, `/api/agents/evaluations/{parse,questions}` y `/api/skills/catalog`.

## 4. Verificación real
- Backend y optimización: 289 pruebas pasan sobre el merge. Nuevas en este trabajo: `test_llm_provider.py` (19), `test_passport_api.py` (28) y `test_agents_llm.py` (18).
- Comando, desde la raíz del repo con un venv que tenga las dependencias:
  `PYTHONPATH="optimization;app/backend" python -m pytest app/backend/tests optimization/tests -q -p no:cacheprovider`
- `tests/test_voice.py::test_live_tts_to_stt_roundtrip` falla porque exige una clave de ElevenLabs. Es ajeno a este trabajo.
- NO VERIFICADO: ninguna llamada a Mistral real. Las pruebas usan `httpx.MockTransport` y un `ScriptedLLM` (`app/backend/tests/passport_llm_helpers.py`). No afirmes que el proveedor acepta el esquema estricto hasta correr el smoke (B-138). La web tampoco se ejecutó.

## 5. Pendiente
1. Smoke real con Mistral: una llamada por agente con una clave autorizada que el usuario exporta en su propia terminal. Variables: `LLM_ENABLED=true`, `MISTRAL_API_KEY` o `LLM_API_KEY`, y opcionales `LLM_MODEL` y `LLM_BASE_URL`. Nunca pegues la clave en chat, Git ni logs. Si Mistral rechaza el esquema, ajusta `provider_schema()` en `llm_client.py`.
2. Web (Agente 4): adaptar `app/web/src/views/IntelligenceView.tsx` y crear la página de enlace compartido `/passport/s/{token}`.
3. Cambios incompatibles que la web debe asumir:
   - `available_next_days` exige `day_start_time` y `day_end_time` (422 `EXPLICIT_HOURS_REQUIRED`).
   - `answer` exige `approve=true`; una propuesta se confirma con `from_proposal=true`.
   - El contratista ya no ejecuta entrevistas de trabajadores.
   - Sin LLM la respuesta es 503, antes era 409.
   - El enlace compartido no pide sesión.
   - `confirm` solo acepta sesiones `AWAITING_CONFIRMATION`.
4. Optimizador (Agente 1): `snapshot.skills` puede duplicar `PODA` y `poda`. Además, `domain.compatibility.KNOWN_SKILLS` (6 códigos) diverge de `competency_catalog`.
5. Canal WhatsApp: el atajo "CONFIRMO PERFIL" sobre una sesión en borrador ya no confirma. `integrations/` no es de este slug.
6. Decisión abierta: guardar el hash de los tokens de enlace (mostrar el token una sola vez).
7. Promover a `main` solo mediante pull request revisado por otra persona.

## 6. Cómo trabajar
- Lee primero `AGENTS.md`, `docs/README.md` y `docs/work/release-passport-llm/{PLAN,HANDOFF,CONTRATOS}.md`. Contrasta con `git status` y `git log`.
- Antes de editar, mira el código real; no confíes solo en este resumen.
- No toques archivos fuera de tu alcance sin avisar: `engines/`, `integrations/`, `optimization/` y `app/web/` pertenecen a otros carriles.
- Cada cambio verificable va en su propio commit, junto con su documentación. Termina con una prueba real y dilo con honestidad, incluido lo que no pudiste verificar.
- Pide autorización explícita antes de cualquier merge, push, publicación, dependencia nueva o borrado.
- Si hay dos o más caminos razonables, da una recomendación y pregunta una sola decisión a la vez.
```
