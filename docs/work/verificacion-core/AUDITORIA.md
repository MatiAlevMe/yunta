# AUDITORÍA — verificacion-core

> Informe de la auditoría cruzada código ↔ documentación del 2026-12-06. Solo lectura sobre `develop`
> `48f05e6`. Sin secretos, teléfonos, audios ni bases de datos. El estado de cada hallazgo se actualiza
> en `HANDOFF.md`.

## Método

Cuatro revisiones independientes, en paralelo, cada una con la instrucción de citar `archivo:línea` en
ambos lados de cada discrepancia y de marcar «no verificado» lo que no se hubiera comprobado:

| Frente | Documentos contrastados |
|---|---|
| Dominio de cupos | ADR 0002/0003, plan del MVP, `backend/INTEGRACION_BACKEND.md`, `features/06`, `features/07` |
| API y seguridad | `guides/verificacion-api.md`, `guides/integracion-backend.md`, ADR 0006/0007 |
| Configuración y despliegue | `.env.example`, `Dockerfile`, `app/backend/README.md`, ADR 0003/0007, handoffs |
| Frontend y guion | `DEMO-90S.md`, `app/web/src/**`, rutas y esquemas del backend |

Severidad: **A** contradice un ADR o una afirmación documentada como verificada, o es un defecto de
seguridad/privacidad; **B** documento o contrato desactualizado; **C** detalle menor.

## Resumen

| Frente | A | B | C | Corregidos aquí |
|---|---:|---:|---:|---|
| Dominio de cupos | 3 | 12 | 11 | 2 |
| API y seguridad | 6 | 14 | 12 | 4 |
| Configuración y despliegue | 3 | 7 | 3 | 0 |
| Frontend y guion | 1 | 11 | 11 | 1 |

La documentación no estaba «desactualizada»: describía en varios puntos un sistema distinto del que
existe. Los hallazgos corregidos tienen prueba que falla con el código anterior.

## Corregidos en esta sesión

### A-01 · Un trabajador veía las asignaciones de los demás

- **Documento:** `backend/INTEGRACION_BACKEND.md` («Worker solo sus datos»).
- **Código anterior:** `/api/demo/faenas` y `/api/demo/faenas/{id}` devolvían `assignments` y `waitlist`
  completos a cualquier rol; solo `/api/demo/workers/{id}/assignments` filtraba.
- **Corrección:** `faena_detail(..., worker_view=...)` acota asignaciones e inscripciones al trabajador
  de la sesión y conserva los agregados de la faena (cupos, confirmados, espera).
- **Prueba:** `app/backend/tests/test_scoping_ownership.py::test_trabajador_solo_ve_sus_asignaciones_en_faenas`.

### A-02 · Proof y evaluaciones sin comprobar propiedad

- **Documento:** ADR 0006 D16 (el actor sale de la sesión) y contrato de Confianza.
- **Código anterior:** un `WORKER` podía registrar eventos, leer el resumen y evaluar la asignación de
  otra persona con solo conocer el identificador.
- **Corrección:** `_require_assignment_access` valida tenant y, para `WORKER`, la propiedad de la
  asignación; para `CONTRACTOR`, que la faena sea suya. Se aplica a Proof (evento, corrección, resumen y
  eventos) y a evaluaciones.
- **Pruebas:** `test_trabajador_no_lee_proof_de_otra_persona`,
  `test_trabajador_no_evalua_asignacion_ajena`.

### A-03 · El ACK «bilateral» se podía firmar desde una sola sesión

- **Documento:** la vista se titula «Confianza bilateral» y muestra `VERIFIED_BILATERAL`.
- **Código anterior:** el actor se derivaba del rol, pero cualquier rol podía enviar `WORKER_ACK`; un
  contratista podía completar ambos ACK.
- **Corrección:** `WORKER_ACK` exige sesión de trabajador; `CONTRACTOR_ACK` rechaza sesiones de
  trabajador.
- **Prueba:** `test_ack_de_trabajador_exige_sesion_de_trabajador`.

### A-04 · El código demo autenticaba fuera de modo demo

- **Documento:** ADR 0006 D5 (`X-Demo-Access` solo con `DEMO_MODE=true`).
- **Código anterior:** el encabezado se aceptaba sin consultar la bandera.
- **Corrección:** `get_session` rechaza el encabezado con `403` cuando `DEMO_MODE=false`.
- **Prueba:** `test_codigo_de_acceso_demo_no_autentica_fuera_de_modo_demo`.

### A-05 · `LLM_ENABLED` anunciaba una capacidad inexistente — resuelto por el equipo

- **Documento:** ADR 0007 asigna la bandera a Smart Profile/Filter/Enrichment.
- **Código en `48f05e6`:** no existía cliente LLM. Con la bandera activa, la API respondía
  `extraction_mode: "llm_assisted"` usando expresiones regulares.
- **Corrección temporal:** la extracción se informaba como determinista y se advertía si la bandera
  estaba activa.
- **Estado tras integrar `develop` (2026-12-06):** el equipo implementó el extractor LLM real
  (`06dbcaa`, proveedor Mistral) y la API informa `llm:<provider>:<model>` con `prompt_version` y
  `trace_id`. La corrección temporal se descartó en el merge: el hallazgo valía para el estado auditado,
  no para el actual.

### A-06 · Una oferta de recuperación vencida sacaba a la persona de la espera

- **Documento:** ADR 0003 D3 («expirar no saca a la persona de la lista de espera»).
- **Código anterior:** la fila pasaba a `OFRECIDA` y nada la devolvía; además, si la oferta vencía por
  una aceptación tardía o se bloqueaba por doble compromiso, la vacante quedaba `OFFERED` y no avanzaba.
- **Corrección:** `release_recovery_state()` centraliza la liberación: vacante a `OPEN`, intento con su
  desenlace y espera a `EN_ESPERA` (o `RETIRADA` si la persona declina). Se invoca al vencer por TTL, al
  vencer en una aceptación, al bloquear y al declinar.
- **Prueba:** `test_recuperacion_vencida_conserva_la_espera_y_no_cierra_la_vacante`.

## Abiertos de severidad A

### P-01 · La recuperación no usa el segundo nivel de candidatos

- **Documento:** ADR 0003 («luego los compatibles sin respuesta»).
- **Código:** `recovery()` solo considera filas de `waitlist` en `EN_ESPERA`; un compatible sin
  respuesta nunca recibe la vacante y el resultado es `NO_ELIGIBLE_CANDIDATE`.
- **Por qué no se corrigió aquí:** el `Snapshot` del motor no transporta habilidades ni disponibilidad.
  Pasar todos los candidatos haría ofertas a personas incompatibles. La corrección exige construir primero
  el conjunto elegible con `yunta.domain.compatibility.evaluate` y el filtro de disponibilidad, y recién
  entonces ordenar espera → sin respuesta. Es una decisión de producto y de contrato del snapshot, no un
  cambio de una línea.
- **Registro:** `BACKLOG.md` B-130.

### P-02 · La voz está activa en el despliegue contra el ADR 0003 D23 — aceptado

- **Documento:** D23 exige `VOICE_ENABLED=false` hasta aprobar T-01 a T-06 y el canal real.
- **Observado:** `/api/salud` responde `configured_not_probed`, motivo que solo emite el adaptador de
  ElevenLabs cuando la bandera está activa y hay clave. El `Dockerfile` la fija en `false`, así que una
  variable de servicio la sobrescribe.
- **Resolución 2026-12-06:** el equipo decide mantenerla activa y registrar la excepción en
  [`ADR 0008`](../../decisions/0008-voz-habilitada-en-demo.md). Se conservan el eco escrito, la ausencia
  de rutas HTTP de voz y la retención cero. El P0 no afirma cumplir D23.

### P-03 · Los códigos demo legacy no se pueden revocar de forma duradera

- **Documento:** ADR 0006 D1 describe sesiones revocables.
- **Código:** `ensure_demo_sessions` reactiva las sesiones legacy en cada arranque
  (`ON CONFLICT ... revoked_at = NULL`), y su `id` es el código en claro.
- **Estado:** abierto. Con `DEMO_MODE` y el secreto, el código vuelve a valer tras cada reinicio.

## Documentación desactualizada

### `ROADMAP.md`

- Afirmaba que faltaban persistencia, captura offline, pruebas de extremo a extremo e integración de
  motores, todo presente en `develop`.
- **Corregido:** se retiraron las afirmaciones de progreso; queda como fases y criterios. Se agregó la
  regla de que cerrar una fase sin su criterio exige ADR.

### `HANDOFF.md` de `mvp-cuadrillas`

- Nombraba una rama inexistente en el remoto y otra ya inexistente.
- Daba `/api/ready` y `/api/session` por ausentes.
- Decía que el motor no estaba integrado al Core.
- Registraba 4 y 6 migraciones; hay 7.
- **Corregido** con evidencia del código y del despliegue.

### `backend/INTEGRACION_BACKEND.md`

Pendiente. Discrepancias detectadas:

- Estados de vacante: el documento usa `OFFERING`/`RECOVERED`; el Core usa `OFFERED`/`FILLED`.
- Rutas declaradas que no existen: `POST/DELETE /session`, `POST /faenas/{id}/close|/cancel`.
- Ejemplos de creación y aceptación que devolverían `422` (`label`, `pickup_option_ids`,
  `offer_id`, `explicit_response_ref`).
- Banderas apagadas: el contrato pide `503 FEATURE_DISABLED`; el código responde `403` y cita ADR 0006
  en lugar del 0007.
- `future_functions` lista funciones que ya están montadas.
- Comando de reset `--confirm-demo`; el real es `--yes`.
- Variables de bandera que el código no lee (`SMART_*`, `PROOF_ENABLED`, `EVALUATIONS_ENABLED`,
  `EXPORT_ENABLED`, `FIRECRAWL_ENABLED`).
- Tablas de referencia que no existen en ninguna migración.

### `app/backend/README.md`, `.env.example` y `.gitignore` — corregido

- La tabla documentaba 33 variables; el código lee más de 60. **Corregido:** se agregaron las banderas
  del ADR 0007, `CROMA_*`, `JOBS_POLL_SECONDS`, `SIMULATION_ARTIFACTS_DIR`, `EGRESS_TIMEOUT_S`,
  `WHATSAPP_GRAPH_VERSION`, `WHATSAPP_WORKER_DEFAULT_LANGUAGE`, `ELEVENLABS_*` y `VOICE_AUDIO_*`.
- `.env.example` omite `EGRESS_TIMEOUT_S`, los alias `INKLING_*`/`OPENAI_API_KEY` y las rutas de audio.
  **Corregido.**
- La sección de ejecución local usaba una ruta personal de Windows y un archivo de pruebas inexistente
  en esa ruta. **Corregido:** un único comando desde la raíz y la advertencia de que
  `app/backend/.venv` no sirve para la suite completa.
- `.gitignore` no cubría audios fuera de `static/audio/`, `*.sqlite3`, artefactos de navegador ni claves.
  **Corregido.**

### Otros

- `BACKLOG.md` B-115 y `app/web/README.md` hablan de 4 vistas; hay 7.
- `app/web/src/components/DemoAccessPanel.tsx` no se usa y describe un acceso retirado.
- `app/backend/yunta/demo/smoke.py` considera sano cualquier esquema con 4 o más migraciones.
- `guides/verificacion-api.md` sigue declarada «propuesto y no ejecutado»; no hay corrida registrada.

## Hallazgos de privacidad fuera del código

- El historial de Git contiene 54 commits con correo `gmail.com` y 5 identidades de autor. La regla pide
  correo noreply. No se reescribió historial: requiere autorización y backup.
- Los nombres de pila del equipo aparecen en ADR y documentos de trabajo; `README.md` exige autorización
  individual para publicarlos.

## Verificado como consistente

- **Transacciones:** `BEGIN IMMEDIATE`, `busy_timeout`, claves foráneas y una conexión por petición.
- **Invariantes en base:** triggers I1–I8 e índices únicos; el doble compromiso se rechaza en servicio y
  en trigger.
- **La oferta no reserva cupo:** la capacidad solo cuenta estados confirmados.
- **Aceptación:** exige al trabajador propietario, revisa vencimiento y solape dentro de la transacción y
  emite recibo en la misma transacción.
- **Ningún agente asigna cupos:** ni los agentes ni el LLM escriben asignaciones.
- **Sesión:** cookie `HttpOnly`, `SameSite=Lax`, token hasheado, revocación y expiración verificadas.
- **Rate limit de login:** 5 fallos por IP+usuario y 50 por IP, con `429` y `Retry-After`.
- **CSV:** neutralización de fórmulas y alcance por tenant.
- **Webhook:** firma HMAC en tiempo constante y deduplicación por evento del proveedor.
- **Reset:** solo CLI, exige `DEMO_MODE`, `--yes` y el nombre `demo.sqlite`; no borra nada fuera de esa
  base.
- **Frontend:** las 41 llamadas del cliente apuntan a rutas existentes con el método correcto; los
  cuerpos caben en los esquemas estrictos; los estados de asignación coinciden.
- **Zona futura:** rótulo «Futuro / no implementado / sin validez», sin montos, RUT, sellos ni acciones.
- **Despliegue:** `/`, `/api/salud` y `/api/ready` en 200; 7 migraciones; canal `simulated`.

## Evidencia reproducible

```text
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q app/backend/tests optimization/tests tests/test_voice.py -k "not live"
```

Resultado del 2026-12-06 en un entorno recién creado: **217 passed, 3 deselected, 29 subtests passed**.

El entorno `app/backend/.venv` no sirve para la suite completa: se creó con
`app/backend/requirements.txt`, que no incluye `python-multipart` y por eso `tests/test_voice.py` no
colecciona.

## No verificado

Canal real de WhatsApp, voz en vivo, prototipo en navegador real, demo ensayada, Croma, validación con
usuarios, piloto e impacto. Tampoco el panel de Railway (variables y volumen) ni si los seis usuarios
demo existen en producción: `auth_demo: OK` solo prueba que hay al menos un password definido.
