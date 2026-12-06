# PLAN — release-passport-llm

**Slug:** `release-passport-llm` · **Actualizado:** 2026-12-06
**Repositorio:** Yunta · **Rama/base:** `fix/mistral-passport-live` sobre `develop` (`cdaddba`)

## Objetivo

Dejar completo el Pasaporte Laboral (consultar, editar, versionar, corregir, compartir y consultar con
autorización) y los agentes LLM (Smart Profile, Smart Filter, Smart Enrichment e interpretación de
evaluaciones) con Mistral configurable, salidas estructuradas estrictas, confirmación humana antes de
persistir y fallo cerrado cuando el proveedor no está disponible.

Cerrar además la verificación **real** con Mistral: conectividad, 40+ casos sintéticos, métricas de
extracción, seguridad, persistencia, integración con el snapshot del optimizador y smoke del despliegue
con Chromium/Playwright. El informe vive en [`VALIDACION_MISTRAL_LIVE.md`](VALIDACION_MISTRAL_LIVE.md).

## Alcance

**Dentro:**

- `services/passport*.py`, `services/evaluation_catalog.py`, `api/passport_routes.py`, `api/agents_routes.py`
  y `agents/`.
- Migración 010 (revisiones append-only, huellas de trazas, contadores de enlaces).
- Contratos hacia el optimizador (Agente 1), la evaluación bilateral (Agente 3) y la web (Agente 4).
- Pruebas de seguridad, tenant, titularidad, disponibilidad, expiración/revocación, salidas LLM inválidas,
  inyección de instrucciones, idempotencia y regresión.
- Validación live con Mistral real: conectividad, modelo, latencia, tokens, costo, precisión/recall/F1,
  alucinaciones, persistencia y snapshot.
- Arnés reproducible (`tools/live_eval/`) y smoke Chromium/Playwright del despliegue.

**Fuera:**

- Chats, interfaces conversacionales web y cambios de WhatsApp o voz (carril del canal).
- UI del Pasaporte (Agente 4) y cambios en `engines/`, `integrations/` o `optimization/`.
- Verificación contra Mistral real sin credenciales autorizadas. Esta rama la cubre con la clave que el
  usuario carga manualmente en Railway; sin clave el resultado es `BLOQUEADO`, nunca simulado.
- Cambios en WhatsApp, voz, Croma, Yunta Proof, motores matemáticos o `optimization/`.
- Datos reales de personas: solo sintéticos, públicos o autorizados.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Mapa: `docs/README.md`
- Contratos de este slug: `CONTRATOS.md`
- Histórico: `docs/archive/worker-intelligence-passport/`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| El Pasaporte es una proyección; la fuente son `workers`, `worker_passport_profiles`, `worker_competencies`, `worker_availability_rules` y eventos de asignación/Proof/evaluación | `services/passport.py`, `services/passport_history.py` |
| `workers.skills_declared` es solo una caché derivada para el optimizador | `passport_edit.sync_skills_cache` |
| El optimizador lee el Pasaporte por `build_snapshot` | `engines/snapshot_builder.py` |
| `write_tx` no anida; las operaciones compuestas usan `passport_edit.tx` | `services/passport_edit.py` |
| La numeración de migraciones admite huecos; 009 queda reservada para otro slug | `persistence/migrator.py`, `test_migrations.py` |
| Las respuestas del LLM se validan con `LLMStrictModel` (`extra="forbid"`) y esquema JSON estricto autocontenido | `agents/llm_client.py` |

## Decisiones cerradas

1. El LLM interpreta y propone; nunca confirma cupos ni escribe el Pasaporte. Persistir exige confirmación
   humana autenticada del dueño (o de quien la ruta autoriza).
2. Sin proveedor o ante salida inválida: `503 PROVIDER_UNAVAILABLE` con `manual_edit_available=true`. No hay
   regex, palabras clave ni árboles de intención que reemplacen la interpretación semántica.
3. Cada edición = una versión + una revisión inmutable + sincronización de la caché de habilidades.
4. Un parche propuesto por el LLM no borra datos ya declarados (merge); la edición manual reemplaza.
5. El enlace compartido es público de solo lectura con token opaco (192 bits), alcance, expiración y
   revocación; token desconocido y revocado responden igual.
6. Un contratista consulta a un trabajador solo con consentimiento de contacto o historial con él.
7. La disponibilidad se deriva; `UNKNOWN` no es disponible. Las ventanas de enriquecimiento exigen horas
   explícitas en `America/Santiago`.
8. Las trazas guardan huellas SHA-256, nunca el contenido del relato ni de la respuesta.

## Decisiones abiertas

- Hash de los tokens de enlace en reposo: hoy se guardan en claro porque la web los muestra; cambiar exige
  un esquema "mostrar una vez" acordado con Agente 4.
- Si `share_page_path` (`/passport/s/{token}`) lo sirve la SPA o una página renderizada en el backend.

## Tareas

### T1 · Auditoría del Pasaporte y de los agentes — hecha
- **Criterio:** hallazgos listados con evidencia; sin cambios sin diagnóstico.

### T2 · Núcleo editable y versionado — hecha
- **Qué:** `passport_edit`, `passport_history`, `passport_share`, migración 010, fachada en `passport.py`.
- **Verificación:** `test_passport_api.py` (28 pruebas) y `test_migrations.py`.

### T3 · Rutas del Pasaporte — hecha
- **Qué:** edición con `expected_profile_version`, revisiones, evidencia, revisión autorizada, oportunidades,
  enlaces navegables y consulta autorizada del contratista; DTO en OpenAPI.

### T4 · Cliente Mistral y agentes — hecha
- **Qué:** `llm_client` estricto con reintentos y trazas; los cuatro agentes con confirmación humana y
  validación en servidor; contrato `evaluation_proposal.v1`.
- **Verificación:** `test_llm_provider.py` (19) y `test_agents_llm.py` (18) con transporte simulado y LLM guionado.

### T5 · Integración — hecha en el repositorio, pendiente de consumo
- **Qué:** `CONTRATOS.md` para Agentes 1, 3 y 4. El Pasaporte ya alimenta el snapshot del optimizador.
- **Pendiente:** que Agente 4 adapte la web a los cambios incompatibles y que Agente 3 consuma el contrato.

### T6 · Verificación en vivo con Mistral — en ejecución
- **Qué:** una consulta real por agente con clave autorizada (variables `MISTRAL_API_KEY`/`LLM_*`), sin
  secretos en Git ni en logs. `python -m yunta.agents.live_smoke` (desde `app/backend`) ejecuta un caso por
  contrato con datos sintéticos, base en memoria y salida sin contenido.
- **Criterio:** respuesta aceptada por el esquema estricto y trazas con huellas; si el proveedor rechaza el
  esquema (`strict`), ajustar `provider_schema()`.
- **Estado:** credenciales pendientes de configurar en Railway por el usuario. La rama incluye
  instrucciones y smoke.

### T7 · Validación integral live del Pasaporte Inteligente — hecha
- **Qué:** conectividad, modelo real, corpus de 61 casos sintéticos (es/ht), métricas, seguridad,
  persistencia, snapshot y Playwright del despliegue.
- **Cómo:** `app/backend/tools/live_eval/` (runner + casos) contra `BASE_URL` con `DEMO_ACCESS_CODE`;
  `npm run e2e:passport:live` para Chromium. Resultados en `VALIDACION_MISTRAL_LIVE.md`.
- **Resultado:** 61/61 casos, F1 1.00, 0 alucinaciones, 0 accesos indebidos, persistencia 100%,
  Playwright 9/9; costo medido US$0.28. Verificación en Railway `088a27e` con 11 migraciones.
- **Criterio:** 100% de respuestas aceptadas por el esquema; 0 mutaciones sin confirmación; 0
  competencias/certificaciones inventadas; 0 accesos cross-tenant; 100% de persistencia aprobada;
  F1 de actividades ≥ 0.95; 100% de escenarios críticos de seguridad.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El esquema `json_schema` estricto no se probó contra Mistral real | Un agente falla cerrado en producción | T6 antes de la demo; el fallo es explícito y la edición manual sigue disponible |
| Tokens de enlace en claro en la base | Fuga de base = enlaces vigentes | TTL máximo 720 h, revocación, tope de 10 activos, `no-store`; decisión abierta |
| Cambios incompatibles de `answer`/`confirm` rompen la web | Botón demo de enriquecimiento falla | Documentado en `CONTRATOS.md`; Agente 4 lo adapta |
| `KNOWN_SKILLS` diverge de `competency_catalog` | Compatibilidad distinta en rutas viejas | Smart Filter y oportunidades usan el snapshot; avisar a Agente 1 |
| La demo mezcla habilidades heredadas en mayúsculas y catálogo en minúsculas | Duplicados cosméticos en el snapshot | Deduplicar en `snapshot_builder` (Agente 1) |
| Railway no permite salida a `api.mistral.ai` o la clave no se aplica | T6/T7 fallan cerrado | Smoke de `/api/salud` y una llamada real; reportar `LLM_PROVIDER_ERROR` sin inventar |
| La base del despliegue es compartida y no persiste entre redespliegues | Evidencia de persistencia engañosa | Usar datos sintéticos; distinguir persistencia SQLite de persistencia de volumen (B-135) |
| El modelo no acepta `json_schema` estricto o devuelve truncado | 0% de respuestas válidas | Probar `provider_schema()` y `max_tokens`; fallar cerrado y corregir el cliente |

## Registro

- 2026-12-06: núcleo, rutas, agentes y pruebas integrados en la rama local; sin merge ni push.
- 2026-12-06: abierta `fix/mistral-passport-live` sobre `develop` (`cdaddba`) para T6/T7; arnés live,
  corrección de tarifas y preferencias de jornada; falta cargar la clave en Railway y ejecutar.
- 2026-12-06: T6/T7 cerradas; 61/61 casos, F1 1.00, Playwright 9/9 y US$0.28 medidos. Slug cerrado y
  archivado; la deuda de web/contratos, Agente 3 y disponibilidad semanal negativa pasa a `BACKLOG.md`.
