# PLAN — backend-core

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `backend-core` · **Actualizado:** `2026-12-06`
**Repositorio:** `yunta` · **Rama/base:** `feat/backend-core` → `develop`

## Objetivo

Entregar **Backend Core READY**: un backend único, ejecutable y probado en `app/backend/` que cumpla el
recorrido vertical del P0 con canal simulado y deje contratos tipados para que cada función se conecte sin
rediseñar persistencia, estados, API ni orquestación. La especificación técnica es
[`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) del slug `mvp-cuadrillas`:
etapas 0–2 (§14.1), hitos H0–H6 (§14.2) y puerta C01–C24 (§15.1).

## Resultado esperado

La suite C01–C24 pasa sin red ni credenciales, `/openapi.json` expone la API real y una persona del equipo
ejecuta el recorrido dos faenas → confirmación → no viaje → cancelación → reemplazo → llegada → panel
desde un reinicio protegido.

## Relación con otros slugs

- **`mvp-cuadrillas`:** este slug ejecuta su M1 (T3 fixtures y reinicio, T4 estado y transacciones, T5
  contrato del adaptador de canal) y la base de T6–T8 en el servidor. `mvp-cuadrillas` conserva el P0,
  los roles, el canal real (T2), el frontend, el prototipo, la demo, el pitch, el despliegue y las
  especificaciones de propuesta (`features/`, `backend/`).
- **`optimization-engine`:** el motor vive en `optimization/` y no escribe estado. El Core solo expone el
  puerto del optimizador y el *snapshot*; el modo `OPTIMIZED_WAVES` sigue deshabilitado (ADR 0004 D7).
- Ninguno reabre los ADR 0002, 0003 ni 0004.

## Alcance

**Dentro:**

- Monolito modular según ADR 0003 D8/D9/D10/D20: una app FastAPI, una SQLite, un proceso Uvicorn.
- `contracts/`, `domain/`, `persistence/` (migraciones SQL e invariantes I1–I8 por triggers),
  `services/`, `api/`, `jobs/`, `integrations/`, `demo/` y `country_packs/` (`cl`, `lab`).
- Política de cupos D1–D4 (`FIFO_COMPATIBLE`), expiración D3 y `BLOQUEADA/DOBLE_COMPROMISO` D18.
- Idempotencia, inbox/outbox persistentes y job runner de expiración y recuperación.
- Acceso demo D16 con secreto de entorno, sin valor por defecto inseguro.
- Canal simulado rotulado (D17) y puerto de canal para el adaptador real de WhatsApp.
- Sincronización idempotente de llegadas (D5/D11) por `local_id` y época.
- CLI protegida de reinicio, inspección y *smoke* (D13); nunca reinicio por HTTP.
- Contratos de extensión, adaptadores de prueba y capacidades deshabilitadas para F02–F16, en estado
  `propuesta` según ADR 0004 D5.
- OpenAPI real, guía de integración y suite de conformidad para funciones.

**Fuera:**

- Frontend, PWA y pantallas (`app/web/`, en `mvp-cuadrillas`).
- Adaptador real de WhatsApp, prueba entre teléfonos y cuentas de Meta (T2 de `mvp-cuadrillas`).
- Etapas 3–7 de §14.1: entrevistas LLM, scraping, Croma o Firecrawl vivos, *What-If* operativo, Proof,
  evaluación, exportación, simulación de impacto y STT/TTS reales.
- Activar `OPTIMIZED_WAVES` o cualquier función fuera del P0 sin autorización por etapa (ADR 0004 D2).
- Montar `/api/voice/*` o `/static/audio` (D23).
- Despliegue de esta rama en Railway, push a `main` y datos reales.

## Contexto técnico

Hechos que el plan asume; se verifican contra los archivos, no contra este texto.

| Hecho | Evidencia |
|---|---|
| Stack Python 3.14 + FastAPI + `sqlite3` sin ORM | ADR 0003; `app/backend/requirements.txt` |
| Backend mínimo con `GET /api/salud` integrado en `develop` | `app/backend/yunta/main.py`, `tests/test_salud.py` |
| `write_tx` usa `BEGIN IMMEDIATE`, FK y `busy_timeout` 5000 ms | `app/backend/yunta/db.py` |
| Despliegue Docker de un proceso con volumen `/data` | `Dockerfile`, puerta D22 en el handoff de `mvp-cuadrillas` |
| `voice/` es biblioteca separada, apagada por defecto | ADR 0003 D23 |
| Una sola fuente técnica del backend | ADR 0004 D3/D4; `INTEGRACION_BACKEND.md` |

## Decisiones cerradas

1. El Core implementa el P0 ya aprobado por los ADR 0002 y 0003 (etapas 0–2 de §14.1); no amplía alcance.
2. La especificación técnica sigue en `docs/work/mvp-cuadrillas/backend/` (ADR 0004 D3); este slug no la
   duplica ni la copia a `plans/`.
3. El trabajo se registra en este slug, separado de `mvp-cuadrillas`, en la rama `feat/backend-core`,
   como prevé el ADR 0004.
4. Precedencia: `AGENTS.md` → ADR 0002, 0003 y 0004 → código integrado que los cumpla →
   `INTEGRACION_BACKEND.md` → archivos `features/` para comportamiento.
5. El Core es la única autoridad de mutación de cupos, compromisos, perfiles, versiones y eventos; ningún
   agente IA, solver, panel ni proveedor escribe SQL de negocio por fuera.
6. Ningún endpoint ni adaptador simula una función no construida; un *test double* no es una función.

## Decisiones abiertas

- Ratificación en T0 del Core como etapa autorizada y promoción de su especificación a `docs/plans/`.
- Responsable confirmado del slug (T0 de `mvp-cuadrillas` sigue pendiente).
- Autorización de la dependencia `tzdata`, usada por `zoneinfo` para los *country packs*.
- Nombres definitivos de artefactos generados (OpenAPI, contrato de extensiones, guía de integración).
- Momento de integrar `feat/backend-core` con `feat/mvp-cuadrillas` y `develop`.

## Tareas

Los hitos siguen §14.2 de `INTEGRACION_BACKEND.md`; el criterio global es la puerta de §15.1.

### H0 · Inventario

- **Qué:** SHA, árbol, ADR, conflictos con documentos previos, tests de base y propietarios de archivos.
- **Criterio de aceptación:** bloqueos y reconciliaciones registrados en `HANDOFF.md`.
- **Verificación:** `pytest -q tests` de base ejecutado y anotado.

### H1 · Contratos y esquema

- **Qué:** enums, DTOs estrictos, eventos, puertos, errores, migraciones, *country packs* y reloj.
- **Criterio de aceptación:** invariantes I1–I8 por triggers; migraciones repetibles con checksum.
- **Verificación:** C01, C05 y C16 con SQL directo; borrador de OpenAPI.

### H2 · Núcleo de dominio

- **Qué:** servicios de trabajadores, faenas, asignaciones, FIFO, recuperación y llegadas.
- **Criterio de aceptación:** rutas reales sin *mocks* en la lógica central.
- **Verificación:** C02–C04, C07–C09, C13, C22 y C23.

### H3 · Runtime

- **Qué:** acceso demo y alcances, idempotencia, inbox/outbox, job runner, registro de puertos, canal
  simulado y capacidades.
- **Criterio de aceptación:** caída tras commit no pierde ni duplica efectos.
- **Verificación:** C06, C10–C12, C17, C18 y C21.

### H4 · Recorrido vertical

- **Qué:** fixtures sintéticos, CLI de reinicio e inspección, panel, llegada y ciclo completo.
- **Criterio de aceptación:** dos reinicios desde estados sucios distintos dan el mismo hash lógico.
- **Verificación:** C14, C15, C20 y comando de *smoke* con código de salida.

### H5 · Congelamiento de contratos

- **Qué:** OpenAPI real, contrato de extensiones versionado, suite de conformidad y guía por función.
- **Criterio de aceptación:** un ejemplo externo de función se conecta sin tocar tablas centrales.
- **Verificación:** C19 y C24.

### H6 · Cierre

- **Qué:** informe READY/NOT_READY con SHA, comandos, códigos de salida y resultados C01–C24.
- **Criterio de aceptación:** todos los casos pasan o el bloqueo queda explícito; no se declara READY sin
  ejecución.
- **Verificación:** handoff actualizado, `app/backend/README.md` al día y merge revisado a `develop`.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Tratar F02–F16 como alcance aprobado | El P0 no termina; promesas no probadas | Solo contratos y capacidades deshabilitadas (ADR 0004 D2/D5) |
| Divergir de `feat/mvp-cuadrillas` u `optimization/` en contratos comunes | Doble fuente de verdad | Ownership del Core sobre contratos y migraciones; integrar temprano |
| Agregar dependencias sin autorización | Incumple `AGENTS.md` §7 y ADR 0004 D8 | Registrar y pedir autorización antes del commit |
| Declarar READY por clases, *fixtures* o *flags* | Falsa verificación | Puerta C01–C24 ejecutada y registrada |
| Reinicio que afecte una base no demo | Pérdida de datos | CLI con `DEMO_MODE`, nombre `demo.sqlite` y confirmación |

## Referencias

- Especificación: [`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) y
  [`PROVEEDORES_Y_EXTENSIONES.md`](../mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md).
- Funciones: [`features/00_LEEME.md`](../mvp-cuadrillas/features/00_LEEME.md).
- Decisiones: [`ADR 0002`](../../decisions/0002-seleccion-coordinacion-cuadrillas.md),
  [`ADR 0003`](../../decisions/0003-arquitectura-mvp-cuadrillas.md),
  [`ADR 0004`](../../decisions/0004-alcance-ampliado-por-etapas.md), [MVP](../../plans/2026-12-05-mvp-cuadrillas.md).
- Slugs relacionados: [`mvp-cuadrillas`](../mvp-cuadrillas/HANDOFF.md),
  [`optimization-engine`](../optimization-engine/HANDOFF.md).
- Backend: [`app/backend/README.md`](../../../app/backend/README.md).
