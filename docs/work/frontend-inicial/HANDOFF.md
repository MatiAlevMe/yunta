# HANDOFF — frontend-inicial

> Máximo ~175 líneas. No es bitácora.

**Slug:** `frontend-inicial` · **Actualizado:** 2026-12-06 · **Sesión:** implementación y validación inicial
**Rama / base:** `feat/frontend-inicial` (local, desde `develop` feb7818) · **Repositorio:** Yunta

## Objetivo

Reemplazar la web de `app/web` por el diseño de producto V4 (fuente visual externa, PDF fuera de Git)
manteniendo `develop` como fuente funcional: design system, navegación por rol y pantallas conectadas a
endpoints reales, validadas con Playwright.

## Estado actual

- **Git:** commits atómicos solo en la rama local `feat/frontend-inicial`; sin push ni merge.
- **Documentación:** `PLAN.md`, este handoff, índice en `docs/README.md`, `app/web/README.md` y
  `BACKLOG.md` (B-139, B-140).
- **Decisiones:** router propio (History API) sin dependencias nuevas; cliente `HttpYuntaApiClient`
  extendido en lugar de uno nuevo; Lato vía pila CSS (sin paquete de fuentes); las vistas antiguas
  (`src/views`, `src/components`) quedan en el árbol sin uso hasta que se apruebe borrarlas.
- **Pendiente inmediato:** revisión humana de la rama y decisión de integración.
- **Pendiente de autorización:** integrar en `develop`; agregar `@fontsource/lato` (dependencia nueva);
  borrar las vistas antiguas sin uso.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Design system y shells | Hecho | `src/ui`, `src/app`, tokens en `index.css` |
| Contratista (A01, C01–C15, I01–I07, H01, T01–T08, F01–F04, S01–S02, X01) | Hecho | C15 cerrar/cancelar faena: sin endpoint (B-140) |
| Trabajador (W01–W21, H03–H05) | Hecho | H04 audio solo si `voice_enabled`; en local está apagado |
| Público y revisor (P01–P02, R01–R02) | Hecho | — |
| Q01–Q03 (WhatsApp) | Fuera de alcance | canal externo, no web |
| Validación Playwright | Hecho en local | ver Verificación real |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| B-139 mayúsculas de `assignment_id` en Proof | Antes de integrar en `develop` | Backend | POST `/api/proof/{id}/event` acepta el id tal como lo devuelve GET |
| B-140 cerrar/cancelar faena (C15) | Después de la demo | Backend + Frontend | Endpoint con versión y motivo; botón conectado |

## Completado en esta sesión

- Design system V4 (paleta, Lato con respaldo, escala 4/8/16/24/32, objetivos ≥44 px, foco visible,
  estados de carga/vacío/permiso/IA no disponible/conflicto/sin conexión) y primitivas reutilizables.
- Shells: contratista con menú lateral y barra inferior móvil; trabajador con tres destinos; revisor de
  lectura; público sin navegación privada. Router por rol en `App.tsx`.
- Cliente HTTP: métodos para las brechas «UI por completar» (borrador y publicación de faena, edición,
  revisiones, oportunidades, edición y respaldo de competencias, enlaces, entrevista, catálogo y parser
  de evaluación, corrección de evidencia, revisión de respaldo, respuesta de enriquecimiento).
- Correcciones de contrato: `confirmProfile` envía solo `{confirm: true}` (request estricto);
  `PATCH` de perfil admite `null`; regla `PREFERENCE` en disponibilidad.
- Backend (bloqueo justificado): `_transport_options` expone `resource_id`, necesario para What-if.
- Dev: el proxy de Vite conserva `Host` (`changeOrigin: false`); con `true` la guarda same-origin del
  backend rechazaba todo POST a través de `npm run dev`.
- `scripts/e2e-demo.cjs` reescrito para la UI nueva (31 pasos).

**No se tocó:** Dockerfile, CI, migraciones, `main`, `develop`, configuración global de Git, el PDF.

## Verificación real

| Verificación | Resultado |
|---|---|
| `tsc -p tsconfig.app.json` y `tsconfig.node.json` (strict, sin variables sin uso) | OK |
| `vite build` (modo por defecto) | OK, 462 kB JS / 42 kB CSS |
| `pytest` backend tras el cambio de `resource_id` | 227 passed |
| `npm run e2e:demo` contra `npm run dev` (HTTP, `VITE_API_MODE=http`) + uvicorn, DB recién reiniciada | 31/31 pasos sin fallas; 4 con 503 esperado (IA, Croma) mostrado como estado real |
| Humo de rutas: 44 rutas × 1280/768/375 (contratista, trabajador, revisor) | sin errores de consola ni 5xx; h1 único; campos etiquetados; sin scroll horizontal tras corregir Mensajes |
| Teclado | login con Tab/Enter, skip link, anillo de foco 3 px, modal con foco interno y Escape |

**No verificado:** modo mock (`VITE_API_MODE` por defecto) con la UI nueva; build servida por uvicorn
con `WEB_DIST` (se probó con el servidor de desarrollo); LLM/Croma/voz/What-if apply/envío optimizado
activos (banderas apagadas en local); lectores de pantalla reales; Safari/Firefox; Lato real.

## Problemas conocidos y bloqueos

1. `GET /api/proof/{id}` devuelve `assignment_id` en mayúsculas y el `POST …/event` no lo encuentra
   con ese valor (B-139). La UI usa el id original de la asignación.
2. C15 no tiene endpoint para cerrar o cancelar una faena; la pantalla lo explica (B-140).
3. Los montos sintéticos del seed (p. ej. $2.500.000 por jornada) difieren de los ejemplos del PDF; se
   muestran tal como los entrega el servidor.
4. El chat web no tiene respuesta automática del sistema en local; solo muestra mensajes reales.
5. La rama se llama `feat/frontend-inicial` (convención de AGENTS.md) aunque el pedido decía
   `frontend-inicial` y el prompt adjunto `feat/frontend-final`.

## Siguiente acción

`[manual: usuario]` — Revisar la rama `feat/frontend-inicial` (diff y capturas locales) y decidir:
integrar en `develop`, agregar `@fontsource/lato` y borrar las vistas antiguas.

`[agente]` — Con autorización, borrar `src/views` y `src/components` sin uso y repetir typecheck,
build y `npm run e2e:demo`.

## Criterios de aceptación pendientes

- [ ] Revisión humana de la rama.
- [ ] B-139 corregido o aceptado antes de integrar.
- [ ] E2E contra la build servida por uvicorn (`WEB_DIST`) y contra la demo desplegada.
- [ ] Modo mock verificado o retirado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug correspondiente (`frontend-inicial`).
Acción manual: revisar la rama feat/frontend-inicial y decidir integración, Lato y vistas antiguas.
Acción de agente: con autorización, borrar src/views y src/components sin uso y repetir typecheck,
build y npm run e2e:demo.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Web: `app/web/README.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Reglas: `AGENTS.md`
