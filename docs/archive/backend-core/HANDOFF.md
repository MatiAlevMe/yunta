# HANDOFF — backend-core

> **Archivado el 2026-12-06.** Backend Core READY con límites según
> `app/backend/INFORME_CORE_READY.md`: 65 pruebas y puerta C01–C24 ejecutadas en local. Canal real de
> WhatsApp, build Docker de la rama y conexión HTTP del frontend quedan fuera de este cierre.
>
> Máximo ~175 líneas. No es bitácora.

**Slug:** `backend-core` · **Actualizado:** `2026-12-06` · **Sesión:** H1–H6, núcleo, runtime, demo, contratos y cierre
**Rama / base:** `develop` (H1–H5 integrados el `2026-12-06`) · **Repositorio:** `yunta`

## Objetivo

Llegar a **Backend Core READY** según
[`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) §14.2 y §15.1: recorrido
vertical del P0 con canal simulado, puerta C01–C24 y contratos tipados para conectar funciones.

## Estado actual

- **Git:** H1–H5 están integrados en `develop` (`f9332cb`). H6 agrega el informe de cierre en la rama
  local `feat/backend-core` y queda pendiente de aprobación para integrarse; la rama no se publica.
- **Código H1:** `yunta/contracts/` (enums, DTO estrictos, errores, eventos, reloj y puertos),
  `yunta/persistence/` (migrador con checksum y migraciones 001–004), `yunta/country_packs/` (`cl` y
  `lab`) y `db.write_tx` con rollback ante fallo de `COMMIT`. `GET /api/salud` informa migraciones.
- **Código H2:** `yunta/domain/` (compatibilidad y política de plazos/capacidad) y `yunta/services/`
  (trabajadores, faenas con términos, oferta/aceptación FIFO, espera, cancelación, recuperación,
  llegadas idempotentes y panel calculado desde la base).
- **Código H3:** `yunta/api/` (rutas demo, sesión y roles), `yunta/services/idempotency.py`,
  `yunta/jobs/` (outbox, callbacks, runner), `yunta/integrations/` (canal simulado y registro de
  puertos) y capacidades deshabilitadas por defecto.
- **Código H4:** `yunta/demo/` (fixtures W01–W09 y A/B, hash lógico, reset protegido, smoke y CLI) y
  validación de época en llegadas.
- **Código H5:** OpenAPI real con IDs de operación únicos y auth documentada, `/api/capabilities`,
  `yunta/contracts/extensions.py` y `examples/example_extension.py`.
- **Cierre H6:** `app/backend/INFORME_CORE_READY.md` declara **READY con límites**: 65 pruebas, puerta
  C01–C24 ejecutada y canal real, Docker y frontend HTTP fuera de este cierre.
- **Documentación:** la especificación técnica vive en `docs/work/mvp-cuadrillas/backend/` (ADR 0004 D3).
  Este slug la ejecuta y no la duplica.
- **Decisiones:** el Core implementa el P0 de los ADR 0002 y 0003; las funciones F02–F16 quedan como
  contratos y capacidades deshabilitadas. La ratificación del Core como etapa autorizada queda para T0.
- **Pendiente inmediato:** archivar el slug e indexar el informe de cierre.
- **Autorizado:** `tzdata==2026.6` para `zoneinfo` en los *country packs* (2026-12-06).

### Estado por hito

| Hito | Estado | Nota |
|---|---|---|
| H0 Inventario | Completado | Baseline de salud ejecutado y registrado |
| H1 Contratos y esquema | Verificado | C01, C05 y C16 pasan; triggers I1–I8 |
| H2 Núcleo de dominio | Verificado | C02–C04, C07–C09, C13, C22 y C23 |
| H3 Runtime | Verificado | C06, C10–C12, C17, C18 y C21 |
| H4 Recorrido vertical | Verificado | C14, C15 y C20 |
| H5 Congelamiento | Verificado | C19 y C24 |
| H6 Cierre | Verificado | Informe READY con límites |

## Completado en esta sesión

- H1–H5 integrados en `develop` y documentados.
- H6: informe `app/backend/INFORME_CORE_READY.md` con SHA, entorno, comandos, códigos de salida,
  matriz C01–C24 y límites explícitos.
- `gitleaks` sin hallazgos y `pip check` sin conflictos.

**No se tocó:** `app/web/`, `optimization/`, `voice/`, `Dockerfile`, Railway, Meta ni datos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests` en `app/backend` (Python 3.14.6, SQLite 3.50.4) | **65 pasan**; aviso de obsolescencia de Starlette |
| C01 · migraciones aplicadas y repetidas | 4 migraciones; segunda aplicación devuelve `[]`; checksum alterado aborta |
| C02 · worker, faena, publicación y panel | Términos y versiones persistidos; `terms_hash` de 64 caracteres |
| C03 · 2 cupos, 3 aceptaciones, 20 repeticiones | Siempre 2 `CONFIRMADA` y 1 `EN_ESPERA`; 0 sobrecupos |
| C04 · doble compromiso y turno adyacente | A y B superpuestas: 1 confirmada y 1 `BLOQUEADA`; C adyacente permitida |
| C05 · SQL inválido por triggers I1–I8 | Rechazado con `IntegrityError`; rollback completo sin filas huérfanas |
| C07 · expiración, cutoff y silencio | Oferta vencida `EXPIRADA`; espera conservada; sin confirmación por silencio |
| C08 · recuperación FIFO | Una vacante, una oferta activa, avance al rechazar y reemplazo confirmado |
| C09 · plaza llenada por otra vía | Vacante `CLOSED`, no `FILLED`; sin sobrecupo ni doble conteo |
| C13 · compatibilidad y perfil obsoleto | Razones `MISSING_SKILL`/`UNKNOWN_SKILL`; versión obsoleta devuelve conflicto |
| C16 · country pack `lab` | Auckland con DST (+13/+12), `XTS` y `en-US`; `cl` no está hardcodeado |
| C22 · cambio material con compromisos | Capacidad y pago bloqueados; título y aumento de cupos permitidos con versión |
| C23 · transporte compartido | Recurso con capacidad 1 rechaza la segunda confirmación |
| C06 · idempotencia | Mismo payload devuelve el mismo resultado; otro payload devuelve 409; un evento |
| C10 · outbox tras reinicio | El pendiente sobrevive, se despacha una vez y no duplica el estado |
| C11 · envío ambiguo | `UNKNOWN` honesto, sin reintento ciego ni confirmación; callback idempotente |
| C12 · auth demo | 401 sin sesión, 403 por rol, 404 por tenant y 422 si el payload trae actor |
| C17 · puertos | Optimizador, perfil, canal y fuente reemplazables; enviar no confirma |
| C18 · capacidades | Deshabilitada, timeout y resultado inválido devuelven error tipado |
| C21 · voz ausente | `/api/voice/*` y `/static/audio` responden 404 |
| C14 · llegada y época | Repetición devuelve la misma llegada; época anterior y duplicado por asignación dan 409 |
| C15 · reset desde estados sucios | Mismo hash lógico, época nueva; `real.sqlite`, `DEMO_MODE=false` y sin `--yes` se rechazan |
| C20 · recorrido E2E | Dos faenas, no viaje, cancelación, reemplazo, llegada y panel; `smoke` sin violaciones |
| `python -m yunta.demo smoke` | Código 0 con fixtures; código 1 tras forzar sobrecupo |
| C19 · OpenAPI | JSON válido, IDs únicos, `X-Demo-Access` documentado y rutas futuras separadas |
| C24 · extensión externa | Ejemplo registrado sin tocar tablas; capacidad, método y versión incompatibles se rechazan |

**No verificado:** canal real de WhatsApp, build Docker de esta rama y ejecución contra `app/web/`.
Informe completo: `app/backend/INFORME_CORE_READY.md`.

## Problemas conocidos y bloqueos

1. Sin responsable confirmado ni ratificación del Core: T0 de `mvp-cuadrillas` sigue pendiente.
2. `app/web/` define tipos en `src/contracts/types.ts`; la reconciliación con los DTO del Core quedó
   documentada en la guía de integración, pero no se ejecutó contra el frontend.
3. `optimization/` ya está en `develop`; el puerto del optimizador debe respetar que el motor no escribe
   estado.
4. Los triggers I8 validan asientos por opción y capacidad del recurso por tramo con la misma
   `departure_at`; la asignación por intervalos con traslados variables queda fuera del P0.

## Siguiente acción

`[manual: usuario]` — En T0, confirmar responsable del slug y ratificar el Core como etapa autorizada;
después aprobar el archivado de este slug.

`[agente]` — Archivar `backend-core` en `docs/archive/`, registrar el cierre en `CHANGELOG.md` y retirar
el slug del índice activo. El siguiente trabajo de producto es un slug nuevo, no una reapertura.

## Criterios de aceptación pendientes

- [x] H1: C01, C05 y C16 ejecutados y registrados.
- [x] H2: C02–C04, C07–C09, C13, C22 y C23 ejecutados y registrados.
- [x] H3: C06, C10–C12, C17, C18 y C21 ejecutados y registrados.
- [x] H4: C14, C15 y C20 ejecutados y registrados.
- [x] H5: C19 y C24 ejecutados y registrados.
- [x] Comando de *smoke* falla con código no cero si se viola una invariante.
- [x] OpenAPI real, contrato de extensiones y guía de integración en la rama.
- [x] Sin secretos ni datos personales (`gitleaks` sin hallazgos).
- [x] Informe READY/NOT_READY con SHA y resultados C01–C24.
- [x] H1 integrado en `develop` con aprobación (2026-12-06).
- [x] H2 integrado en `develop` con aprobación (2026-12-06).
- [x] H3 integrado en `develop` con aprobación (2026-12-06).
- [x] H4 integrado en `develop` con aprobación (2026-12-06).
- [x] H5 integrado en `develop` con aprobación (2026-12-06).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/archive/backend-core/HANDOFF.md. El slug backend-core está READY
con límites según app/backend/INFORME_CORE_READY.md; no lo reabras para agregar funciones.
Acción manual: en T0, confirmar responsable y ratificación del Core.
Acción de agente: si hay trabajo nuevo, abrir un slug propio y no editar el archivo archivado.
F02–F16 son propuesta: solo con ADR de etapa. Si el prompt y el handoff discrepan, manda el handoff.
Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Informe de cierre: `app/backend/INFORME_CORE_READY.md`
- Guía de integración: `docs/guides/integracion-backend.md`
- Especificación: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Funciones: `docs/work/mvp-cuadrillas/features/00_LEEME.md`
- Slugs relacionados: `docs/work/mvp-cuadrillas/HANDOFF.md`, `docs/archive/frontend-mvp/HANDOFF.md`,
  `docs/work/optimization-engine/HANDOFF.md`
- Reglas: `AGENTS.md`
