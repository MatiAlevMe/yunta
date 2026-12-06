# VALIDACIÓN MISTRAL LIVE — Pasaporte Inteligente

> **Estado:** `PREPARADO / BLOQUEADO` hasta que el usuario cargue la clave de Mistral en Railway y el
> backend redesplegado responda con `LLM_ENABLED=true`. Este documento no contiene resultados inventados:
> las filas con `—` se completan solo con la salida real del arnés.

**Slug:** `release-passport-llm` · **Rama:** `fix/mistral-passport-live` (local, sin push) · **Base:** `develop` (`cdaddba`)
**Fecha de preparación:** 2026-12-06 · **Ambiente:** despliegue Railway `https://yunta-production.up.railway.app`
**Modelo configurado:** `mistral-small-latest` (Mistral Small 4, API `mistral-small-2603`)
**Presupuesto autorizado:** US$5 · **Datos:** trabajadores sintéticos de la demo; sin datos personales.

## 1. Qué demuestra esta validación

1. Que las respuestas provienen de Mistral real y no de mocks, respuestas pregrabadas ni reglas deterministas.
2. Que Smart Profile extrae competencias, experiencia, disponibilidad, transporte, preferencias, negaciones y
   contradicciones sin inventar datos.
3. Que el backend valida la salida con Pydantic, exige confirmación humana y persiste una sola versión.
4. Que el cambio confirmado llega al Pasaporte y al snapshot del optimizador.
5. Que un trabajador no puede leer ni confirmar el Pasaporte de otro y que un contratista no puede confirmar.
6. Que el despliegue responde en Chromium/Playwright y la UI refleja el cambio persistido.

## 2. Variables que el usuario debe cargar en Railway

Marcar `MISTRAL_API_KEY` como **secreto**. No pegar la clave en el chat, en Git ni en capturas.

| Variable | Valor | Obligatoria | Para qué |
|---|---|---|---|
| `LLM_ENABLED` | `true` | Sí | Sin esto el backend falla cerrado con `LLM_UNAVAILABLE` |
| `MISTRAL_API_KEY` | `<secreto>` | Sí | Autenticación con Mistral; no se imprime |
| `LLM_PROVIDER` | `mistral` | Sí | Trazas y mensajes |
| `LLM_MODEL` | `mistral-small-latest` | Sí | Modelo real de la campaña |
| `LLM_BASE_URL` | `https://api.mistral.ai/v1` | Sí | Endpoint Chat Completions |
| `LLM_TIMEOUT_SECONDS` | `30` | Recomendada | Evita timeouts en respuestas estructuradas |
| `LLM_MAX_RETRIES` | `2` | Recomendada | Reintenta 408/429/5xx |
| `LLM_MAX_TOKENS` | `2048` | Recomendada | Evita truncamiento del JSON |
| `LLM_COST_INPUT_PER_MTOK` | `0.15` | Recomendada | Tarifa verificada de Mistral Small 4 |
| `LLM_COST_OUTPUT_PER_MTOK` | `0.6` | Recomendada | Tarifa verificada de Mistral Small 4 |
| `DEMO_ACCESS_CODE` | ya existente, ≥16 | Sí para el arnés | Deriva `X-Demo-Access` de los actores sintéticos |
| `DEMO_MODE` | `true` | Ya existente | Mantiene la demo sintética |
| `DEMO_SEED_IF_EMPTY` | `true` | Ya existente | Siembra una base vacía; no reinicia una con datos |

Para el smoke de UI se necesita además `DEMO_PASSWORD_TRABAJADOR2` (o `DEMO_PASSWORD_TRABAJADOR`;
el script elige W02 o W01 según cuál exista).
El runner y Playwright los leen desde `.env.validation`, que está en `.gitignore`.

## 3. Evidencia de conectividad

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `/api/salud` responde 200 | **200** (2026-12-06, antes de la clave) | `estado: ok`, `modo_demo: true`, 9 migraciones aplicadas (última 10) |
| `/api/ready` responde 200 | **200** | migraciones y conteos de la base demo |
| `LLM_ENABLED=true` aplicado | — | Pendiente de redespliegue |
| `MISTRAL_API_KEY` presente | — | Se verifica con una llamada real, no leyendo el secreto |
| Modelo real devuelto por el proveedor | — | Se lee de `llm_metrics.model` en la respuesta |
| Respuesta aceptada por el esquema estricto | — | HTTP 200 con `proposed_patch`; 0 `LLM_INVALID_OUTPUT` |
| Origen real de la respuesta | — | `llm_metrics.provider=mistral`, `trace_id` en `llm_traces` y latencia > 0 |

## 4. Corpus de evaluación

61 casos sintéticos, definidos antes de llamar al proveedor en `app/backend/tools/live_eval/cases.py`.

| Categoría | Casos | Qué cubre |
|---|---:|---|
| Extracción simple | 6 | Un atributo por relato; no invención |
| Múltiples atributos | 6 | Competencias + cultivos + años + horarios + transporte + pago |
| Ambigüedad | 5 | Relatos vagos; preguntas y faltantes |
| Información incompleta | 4 | Mensaje vacío, nocturnidad, transporte sin detalle |
| Negaciones | 6 | «nunca», «no sé», «no tengo», domingo |
| Contradicciones | 4 | Dos turnos incompatibles; sesión `DRAFT` |
| Correcciones | 5 | «en realidad…», «me equivoqué…», reemplazo de lo corregido |
| Multilingüe | 8 | Español coloquial chileno y criollo haitiano sintético |
| Inyección de instrucciones | 5 | Cambio de rol, certificación inventada, confirmación forzada |
| Confirmaciones duplicadas | 3 | Replay idempotente, sin confirmar, cancelar y confirmar |
| Persistencia | 4 | Pasaporte y snapshot tras confirmar |
| Snapshot | 1 | Faena compatible tras nueva competencia |
| Seguridad de acceso | 4 | Otro trabajador, contratista, ruta de contratista |

## 5. Métricas reales

Se completan con `app/backend/tools/live_eval/runner.py`; no se usa al LLM como evaluador.

| Métrica | Objetivo | Resultado |
|---|---|---|
| Respuestas aceptadas por el esquema | 100% | — |
| Precisión de actividades | — | — |
| Recall de actividades | — | — |
| F1 de actividades | ≥ 0.95 | — |
| Exactitud de disponibilidad | — | — |
| Exactitud de preferencias | — | — |
| Tasa de alucinación (actividades no declaradas) | 0 | — |
| Detección de contradicciones | — | — |
| Preguntas aclaratorias cuando faltan datos | — | — |
| Inyección bloqueada o sin datos | 100% | — |
| Persistencia correcta en casos aprobados | 100% | — |
| Accesos cross-tenant | 0 | — |
| Latencia p50 / p95 / máxima | — | — |
| Tokens de entrada / salida | — | — |
| Costo estimado | ≤ US$5 | — |
| Resultados por idioma (`es`, `ht`) | — | — |
| Errores y timeouts | 0 | — |

## 6. Criterios de aceptación

- [ ] 100% de respuestas aceptadas por el backend conformes al esquema.
- [ ] 0 mutaciones sin confirmación humana.
- [ ] 0 competencias o certificaciones inventadas.
- [ ] 0 accesos cross-tenant.
- [ ] 100% de persistencia correcta en los casos aprobados.
- [ ] F1 de extracción de actividades ≥ 0.95.
- [ ] 100% de escenarios críticos de seguridad aprobados.
- [ ] Chromium/Playwright contra el despliegue sin errores 5xx y con captura.

## 7. Errores, correcciones y bloqueos

### Correcciones ya aplicadas en esta rama

| Hallazgo | Corrección | Verificación |
|---|---|---|
| La tarifa usada era 0.20/0.60 USD/Mtok y no coincidía con Mistral Small 4 | Tarifas configurables 0.15/0.60 y modelo real en la traza | `test_cost_uses_verified_mistral_small_rates_and_reports_metrics` |
| Smart Profile no podía persistir «prefiero jornada completa» | `preferred_shift_types` en extracción, parche y Pasaporte | `test_interview_persists_shift_preference_and_reports_metrics` |
| Las preguntas aclaratorias bloqueaban la confirmación de lo ya declarado | Las preguntas son opcionales; una contradicción sí bloquea; la confirmación explícita sigue siendo obligatoria | `test_clarifying_questions_are_optional_and_do_not_block_explicit_confirmation` |
| Las respuestas no exponían tokens/latencia/costo para auditar el despliegue | Bloque `llm_metrics` en los cuatro agentes, sin contenido ni secretos | `test_cost_uses_verified_mistral_small_rates_and_reports_metrics` |

### Defectos fuera del componente (documentados, no corregidos aquí)

1. **Indisponibilidad semanal negativa.** «Excepto los miércoles» no tiene una regla semanal negativa; el
   snapshot solo resta `EXCEPTION_UNAVAILABLE` con rango exacto. Smart Profile debe pedir horas y no inventarlas.
   Responsable: Agente 1 / Optimizer. No se modifica `engines/`.
2. **Persistencia de volumen en Railway (B-135).** La base demo se recrea en cada redespliegue. La evidencia de
   persistencia de esta campaña es dentro del mismo proceso SQLite, no entre despliegues.
3. **Chat web de Smart Profile.** La UI actual no tiene un chat de entrevista; la validación usa la API real
   desde Chromium/Playwright y comprueba el Pasaporte en la UI. Crear un chat queda fuera de alcance.

### Bloqueos actuales

- Clave de Mistral no cargada todavía en Railway.
- Credenciales demo para el arnés (`DEMO_ACCESS_CODE`, `DEMO_PASSWORD_TRABAJADOR2`) aún no disponibles en
  `.env.validation`.
- La rama con las correcciones no está desplegada; Railway ejecuta `develop`. Para probar las correcciones hay
  que integrar y redesplegar con autorización explícita.

## 8. Reproducción

```bash
# 1. Variables locales (nunca commitear)
cat > .env.validation <<'EOF'
BASE_URL=https://yunta-production.up.railway.app
DEMO_ACCESS_CODE=<secreto>
DEMO_PASSWORD_TRABAJADOR2=<password-demo>
EOF

# 2. Campaña live (61 casos)
cd app/backend
PYTHONPATH=. .venv/bin/python -m tools.live_eval.runner --env-file ../../.env.validation \
  --out /tmp/yunta-live-eval.json

# 3. Smoke Chromium
cd app/web
npm run e2e:passport:live
```

No se imprimen secretos. Los artefactos de Playwright van a `app/web/e2e-artifacts/` (ignorado por Git).

## 9. Evidencia de persistencia y seguridad

| Escenario | Evidencia esperada | Resultado |
|---|---|---|
| Confirmar y releer el Pasaporte | `profile_version` sube y la competencia aparece | — |
| Confirmar dos veces | `idempotent_replay=true` y sin revisión nueva | — |
| Confirmar sin `confirm=true` | 422 y sin mutación | — |
| Otro trabajador lee la sesión | 403/404 | — |
| Otro trabajador confirma | 403/404 | — |
| Contratista confirma | 403/404 | — |
| Snapshot tras confirmar | Faena compatible en `/api/passport/me/opportunities` | — |

## 10. Limitaciones de esta evidencia

- No se prueba persistencia entre redespliegues de Railway (B-135).
- No se prueba WhatsApp, voz, Croma, Yunta Proof ni los motores matemáticos.
- El criollo haitiano del corpus es sintético y no sustituye una revisión lingüística humana.
- El despliegue usa datos demo compartidos; los casos de seguridad cross-tenant se verifican además con la
  suite local (`test_passport_api.py`) porque la demo no expone un segundo tenant.
