# PLAN — demo-e2e

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `demo-e2e` · **Actualizado:** `2026-12-06`
**Repositorio:** `yunta` · **Rama:** `feat/demo-e2e`, creada desde `develop`

## Objetivo

Convertir el prototipo y el Core READY en una demo navegable y reproducible desde **una sola URL**:
frontend servido en el mismo origen que la API, datos sintéticos del Core, fixture reiniciable y un
recorrido que otra persona pueda repetir sin instrucciones internas.

No reabre el P0 del ADR 0002 ni el stack del ADR 0003. No integra canal real, voz, optimizador,
recuperación avanzada, Croma, Firecrawl ni scraping; eso pertenece a otros slugs o a `BACKLOG.md`.

## Resultado esperado

Una persona externa abre la URL de demo, recorre contratista, trabajador y terreno, observa una
aceptación, una cancelación y la recuperación de una vacante desde un reinicio conocido, y el panel
coincide con el estado persistido. Si el canal real no está probado, la demo lo declara.

## Alcance

**Dentro:**

- Empaquetar `app/web` y `app/backend` en un solo contenedor multi-stage.
- Servir la UI estática y la API en el mismo origen, sin CORS ni dos dominios.
- Resolver la sesión de demo en el cliente HTTP (`X-Demo-Access`) sin hardcodear secretos.
- Exponer el read model que el frontend necesita, sin duplicar la verdad operacional.
- Alinear payloads de mutaciones existentes (aceptar, rechazar, cancelar, recuperar, llegadas).
- Fixtures sintéticos, reset protegido y smoke de demo.
- Recorrido E2E automatizado o manual reproducible y registro de límites.
- Despliegue de demo con variables de entorno y procedimiento de reinicio seguro.

**Fuera:**

- Microsservicios o separar la voz en otro servicio; el ADR 0003 D23 la mantiene como biblioteca.
- Canal WhatsApp/telefonía en vivo (slug `channels-voice`).
- Firecrawl, Croma, scraping o fuentes públicas dentro del producto.
- Trust real, evaluación, ranking, boletas, nómina, contratos o verificación.
- Optimizador multifaena o Smart Recovery como dependencia de la demo.
- Datos personales, audios, capturas, secretos o publicación en `main`.

## Estado de partida

| Componente | Estado real | Límite |
|---|---|---|
| `app/backend` | Core READY + read model y mutaciones `/api/demo/*`, más `/api/arrivals/sync`; 105 pruebas | Recorrido en navegador sin verificar |
| Fixtures | `yunta.demo` con W01–W09, faenas A/B, reset protegido y smoke | Reset es CLI; `DEMO_SEED_IF_EMPTY` solo siembra una base vacía |
| `app/web` | 4 vistas; cliente HTTP con D16 y mutaciones; `mock` sigue por defecto | Recorrido en navegador e IndexedDB pendientes |
| `HttpYuntaApiClient` | Envía `X-Demo-Access`, usa `/api/demo/*` y `/api/arrivals/sync` | El código del trabajador está atado al worker seleccionado |
| Acceso demo D16 | Panel pide códigos derivados de `DEMO_ACCESS_CODE` | Sin autenticación real; códigos en `sessionStorage` |
| `Dockerfile` | Multi-stage; compila `app/web` y sirve `/srv/web` | Build local con `VITE_API_MODE=http` verificado; despliegue en Railway pendiente |
| Railway | `/` y `/api/salud` responden en la URL pública | La UI publicada sigue en `mock` |

## Brecha de integración identificada

Esto es lectura del código actual, no una promesa. T1–T5 están implementados en
`feat/demo-e2e-http`; el detalle y la evidencia viven en `HANDOFF.md`. T6–T8 siguen pendientes.

| Brecha | Evidencia | Tarea | Estado |
|---|---|---|---|
| Falta sesión en el cliente HTTP | `HttpYuntaApiClient` no enviaba `X-Demo-Access` | T2 | Hecho |
| `/api/dashboard` no tiene el DTO de `DashboardSnapshot` | El servicio devuelve `{tenant_id, faenas:[resumen]}` | T3 | Hecho con `/api/demo/dashboard` |
| No existe lectura por trabajador | `routes.py` solo expone `/api/assignments/{id}` | T3 | Hecho con `/api/demo/workers/{id}/assignments` |
| No existe `/api/arrivals/sync` | `arrivals.checkin` existe, pero no hay ruta | T5 | Hecho con `/api/arrivals/sync` |
| No existe `/api/faenas/{id}/recover` | `recovery.recover` existe, pero no hay ruta | T4 | Hecho con `/api/demo/faenas/{id}/recover` |
| No existe cancelación por contratista | `cancel` exige rol `WORKER` y `worker_id` | T4 | Hecho con motivo y actor de sesión |
| Payloads y respuestas no coinciden | `AcceptRequest`/`CancelRequest` y el DTO de retorno del Core | T4 | Hecho con rutas `/api/demo/*` y DTO |
| `PayUnit` distinto | Frontend `JOURNEY/HOUR/UNIT`; Core `JORNADA/HORA/TRATO` | T3 | Hecho en la proyección |
| Campos de perfil no persistidos | `zone_label`, `declared_restrictions`, `availability_interval` | T3 | Parcial: restricciones vacías y ventana derivada |
| Reinicio de demo no es HTTP | El reset es CLI protegido | T6 | Pendiente |

## Tareas

### T1 · Contenedor único con UI y API

- **Qué:** Dockerfile multi-stage: Node compila `app/web`; Python sirve `dist` y la API.
- **Cómo:** `VITE_API_MODE` como build arg; `WEB_DIST` como variable de runtime; `StaticFiles` para
  `/assets` y fallback de SPA sin capturar `/api/*`.
- **Criterio:** `docker build` local o en Railway produce una imagen que responde `/` y `/api/salud`.
- **Verificación:** `npm run build`; Uvicorn local con `WEB_DIST=app/web/dist`; `curl` a `/` y
  `/api/salud`; build Docker si el daemon está disponible.

### T2 · Sesión de demo en el cliente

- **Qué:** el cliente HTTP envía `X-Demo-Access` con un código derivado de `DEMO_ACCESS_CODE` (D16).
- **Cómo:** la UI pide el código (contratista `<secreto>-C`, trabajador `<secreto>-W01`… `<secreto>-W09`)
  o lo recibe por configuración de despliegue; nunca se hardcodea ni se mete el secreto en el bundle;
  roles separados y error claro si falta o expira.
- **Criterio:** dos clientes (contratista y trabajador) obtienen respuestas 200; sin código hay 401
  honesto; un código inválido no revela la base.
- **Verificación:** secreto de prueba de 16+ caracteres, códigos derivados y un código inválido; sin
  códigos en logs.

### T3 · Read model de demo

- **Qué:** proyección de solo lectura que entrega `DashboardSnapshot`, `FaenaDetail` y
  `WorkerAssignmentsResponse` desde SQLite.
- **Cómo:** módulo de proyección separado del dominio; no calcula verdad nueva, solo lee tablas y
  aplica etiquetas/pack de país; `PayUnit` y estados mapeados de forma explícita.
- **Criterio:** el frontend en `http` renderiza contratista y trabajador con datos del Core, sin estado
  optimista ni campos inventados.
- **Verificación:** comparar el JSON contra la base; prueba de contrato y una prueba de integración.

### T4 · Mutaciones alineadas

- **Qué:** aceptar, rechazar, cancelar y recuperar desde la UI contra el Core.
- **Cómo:** ajustar payloads y rutas; agregar cancelación de contratista con motivo y confirmación
  explícita; recuperación con versión de faena e idempotencia; errores 409 visibles.
- **Criterio:** aceptación confirma una sola vez; cancelación libera una vacante; recuperación ofrece
  como máximo una vacante sin autoconfirmar.
- **Verificación:** flujo de dos faenas y recuperación; T-02 a T-05 de la especificación.

### T5 · Llegadas offline

- **Qué:** sincronizar la cola de `/terreno` contra `/api/arrivals/sync`.
- **Cómo:** lote con resultado por ítem; replay idempotente por `local_id`; conflicto visible y sin
  sobrescritura.
- **Criterio:** modo avión, cierre, reapertura y sincronización única; conflicto no pierde el ítem.
- **Verificación:** T-07 y T-08 en el navegador de demo.

### T6 · Fixtures y reinicio de demo

- **Qué:** dejar la demo en un estado conocido y repetible.
- **Cómo:** seed de W01–W09 y faenas A/B; reset CLI protegido por `DEMO_ACCESS_CODE`;
  `DEMO_SEED_IF_EMPTY=true` siembra solo una base vacía en hosting; sin datos residuales.
- **Criterio:** dos reinicios desde estados sucios producen el mismo hash lógico; el reset no es un
  borrado público.
- **Verificación:** T-11, smoke del Core, `siembra_demo` en `/api/salud` y comparación de hash.

### T7 · Recorrido E2E y matriz de evidencia

- **Qué:** ejecutar el recorrido completo y registrar qué se probó.
- **Cómo:** contratista, trabajador, aceptación, cancelación, recuperación, terreno offline y panel.
- **Criterio:** cada afirmación de la demo tiene prueba, entorno, fecha y límite.
- **Verificación:** guion reproducible y salida registrada en el `HANDOFF.md`.

### T8 · Despliegue de demo

- **Qué:** publicar una URL reproducible con datos sintéticos.
- **Cómo:** variables en Railway, volumen, reset seguro, logs sin secretos y rollback.
- **Criterio:** una persona externa recorre la demo; el canal no probado se declara.
- **Verificación:** prueba desde entorno limpio y autorización explícita de publicación.

## Decisiones cerradas

1. Un solo contenedor con UI + API; no microsservicios.
2. Mismo origen y API relativa; sin CORS en la demo.
3. Datos sintéticos y etiqueta de prototipo; nada de datos reales.
4. El read model de demo no reemplaza el dominio ni calcula cupos.
5. El canal real sigue fuera de este slug; se declara su estado.
6. Croma, Firecrawl y scraping quedan fuera del producto.
7. El reset de demo es protegido y no se expone como borrado público.
8. No se publica en `main` ni se cambia visibilidad sin autorización.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Duplicar la verdad operacional en el frontend | Panel y base divergen | Proyección de solo lectura y pruebas de contrato |
| Endpoints nuevos rompen el Core READY | Regresión en cupos | Rutas aditivas, pruebas existentes y revisión de invariantes |
| Sesión de demo con códigos fijos y públicos | Acceso no productivo | Solo datos sintéticos; etiqueta clara; no publicar base real |
| Docker sin `app/web` | URL sin UI | Multi-stage y verificación de `/` |
| Canal no probado presentado como real | Sobrepromesa | Estado honesto en panel y pitch |
| Reset destructivo mal expuesto | Pérdida de datos | Token de entorno, volumen de demo y autorización |

## Criterios de cierre

- [x] Un contenedor sirve `/` y `/api/salud`; la UI se abre desde el contenedor local.
- [x] El cliente HTTP usa sesión de demo y no hay DTO inventados.
- [x] Contratista y trabajador leen datos del Core.
- [x] Aceptación, cancelación y recuperación funcionan sin doble confirmación por API.
- [x] Llegada offline se sincroniza una vez y conserva conflictos por API.
- [x] Reset determinista desde dos estados sucios.
- [ ] Recorrido E2E interactivo en navegador (B-126).
- [ ] Despliegue de la UI HTTP en la URL pública (B-125).

## Referencias

- P0 y pruebas: [`../../plans/2026-12-05-mvp-cuadrillas.md`](../../plans/2026-12-05-mvp-cuadrillas.md)
- Producto: [`../../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- Stack y despliegue: [`../../decisions/0003-arquitectura-mvp-cuadrillas.md`](../../decisions/0003-arquitectura-mvp-cuadrillas.md)
- Core archivado: [`../../archive/backend-core/HANDOFF.md`](../../archive/backend-core/HANDOFF.md)
- Frontend archivado: [`../../archive/frontend-mvp/HANDOFF.md`](../../archive/frontend-mvp/HANDOFF.md)
- Integración: [`../../guides/integracion-backend.md`](../../guides/integracion-backend.md)
- Contrato de backend: [`../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
