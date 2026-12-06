# PLAN — frontend-mvp

> Máximo ~300 líneas. Si no cabe, el trabajo son dos slugs.

**Slug:** `frontend-mvp` · **Actualizado:** `2026-12-06`
**Repositorio:** Yunta · **Rama/base:** `feat/frontend-mvp` → `develop` (sincronizada con `39f45c6`)
**Responsable:** Gabriel (prototipo y frontend P0 en `app/web/`)

## Objetivo

Construir el prototipo/frontend P0 en `app/web/` (React + Vite + TypeScript + Tailwind + `lucide-react`) con vistas de contratista, trabajador, captura local de llegada (`/terreno`) y zona futura separada, operando sobre fixtures sintéticos tipados alineados a los ADR 0002, 0003 y 0004 y a `INTEGRACION_BACKEND.md`, listo para conectarse por HTTP al backend sin calcular verdad operacional ni aplicar estado optimista en el cliente.

## Alcance

**Dentro:**

- Documentación del slug en `docs/work/frontend-mvp/PLAN.md` y `HANDOFF.md`, e índice propio en `docs/README.md`.
- Scaffold en `app/web/` con React + Vite + TypeScript + Tailwind + `lucide-react` (componentes propios limpios y accesibles, sin dependencias conflictivas).
- Banner permanente `"Datos sintéticos · demo"`, rótulo de canal simulado, IDs sintéticos `W01`–`W09`, faenas `A`/`B`, zona `America/Santiago`, moneda `CLP` entera e intervalos semiabiertos `[start_at, end_at)` + selector de `country-pack` (`cl` y `lab` per D21).
- **Vista Contratista (FR-09 / T6):** faenas A/B, cupos publicados/confirmados/disponibles, lista de espera FIFO, ofertas activas (separando entrega de confirmación), cancelaciones con motivo obligatorio, vacantes recuperadas e historial de eventos.
- **Vista Trabajador (T15 / FR-06 / FR-08):** selector `W01`–`W09`, oportunidad, pago declarado, horario, lugar general (sin domicilio exacto), transporte, aceptar/rechazar/cancelar en 2 pasos, estado actual y aviso inequívoco `"NO VIAJES"` sin cupo confirmado.
- **Vista Terreno Offline (FR-10 / D5 / D11 / F16):** captura local en IndexedDB en modo avión simulado/real, persistencia tras recarga y sincronización explícita idempotente con manejo de `CONFLICT`.
- **Zona futura separada (D14):** rotulada `"Futuro / no implementado / sin validez"` para boletas, liquidaciones, facturas, trámites y verificación/Croma, sin montos, RUT, sellos ni documentos aparentes.
- Cliente tipado `YuntaApiClient` con adaptador `MockYuntaApiClient` (estado fuera de React y latencia simulada) y cliente `HttpYuntaApiClient` listo para rutas canónicas `/api/*`.

**Fuera:**

- Tocar `app/backend/`, `optimization/`, `voice/`, `docs/plans/`, `docs/decisions/`, `docs/archive/`, `docs/work/mvp-cuadrillas/`, `docs/work/optimization-engine/`, `Dockerfile` o `main`.
- Motor de optimización, WhatsApp Cloud API real, voz/ElevenLabs, autenticación real, base de datos SQLite en frontend o endpoint `POST /api/demo/reset` (D13).
- Estado `RESERVADA` (excluido por ADR 0003 D1 y ADR 0004).
- Estados optimistas antes de confirmación del servidor.
- Datos personales reales, nombres, teléfonos, RUT, domicilios exactos, audios o documentos legales aparentes.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto y fases: `docs/PROJECT_CONTEXT.md`, `docs/ROADMAP.md`, `docs/README.md`
- Decisiones y especificación: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`, `docs/decisions/0003-arquitectura-mvp-cuadrillas.md`, `docs/decisions/0004-alcance-ampliado-por-etapas.md`, `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Referencia de coordinación y contratos: `docs/work/mvp-cuadrillas/PLAN.md`, `ROLES.md`, `HANDOFF.md`, `backend/INTEGRACION_BACKEND.md` y features `01`, `06`, `11`, `16`.

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| Toolchain local | `node -v` → `v24.19.0`; `npm -v` → `11.17.0` |
| Backend actual | `app/backend/yunta/main.py` expone solo `GET /api/salud`; sin endpoints de dominio todavía |
| Precedencia documental | ADR 0002, ADR 0003 y ADR 0004 mandan sobre `features/01..17` e `INTEGRACION_BACKEND.md` |
| Estados canónicos | `OFERTA_ENVIADA`, `EN_ESPERA`, `CONFIRMADA`, `RECHAZADA`, `EXPIRADA`, `CANCELADA`, `BLOQUEADA`, `ASISTIO`, `NO_ASISTIO` (sin `RESERVADA`) |
| Autorización explícita | Gabriel autorizó crear scaffold React+Vite+TS+Tailwind en `app/web/`, `npm install`, `npm run build` y `git push -u origin feat/frontend-mvp` |

## Contrato mock y mapeo a API futura

| Operación / ruta canónica | Uso en `YuntaApiClient` | Contrato y reglas |
|---|---|---|
| `GET /api/salud`, `GET /api/capabilities` | Estado del servicio y banderas reales | `core_quotas: MOCK`, `whatsapp_channel: NOT_IMPLEMENTED`, `sms_fallback: DISABLED` |
| `GET /api/dashboard?date=YYYY-MM-DD` | Proyección consolidada del contratista | Retorna `as_of`, `snapshot_version`, `demo_run_id`, `provenance`, `faenas[]`, `recent_events[]` |
| `GET /api/faenas` · `GET /api/faenas/{id}` | Listado y detalle por faena | Incluye asignaciones, `DeliveryState` separado, lista de espera FIFO y vacantes |
| `GET /api/workers/me/assignments` | Vista del trabajador sintético | Filtrado por `worker_id` seleccionado (`W01`–`W09`) |
| `POST /api/assignments/{id}/accept` | Confirmación explícita del trabajador | `Idempotency-Key`, `terms_version`, `expected_version`; sin sobrecupo ni doble compromiso |
| `POST /api/assignments/{id}/decline` · `/cancel` · `/waitlist` | Rechazo, cancelación o espera | Cancelación exige motivo (contratista) o doble confirmación `SI CANCELO` (trabajador) |
| `POST /api/faenas/{id}/recover` | Reintento autorizado de recuperación | Genera como máximo 1 oferta activa al siguiente FIFO compatible |
| `POST /api/arrivals/sync` | Sincronización de llegadas offline | Lote con `local_id` idempotente; retorna `SYNCED` o `CONFLICT` por ítem |

*Nota sobre reinicio de fixtures:* en modo mock local existe un botón explícito `"Restaurar fixtures del navegador (solo mock)"` que reinicia la memoria del adaptador local; en backend real el reinicio permanece exclusivamente como CLI protegida (ADR 0003 D13), nunca como endpoint HTTP.

## Propiedad de archivos

- **Propios de este slug:** `docs/work/frontend-mvp/PLAN.md`, `docs/work/frontend-mvp/HANDOFF.md`, `app/web/**`, y únicamente la fila propia en `docs/README.md`.
- **De otros dueños (no tocar):** `app/backend/**`, `optimization/**`, `voice/**`, `Dockerfile`, `docs/plans/**`, `docs/decisions/**`, `docs/archive/**`, `docs/work/mvp-cuadrillas/**`, `docs/work/optimization-engine/**`.

## Decisiones cerradas

1. Usar `React + Vite + TypeScript + Tailwind + lucide-react` con componentes propios accesibles en `app/web/` (ADR 0003 D9 + autorización de Gabriel para evitar conflictos de `shadcn/ui`).
2. Usar `MockYuntaApiClient` con latencia simulada (~300 ms) y estado fuera de React hasta que el backend publique sus rutas reales e OpenAPI; no usar estado optimista.
3. No incluir `RESERVADA` ni `/api/demo/reset` HTTP; usar `OFERTA_ENVIADA` y `BLOQUEADA` (`DOBLE_COMPROMISO`) según ADR 0003 D1/D18 y ADR 0004.

## Decisiones abiertas

- Fecha de integración con los endpoints reales de `app/backend/` y CORS / proxy en producción (`Dockerfile`).
- Prueba manual en dispositivo móvil real para la captura offline `/terreno` (IndexedDB).

## Tareas

### T1 · Documentación inicial del slug
- **Qué:** crear `PLAN.md` y `HANDOFF.md` en `docs/work/frontend-mvp/`.
- **Criterio de aceptación:** ambos documentos cumplen plantillas y límites (`PLAN.md` ≤300, `HANDOFF.md` ≤175).
- **Verificación:** conteo de líneas y revisión contra ADR 0002/0003/0004.

### T2 · Scaffold `app/web/`, contratos tipados y fixtures
- **Qué:** inicializar Vite + React + TS + Tailwind + `lucide-react`, contratos DTO, `country-pack` (`cl` y `lab`), fixtures `W01`–`W09` + faenas A/B, `YuntaApiClient` (`MockYuntaApiClient` + `HttpYuntaApiClient`) y cola `IndexedDB` (`arrivalQueue.ts`).
- **Criterio de aceptación:** `npm install` exitoso y contratos sin `RESERVADA` ni rutas inventadas.
- **Verificación:** `npm run typecheck` en verde.

### T3 · Componentes accesibles y 4 vistas
- **Qué:** construir banner permanente, chips icono+texto, barra de capacidad, diálogos de confirmación y vistas Contratista, Trabajador, Terreno Offline y Zona Futura separada.
- **Criterio de aceptación:** sin estado optimista, contraste y teclado correctos, sin datos reales ni documentos aparentes en zona futura.
- **Verificación:** inspección de código y `npm run build`.

### T4 · Verificación de build y prueba de humo HTTP
- **Qué:** ejecutar `npm run typecheck`, `npm run build` y smoke test sobre `vite preview`.
- **Criterio de aceptación:** build limpio con código 0 y respuesta HTTP 200 sirviendo el bundle.
- **Verificación:** comandos registrados en `HANDOFF.md`.

### T5 · Cierre documental e índice
- **Qué:** actualizar `HANDOFF.md`, indexar fila en `docs/README.md` en commit separado y publicar `feat/frontend-mvp`.
- **Criterio de aceptación:** árbol limpio, solo archivos propios modificados, `git push -u origin feat/frontend-mvp` exitoso.
- **Verificación:** `git status`, `git diff --name-only develop...HEAD`, `git diff --check`.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Confundir mock del navegador con backend conectado | Falsa validación | Etiqueta permanente `Datos sintéticos · demo · Mock local` y `HANDOFF.md` explícito |
| Divergencia entre DTO mock y OpenAPI futuro del backend | Retrabajo al integrar | Tipos centralizados en `src/contracts/types.ts` alineados a `INTEGRACION_BACKEND.md` |
| Confundir entrega de mensaje con confirmación de cupo | Error operacional | Separación estricta de `DeliveryState` y `AssignmentState` en UI y DTO |
| Zona futura aparente validez legal o documentos reales | Riesgo legal y de confianza | Sección aislada rotulada `Futuro / no implementado / sin validez` sin montos, RUT ni sellos |

## Registro

La bitácora de lo publicado vive en `CHANGELOG.md`. Este plan no acumula historia.
