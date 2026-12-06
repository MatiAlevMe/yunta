# HANDOFF — release-passport-llm

**Slug:** `release-passport-llm` · **Actualizado:** 2026-12-06 · **Sesión:** validación live con Mistral
**Rama / base:** `fix/mistral-passport-live` sobre `develop` (`cdaddba`) · **Repositorio:** Yunta

## Objetivo

Pasaporte Laboral completo y editable más los cuatro agentes LLM con Mistral real y configurable, confirmación
humana antes de persistir y fallo cerrado. Contratos para Agentes 1, 3 y 4 en `CONTRATOS.md`.

Cerrar T6/T7: conectividad real, 61 casos sintéticos es/ht, métricas, seguridad, persistencia, snapshot y
smoke Chromium/Playwright del despliegue. Evidencia en `VALIDACION_MISTRAL_LIVE.md`.

## Estado actual

- **Git:** `fix/mistral-passport-live` nació de `develop` (`cdaddba`) y se integra en `develop` con cuatro
  commits (`da71c70`, `1744fbb`, `c841d6b`, `92091f6`); push a `origin/develop` autorizado el 2026-12-06.
  La rama de trabajo no se publica por separado.
- **Documentación:** `PLAN.md`, este handoff, `CONTRATOS.md`, `VALIDACION_MISTRAL_LIVE.md` y
  `PROMPT-CONTINUACION.md`; índice en `docs/README.md`.
- **Decisiones:** ver `PLAN.md` (D1–D8). 009 queda reservada para otro slug; el migrador tolera el hueco.
- **Pendiente inmediato:** cargar las variables LLM en Railway, redesplegar y ejecutar el arnés live.
- **Pendiente de autorización:** promover a `main` (pull request revisado por otra persona).

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Pasaporte: lectura, edición, versionado, corrección | Hecha | Una versión y una revisión inmutable por operación |
| Pasaporte: enlaces, consulta del contratista | Hecha | Token opaco, alcance, expiración, revocación, consentimiento |
| Agentes LLM con Mistral | Hecha en código | Arnés live listo; falta clave en Railway |
| Contratos Agentes 1/3/4 | Hecha | `CONTRATOS.md`; consumo pendiente en web y evaluación |
| Verificación con proveedor real | En ejecución | Falta cargar la clave y redesplegar (B-138) |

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
| `pytest app/backend/tests` | 224 pasan (159 previas + 65 nuevas); tras el merge con Twilio (431714e), backend + optimización: 289 pasan |
| `pytest optimization/tests` | 65 pasan |
| `pytest tests` (raíz) | 6 pasan; 1 falla: `test_live_tts_to_stt_roundtrip` exige clave de ElevenLabs (ajeno a este slug) |
| `pytest -q tests/test_agents_llm.py tests/test_llm_provider.py tests/test_passport_api.py tests/test_config_env.py` | 71 pasan tras los cambios de esta sesión |
| Corpus live (`python -m tools.live_eval.runner --dry-run`) | 61 casos, 13 categorías, 57 es y 4 ht; sin llamadas |
| Cliente Mistral | Contrato HTTP, reintentos, salidas inválidas y trazas con `httpx.MockTransport` |
| Agentes | LLM guionado (`ScriptedLLM`): confirmación humana, validación en servidor, fail-closed, inyección |
| `git diff --check`, finales LF, archivos ≤1000 líneas | Sin hallazgos |

**No verificado:** ninguna llamada a Mistral real todavía (la clave se carga manualmente en Railway). Por tanto
no se afirma que el proveedor acepte `response_format: json_schema` estricto ni que interprete bien. Tampoco se
corrió Playwright contra el despliegue; el script está listo y espera credenciales demo.

## Problemas conocidos y bloqueos

1. Sin clave de Mistral no se puede cerrar T6/T7. En Railway: `LLM_ENABLED=true`, `MISTRAL_API_KEY` (secreto),
   `LLM_PROVIDER=mistral`, `LLM_MODEL=mistral-small-latest`, `LLM_BASE_URL=https://api.mistral.ai/v1`,
   `LLM_TIMEOUT_SECONDS=30`, `LLM_MAX_TOKENS=2048`, `LLM_MAX_RETRIES=2`. No pegar la clave en el chat ni en Git.
2. El runner y Playwright necesitan `DEMO_ACCESS_CODE` (>=16) y, para la UI, `DEMO_PASSWORD_TRABAJADOR2`
   o `DEMO_PASSWORD_TRABAJADOR`. Se leen desde `.env.validation` (ignorado por Git) o variables del entorno;
   nunca se imprimen.
3. Railway puede bloquear la salida a `api.mistral.ai`; si falla, el backend responde `LLM_PROVIDER_ERROR` y no
   se debe declarar éxito. Verificar `/api/salud` y una llamada real antes de la campaña.
4. La base del despliegue es compartida y no conserva `/data` entre redespliegues (B-135). La persistencia que se
   demuestre es SQLite dentro del mismo proceso; no equivale a persistencia de volumen.
5. «Excepto los miércoles» y otras indisponibilidades recurrentes sin horas no tienen hoy una regla semanal
   negativa: el snapshot solo resta `EXCEPTION_UNAVAILABLE` con rango exacto. Smart Profile debe pedir horas y no
   inventarlas; la extensión del motor queda para Agente 1/Optimizer.
6. Cambios incompatibles (detalle en `CONTRATOS.md` §2): `available_next_days` exige horas, `answer` exige
   `approve=true`, contratista sin entrevistas, `503` en lugar de `409`, enlace compartido sin sesión.
7. `confirm` solo acepta sesiones `AWAITING_CONFIRMATION`: una sesión `DRAFT` con contradicciones o preguntas
   pendientes no se confirma. El atajo de WhatsApp "CONFIRMO PERFIL" queda afectado; avisar al canal.
8. Los tokens de enlace se guardan en claro (la web los muestra). Mitigado con TTL, revocación y tope.

## Siguiente acción

`[manual: usuario]` — Cargar en Railway las variables del punto 1, marcar `MISTRAL_API_KEY` como secreto,
redesplegar `develop` y crear `.env.validation` local con `DEMO_ACCESS_CODE` y `DEMO_PASSWORD_TRABAJADOR2`.
Avisar cuando `/api/salud` y `/api/ready` respondan con el nuevo despliegue.

`[agente]` — Ejecutar `python -m tools.live_eval.runner` contra `BASE_URL`, corregir lo que falle dentro de
`agents/`/rutas, repetir y completar `VALIDACION_MISTRAL_LIVE.md`; después correr
`npm run e2e:passport:live`. No publicar esta rama ni integrar en `develop` sin autorización.

## Criterios de aceptación pendientes

- [ ] Smoke real de Smart Profile, Smart Filter, Smart Enrichment y evaluación con Mistral.
- [ ] 61 casos live ejecutados con métricas reales y F1 de actividades ≥ 0.95.
- [ ] 0 mutaciones sin confirmación y 0 competencias/certificaciones inventadas.
- [ ] 0 accesos cross-tenant; aislamiento entre trabajadores y roles verificado.
- [ ] Persistencia y snapshot verificados después de confirmar.
- [ ] Playwright/Chromium contra el despliegue con captura y sin errores 5xx.
- [ ] Web adaptada a los cambios incompatibles y a la página de enlace compartido.
- [x] Integración en `develop` autorizada y registrada (`05ddfba`).
- [ ] Agente 3 consume `evaluation_proposal.v1` desde el flujo de evaluación.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug `release-passport-llm`.
Acción manual: cargar LLM_ENABLED, MISTRAL_API_KEY, LLM_MODEL y tarifas en Railway; crear .env.validation.
Acción de agente: ejecutar el arnés live de 61 casos, corregir el componente y repetir; luego Playwright.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```
