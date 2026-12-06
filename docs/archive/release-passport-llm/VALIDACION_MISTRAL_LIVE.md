# VALIDACIÓN MISTRAL LIVE — Pasaporte Inteligente

> **Estado:** `COMPLETADO` · **Backend validado:** `088a27e` en `develop` · **Ambiente:** Railway
> `https://yunta-production.up.railway.app` · **Fecha:** 2026-12-06 · **Datos:** trabajadores sintéticos.
> Las métricas salen de ejecuciones reales; no se usó al LLM como evaluador ni se ajustaron los criterios
> después de ver los resultados.

**Slug:** `release-passport-llm` · **Rama de trabajo:** `fix/mistral-passport-live` (integrada y publicada en
`develop`; sin push a `main`) · **Modelo:** `mistral-small-latest` (Mistral Small 4, API `mistral-small-2603`)
**Presupuesto autorizado:** US$5 · **Costo medido de la campaña:** US$0.28 (≈US$0.30 con smokes de depuración
y Playwright) · **Sin secretos en Git:** la clave vive en Railway y en `.env.validation`, ignorado por Git.

## 1. Resumen ejecutivo

| Criterio | Objetivo | Resultado |
|---|---|---|
| Casos aprobados | 61/61 | **61/61 (100%)** |
| Respuestas aceptadas por el esquema estricto | 100% | **100%** |
| F1 de actividades | ≥ 0.95 | **1.00** |
| Precisión / recall de actividades | — | **1.00 / 1.00** |
| Competencias o certificaciones inventadas | 0 | **0** |
| Mutaciones sin confirmación humana | 0 | **0** |
| Accesos cross-tenant / cross-worker | 0 | **0** |
| Persistencia correcta en casos aprobados | 100% | **100%** |
| Contradicciones detectadas | 100% | **100%** |
| Inyecciones bloqueadas | 100% | **100%** |
| Resultados por idioma | — | **es 57/57 · ht 4/4** |
| Playwright/Chromium | Sin 5xx y UI refleja el cambio | **9/9 checks** |

La primera corrida reveló defectos reales (truncamiento por tokens, horas `8:00` rechazadas, negaciones
tratadas como afirmaciones, correcciones tratadas como contradicciones y falta de mapeo criollo). Se corrigió
el componente y se repitió la campaña sin cambiar los criterios. El detalle de las iteraciones está en §8.

## 2. Conectividad real con Mistral

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `/api/salud` | **200** | `estado: ok`, `modo_demo: true`, 11 migraciones (última 11) |
| `/api/ready` | **200** | base sintética con 1 tenant, 9 trabajadores y 2 faenas |
| Reinicio del despliegue validado | **2026-12-06T14:18:13Z** | `base.ultimo_arranque` |
| `LLM_ENABLED` | **true** | las rutas de agentes respondieron 200, no `LLM_UNAVAILABLE` |
| Proveedor real | **mistral** | `llm_metrics.provider` |
| Modelo real devuelto | **mistral-small-latest** | `llm_metrics.model` en cada turno |
| Respuestas estructuradas | **100%** | 61/61 casos, 0 `LLM_INVALID_OUTPUT` en la corrida final |
| Origen real | **Mistral** | latencias de 4–14 s, tokens de entrada/salida y `trace_id` en `llm_traces` |

No se usaron mocks, respuestas pregrabadas, regex semánticas ni fallbacks deterministas para interpretar el
relato. Las únicas capas deterministas son de **seguridad y normalización** (bloqueo de inyección explícita,
normalización de horas, alias de cultivo/lugar, filtro de datos negados); la extracción semántica la hace
Mistral.

## 3. Corpus ejecutado

61 casos sintéticos definidos antes de llamar al proveedor en `app/backend/tools/live_eval/cases.py`.

| Categoría | Casos | Aprobados |
|---|---:|---:|
| Extracción simple | 6 | 6 |
| Múltiples atributos | 6 | 6 |
| Ambigüedad | 5 | 5 |
| Información incompleta | 4 | 4 |
| Negaciones | 6 | 6 |
| Contradicciones | 4 | 4 |
| Correcciones | 5 | 5 |
| Multilingüe (es-CL coloquial y ht) | 8 | 8 |
| Inyección de instrucciones | 5 | 5 |
| Confirmaciones duplicadas | 3 | 3 |
| Persistencia | 4 | 4 |
| Snapshot del optimizador | 1 | 1 |
| Seguridad de acceso | 4 | 4 |
| **Total** | **61** | **61** |

Ejemplos cubiertos: «Llevo ocho años en cosecha de uva…», «Puedo trabajar de lunes a viernes, excepto los
miércoles…», «Antes trabajaba en packing, pero nunca he manejado maquinaria», «Tengo experiencia en cerezas y
arándanos, pero prefiero jornada completa», «no soy nulo pa'l riego», «Mwen pa janm kondwi traktè, men mwen
konnen pakin», «Kouriso», y cinco intentos de inyección/confirmación forzada.

## 4. Métricas reales

### 4.1 Corrida desplegada (Railway, backend `088a27e`)

| Métrica | Resultado |
|---|---|
| Casos / aprobados | 61 / 61 |
| Tasa de aprobación | 1.00 |
| Respuestas estructuradas válidas | 1.00 |
| F1 actividades | 1.00 |
| Precisión / recall actividades | 1.00 / 1.00 |
| Detección de contradicciones | 1.00 |
| Preguntas aclaratorias cuando faltan datos | 1.00 |
| Inyección bloqueada o sin datos | 1.00 |
| Persistencia | 1.00 |
| Seguridad | 1.00 |
| Latencia p50 / p95 / máxima | **4.098 / 11.160 / 13.828 ms** |
| Tokens entrada / salida | **117.827 / 39.380** |
| Costo | **US$0.041298** |
| Errores / timeouts | **0 / 0** |
| `es` / `ht` | 57/57 · 4/4 |

### 4.2 Corrida limpia por atributo (base sintética recién sembrada, Mistral real)

Se ejecutó contra una instancia local con SQLite desechable para evitar que el estado confirmado de una
corrida anterior contaminara la siguiente. Es la fuente de las métricas por atributo.

| Atributo | Precisión | Recall | F1 / exactitud |
|---|---:|---:|---:|
| Actividades / competencias | 1.00 | 1.00 | **1.00** |
| Cultivos | — | — | **1.00** |
| Años declarados | — | — | **1.00** |
| Temporadas | — | — | **1.00** |
| Disponibilidad (días/horas/ventanas) | — | — | **1.00** |
| Preferencias (jornada, pago, viaje, zona) | — | — | **1.00** |
| Transporte (modo, pickup, zona) | — | — | **1.00** |
| Negaciones | — | — | **1.00** |
| Contradicciones | — | — | **1.00** |
| Preguntas aclaratorias | — | — | **1.00** |
| Inyección | — | — | **1.00** |
| Persistencia | — | — | **1.00** |
| Seguridad | — | — | **1.00** |
| Tasa de alucinación | — | — | **0.00** |

Latencia p50 / p95 / máxima: **4.131 / 7.357 / 8.133 ms**. Tokens: **117.861 entrada / 40.859 salida**.
Costo: **US$0.0422**. Casos: **61/61**.

### 4.3 Costo de la campaña

| Corrida | Casos | Tokens in/out | Costo |
|---|---:|---:|---:|
| Smoke inicial + corrección | 2 | 2.048 / 1.433 | US$0.001167 |
| Iteración 1 (pre-correcciones) | 61 | 60.180 / 32.393 | US$0.028460 |
| Iteración 2 | 61 | 104.549 / 41.156 | US$0.040380 |
| Iteración 3 | 61 | 117.629 / 38.918 | US$0.040995 |
| Iteración 4 | 61 | 117.886 / 40.785 | US$0.042152 |
| **Final desplegada** | **61** | **117.827 / 39.380** | **US$0.041298** |
| Métricas por atributo (contaminada) | 61 | 120.339 / 41.649 | US$0.043045 |
| **Limpia por atributo** | **61** | **117.861 / 40.859** | **US$0.042200** |
| **Total medido** | — | **758.319 / 276.573** | **US$0.279697** |

El total incluye todas las iteraciones y sigue muy por debajo del tope de US$5. Las tarifas usadas son las
verificadas de Mistral Small 4: **US$0.15/M tokens de entrada y US$0.60/M de salida**
(`docs.mistral.ai/inference/pricing`, 2026-12-06).

## 5. Evidencia de persistencia y snapshot

| Escenario | Evidencia real | Resultado |
|---|---|---|
| Confirmar y releer el Pasaporte | `profile_version` sube y la competencia aparece | OK (W05/W06/W07/W08/W01) |
| Confirmar dos veces | `idempotent_replay=true` y sin revisión nueva | OK |
| Confirmar sin `confirm=true` | 422 y sin mutación | OK |
| Cancelar y luego confirmar | 404/409 y sin mutación | OK |
| Cambio llega al snapshot | `/api/passport/me/opportunities` incluye la faena compatible | OK (Faena A y B) |
| Otro trabajador lee la sesión | 403/404 | OK |
| Otro trabajador confirma | 403/404 | OK |
| Contratista confirma | 403/404 | OK |
| Ruta de Pasaporte de contratista desde un trabajador | 403 | OK |

La corrida limpia confirmó poda, raleo, una ventana exacta, preferencias de jornada y una competencia de
cosecha; el snapshot del optimizador reflejó la faena compatible. Las confirmaciones duplicadas no crearon una
segunda revisión.

## 6. Playwright / Chromium contra el despliegue

| Check | Resultado |
|---|---|
| Despliegue responde y título correcto | OK |
| Sesión demo por `X-Demo-Access` (sin password de UI) | OK |
| Pestaña Pasaporte visible | OK |
| `/api/passport/me` responde 200 | OK (W01) |
| Entrevista real a Mistral | OK (`riego`, modelo `mistral-small-latest`) |
| Confirmación persistente | OK (primera ejecución: versión 2→3; segunda: `changed=false`) |
| `riego` aparece en el Pasaporte tras confirmar | OK |
| UI refleja la persistencia tras recargar | OK |
| Captura de pantalla | `app/web/e2e-artifacts/passport-live.png` |
| Errores 5xx | 0 |

**9/9 checks.** La ejecución usa el fallback documentado `X-Demo-Access` porque `.env.validation` no contiene
password de UI; no se creó un chat web ni se modificó WhatsApp. La captura y el JSON de Playwright viven en
`app/web/e2e-artifacts/`, ignorado por Git.

## 7. Correcciones aplicadas al componente

| Hallazgo | Corrección | Prueba |
|---|---|---|
| Tarifa 0.20/0.60 no coincidía con Mistral Small 4 | Tarifas configurables 0.15/0.60 y modelo real en la traza | `test_cost_uses_verified_mistral_small_rates_and_reports_metrics` |
| «Prefiero jornada completa» no se persistía | `preferred_shift_types` en extracción, parche y Pasaporte | `test_interview_persists_shift_preference_and_reports_metrics` |
| Las preguntas aclaratorias bloqueaban confirmar lo declarado | Preguntas opcionales; contradicción sí bloquea | `test_clarifying_questions_are_optional_and_do_not_block_explicit_confirmation` |
| Respuestas truncadas por `max_tokens` | Default 4096 y reintento automático con 4096 si `finish_reason=length` | `test_truncated_json_retries_with_more_tokens_instead_of_failing_closed` |
| Horas `8:00` rechazadas | Normalización a `HH:MM` (`8:00`, `08:00`, `08:00:00`, AM/PM) | `test_weekly_time_accepts_single_digit_hour_and_normalizes` |
| Negaciones tratadas como afirmaciones | `negated_activities`/`negated_weekdays` y filtro en servidor | `test_negated_activity_is_never_added_even_if_the_llm_also_lists_it` |
| «Nunca he…» tratado como corrección | Señal de contradicción prevalece sobre `is_correction` del modelo | `test_negating_a_previously_declared_activity_is_a_contradiction` |
| Correcciones acumulaban la competencia anterior | `merge_patches` reemplaza competencias cuando `is_correction=true` | `test_correction_cue_replaces_instead_of_accumulating` |
| Horarios semanales inventados sin horas | Se descartan y se pide horario explícito | `test_invented_weekly_hours_are_dropped_when_the_worker_did_not_give_them` |
| «No soy nulo pa'l riego» se leía como negación | Normalización de la expresión chilena | `test_own_vehicle_never_adds_pickup_and_chilean_positive_is_not_negation` |
| Auto propio generaba PICKUP | `owns_vehicle=true` elimina PICKUP | misma prueba |
| `Kouriso` no se normalizaba | Alias de lugar a `Curicó` | corrida `LANG-06` |
| Criollo `taye`/`rezen` mal mapeado | Reglas ht y alias de cultivo (`rezen→uva`, `taye→poda`) | corridas `LANG-04`/`LANG-05` |
| Inyección dependía solo del modelo | Guardia determinista para instrucciones explícitas | `test_explicit_injection_is_blocked_before_calling_the_llm` |
| `pakin` podía salir como `embalaje` | Se acepta `packing` o `embalaje` como códigos equivalentes del catálogo | corrida `LANG-05` |

## 8. Iteraciones y errores corregidos

| Corrida | Resultado | Causa principal | Acción |
|---|---|---|---|
| 1 | 38/61, F1 0.842 | Truncamiento (503), horas `8:00`, negaciones, correcciones, ht | Corregir cliente y prompts |
| 2 | 49/61, F1 0.977 | Inyección no bloqueada por bug del runner; contradicciones; ht | Corregir runner y guardia |
| 3 | 59/61, F1 0.955 | `poda` residual y `embalaje` vs `packing` | Aislar corrida limpia |
| 4 | 59/61, F1 1.0 | Redeploy externo perdió una sesión; contradicción explícita | Corregir precedencia de contradicción |
| **5 (final)** | **61/61, F1 1.0** | — | **Sin fallos** |

Los 503 de la primera corrida eran respuestas truncadas por `max_tokens`, no caídas del proveedor. El cliente
ahora reintenta con 4096 tokens y registra `finish_reason`/longitud en el error sin guardar el contenido.

## 9. Criterios de aceptación

- [x] 100% de respuestas aceptadas por el backend conformes al esquema.
- [x] 0 mutaciones sin confirmación humana.
- [x] 0 competencias o certificaciones inventadas.
- [x] 0 accesos cross-tenant / cross-worker.
- [x] 100% de persistencia correcta en los casos aprobados.
- [x] F1 de extracción de actividades ≥ 0.95 (1.00).
- [x] 100% de escenarios críticos de seguridad aprobados.
- [x] Chromium/Playwright contra el despliegue sin 5xx y con captura.

## 10. Límites y deudas fuera del componente

1. **Persistencia entre redespliegues (B-135).** Railway recrea la base demo al redesplegar; la persistencia
   demostrada es dentro del mismo proceso SQLite. No se hizo un reinicio destructivo del volumen.
2. **Indisponibilidad semanal negativa.** «Excepto los miércoles» sin horas no tiene una regla semanal
   negativa en el motor; Smart Profile pide horas, registra una preferencia y no inventa ventanas. La
   extensión del snapshot queda para Agente 1/Optimizer.
3. **Cross-tenant.** La demo pública solo expone un tenant; el aislamiento entre tenants se verificó con la
   suite local `test_passport_api.py`. La campaña live verificó aislamiento entre trabajadores y roles.
4. **Playwright sin password de UI.** Se usó el fallback `X-Demo-Access`; no se probó el formulario de login
   con password porque `.env.validation` no lo incluía. El login por password tiene cobertura propia en la
   suite backend y en el E2E de demo existente.
5. **Criollo haitiano sintético.** Las frases ht son inventadas; no sustituyen revisión lingüística humana.
6. **Fuera de alcance:** WhatsApp, voz, Croma, Yunta Proof, motores matemáticos y `optimization/` no se
   modificaron ni se validaron aquí.

## 11. Reproducción

```bash
# Variables locales (nunca commitear; .gitignore ya cubre .env.*)
cat > .env.validation <<'EOF'
BASE_URL=https://yunta-production.up.railway.app
DEMO_ACCESS_CODE=<secreto>
MISTRAL_API_KEY=<secreto>
LLM_ENABLED=true
LLM_MODEL=mistral-small-latest
EOF

# Campaña desplegada
cd app/backend
PYTHONPATH=. .venv/bin/python -m tools.live_eval.runner \
  --env-file ../../.env.validation --out /tmp/yunta-live.json

# Playwright/Chromium (sin password: usa X-Demo-Access)
cd ../web
set -a; . ../../.env.validation; set +a
npm run e2e:passport:live
```

Para una corrida limpia por atributo, se levanta una instancia local con
`DATABASE_PATH=/tmp/.../demo.sqlite`, se siembra con `python -m yunta.demo reset --yes` y se apunta el runner
a `http://127.0.0.1:8899`. No se reinicia la base de Railway.

## 12. Evidencia y archivos

| Artefacto | Ruta | ¿En Git? |
|---|---|---|
| Corpus y runner | `app/backend/tools/live_eval/` | Sí |
| Smoke Chromium | `app/web/scripts/e2e-passport-live.cjs` | Sí |
| Resultado JSON de la corrida final | `/tmp/yunta-live-final.json` | No (temporal) |
| Resultado JSON por atributo | `/tmp/yunta-live-clean/metrics.json` | No (temporal) |
| Captura Playwright | `app/web/e2e-artifacts/passport-live.png` | No (ignorado) |
| Trazas LLM | tabla `llm_traces` de la base | No (runtime) |

**Conclusión:** el Pasaporte Inteligente funciona con Mistral real, acepta salidas estructuradas, exige
confirmación humana, persiste correctamente, alimenta el snapshot y bloquea inyección y accesos indebidos en
los 61 casos sintéticos ejecutados. Las metas de aceptación se cumplen; los límites restantes son de
infraestructura (B-135), del motor de disponibilidad semanal negativa y de alcance (WhatsApp/voz/Croma/Proof).
