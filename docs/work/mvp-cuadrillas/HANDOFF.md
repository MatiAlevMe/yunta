# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** demo y evidencia (B-129)
**Rama / base:** `docs/demo-evidencia` (local) → `develop`; el cierre de T0 y el código ya están en `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `docs/demo-evidencia` es una rama local desde `develop` (`6ae4ee5`). El cierre de T0, el archivo
  de slugs y el código del MVP ya están integrados en `develop`; esta rama empieza B-129 y la evidencia
  de demo. `origin/develop` no recibe cambios hasta autorización explícita.
- **T0:** cerrada el 2026-12-06 por coordinación documental con vacíos explícitos, conforme al criterio de
  T0. El P0 congelado se ratifica; los roles nominales no bloquean la demo ni la verificación pendiente.
- **Slugs archivados:** `acceso-demo` y `competitive-release-90` se movieron a `docs/archive/` porque su
  código ya está en `develop`. Su deuda operativa quedó en `BACKLOG.md` (B-129) y en este handoff.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. Motores F05/F07/F08/F14/F09/F13/F10 integrados en solo lectura sobre cupos.
- **Implementación:** stack ADR 0003. `Dockerfile` multi-stage (`VITE_API_MODE=http`, `optimization/` copiado, `WEB_DIST=/srv/web`) sirve API, motores, `/api/demo/*` y SPA.
- **Recorrido demostrable:** seis usuarios demo permiten completar Faena A (3 cupos), dejar a W04 en
  espera, cancelar, recuperar y aceptar la vacante solo con la UI. El E2E local recorre además offline
  con IndexedDB, revisor y el `429` del login.
- **Canal:** adaptador Twilio Sandbox, webhook firmado y botones `es`/`ht` integrados en `develop`. La
  prueba live con dos teléfonos sigue delegada a un compañero y no se declara probada.
- **Completado antes de esta sesión:** migración `005_extensions.sql`, adaptadores `yunta/engines/`, rutas `/api/ready`, `/api/session`, `/api/workers*`, `/api/faenas/{id}/recover`, `/api/faenas/{id}/roster.csv`, `/api/assignments/{id}/waitlist`, `/api/arrivals`, `/api/optimization/*`, `/api/scenarios*`, `/api/evidence*`, `/api/proof*`, `/api/evaluations*`, `/api/trust-card*`.
- **Pendiente de autorización:** integrar esta rama en `develop`, push a `main`, borrado de ramas remotas, publicación de cuentas o contenidos.

## Acta T0 (2026-12-06)

T0 se declara cerrada por coordinación documental con vacíos explícitos, sin inventar asignaciones:

1. El P0 congelado del ADR 0002 es el alcance común y no se reabre.
2. Product Owner, liderazgo técnico, canal/offline/despliegue, growth/pitch y datos/privacidad/calidad
   quedan como vacío explícito; se asignan por decisión operativa cuando haga falta.
3. La coordinación documental sigue en Matías; el canal real lo verifica un compañero.
4. Fecha, audiencia y formato de la demo y el pitch siguen por confirmar.
5. Responsable, herramienta y fidelidad del prototipo siguen por confirmar.
6. Croma es no bloqueante y no se activa. ADR 0007 queda aceptado con todas las banderas en `false`.

## Siguiente acción

`[manual: usuario]` — **B-129.** Cargar `DEMO_PASSWORD_TRABAJADOR3` y `DEMO_PASSWORD_TRABAJADOR4` en Railway,
redesplegar `develop`, confirmar el volumen `/data` con `DATABASE_PATH=/data/demo.sqlite` y reiniciar la
base de demo antes del pitch. Coordinar con el compañero la evidencia fechada de los dos teléfonos.

`[agente]` — Tras el redespliegue, repetir el E2E de 15 pasos contra la URL pública, confirmar las 7
migraciones, registrar el estado limpio y actualizar este handoff con la evidencia. El canal live se
marca pendiente hasta que exista la prueba del compañero.

## Decisiones cerradas

- T0 cerrada el 2026-12-06 con vacíos explícitos; el P0 congelado se ratifica sin reabrir el alcance.
- `acceso-demo` y `competitive-release-90` se archivan porque su trabajo ya está en `develop`; la deuda
  operativa queda en `BACKLOG.md` (B-129) y en este handoff.
- ADR 0007 aceptado con todas las banderas en `false`; no se activa ninguna extensión para la demo.
- Cerrar `seleccion-proyecto` sin evidencia consolidada y ejecutar el MVP en este slug (ADR 0005).
- Congelar el P0 del ADR 0002: dos faenas, 8–10 trabajadores sintéticos, texto real, aceptación, no viaje,
  cancelación, recuperación, panel, histórico y captura offline.
- Usar datos sintéticos y etiquetar la comparación como simulación.
- No contratos, pagos, nómina, ERP, ranking ni audio en el P0; *What-If* y optimización operativa quedan
  bajo bandera apagada (ADR 0007).
- Prototipo con contratista y trabajador; zona futura separada, rotulada “no implementado / sin validez”.
- La aceptación es operacional, no contrato ni consentimiento legal.
- `NO_ASISTIO` requiere revisión humana; falta de respuesta no equivale a inasistencia.
- Sin sello, índice, scoring ni prioridad por historial; Trust real exige ADR, fuente, corrección, apelación y revisión legal.
- Croma es evaluación candidata no bloqueante, no certificación ni dependencia del P0.
- v7 y v8 no amplían el alcance. Se rescatan matriz afirmación–evidencia, congelamiento de funciones no
  probadas, timebox de canal y reinicio determinista seguro.
- La transcripción cruda, el audio y los datos sensibles no se incorporan a Git.
- Los pilares Agent/Trust/Optimizer/Recovery/Compliance son mapa de visión para el producto. El motor
  del Optimizer está integrado como capacidad de solo lectura; el despacho optimizado sigue bajo bandera
  apagada (ADR 0007) y no reemplaza `FIFO_COMPATIBLE`.
- Arquitectura, stack, canal, reinicio, voz opcional y hosting: ADR 0003 (D1–D23).
- La visión ampliada es hoja de ruta por etapas, no alcance: ADR 0004. Sus especificaciones viven en el
  slug y no autorizan implementar fuera del P0.

## Decisiones pendientes

- Asignación nominal de Product Owner y roles (vacío explícito; no bloquea la demo).
- Fecha, audiencia y formato de demo y pitch.
- Evidencia live del canal con dos teléfonos (B-010/B-124, delegada a un compañero).
- Casos de uso legales de Croma y necesidad de revisión externa.
- Responsable, herramienta y fidelidad del prototipo.
- Evidencia mínima para cerrar selección.
- Futuro slug de lanzamiento y redes.

## Verificación real

| Verificación | Resultado |
|---|---|
| Suite registrada tras Twilio (CHANGELOG 2026-12-06) | **148 backend + 65 optimization + 6 voice**; no re-ejecutada en esta sesión |
| `pytest -q tests` desde `app/backend` con `PYTHONPATH=""` | **108 passed** (`ensure_optimization_on_path()` verificado) |
| `app/web` (`npm run typecheck && VITE_API_MODE=http npm run build`) | Exit 0 |
| `yunta.demo reset --yes`, `smoke` e `inspect` + `voice_smoke` + `compileall` | Exit 0 (`{"estado": "OK", "violaciones": []}`) |
| Railway previo a esta integración (`https://yunta-production.up.railway.app/`) | `/api/salud` 200 (Python 3.14.10, SQLite 3.46.1, 4 migraciones, `SEMBRADA`, egress OK), `/api/voice/health` 404, `/` 200 |
| Playwright local 2026-12-06 (build HTTP + Uvicorn) | **15 pasos OK**: login, dos faenas, cuatro ofertas, tres confirmaciones, W04 en espera, cancelación, recuperación, aceptación de W04, offline/IndexedDB, sync única, revisor y `429` |
| Ensayo mecánico de repetibilidad 2026-12-06 | Dos corridas E2E desde bases sucias distintas; `reset` converge al hash `104b22b4…` y ambas terminan OK (16 s y 14 s) |
| Smoke del deploy 2026-12-06 | `/`, `/api/salud` y `/api/ready` 200; `/api/auth/me` y `/api/demo/dashboard` 401; reset y voz 404; formulario de login renderiza sin errores JS |
| Docker build + contenedor 2026-12-06 (volumen `/data`) | Build `VITE_API_MODE=http` OK; siembra y 7 migraciones; `/` 200; E2E de 15 pasos OK contra el contenedor |
| Twilio Sandbox 2026-12-06 (tests, sin red) | Webhook firmado, botones `es`/`ht`, auto-despacho y WorkerView bilingüe; falta prueba live con dos teléfonos |

**No verificado:** asignación nominal de roles, canal live, recorrido del núcleo en Railway tras el último redespliegue, prototipo, demo, Croma, validación, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. Los roles nominales siguen sin asignar (vacío explícito de T0); no bloquean la demo ni la verificación.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado; la evidencia live está delegada a un compañero.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. Persistencia de `/data` sin confirmar tras el último redespliegue; `/api/ready` y `/api/session` ya existen.
6. El alcance legal de Croma no está definido.
7. Redes sociales no tiene responsable ni slug todavía.
8. La CLI de Railway (`@railway/cli` 5.77.2, global por npm) la bloquea el Control de aplicaciones de
   Windows; no se intenta evitar. Se opera desde el panel web. `flyctl` podría chocar igual (no probado).
9. Railway avisa que el plan gratis no admite dominios propios y mostró el servicio “Sleeping”: la
   cuenta podría estar en Free y no en Trial como asume D22. No confirmado.
10. La base pública quedó con estado sintético de un E2E anterior; requiere reset antes de una demo limpia.

## Criterios de aceptación pendientes

- [x] T0 cerrada con roles confirmados o vacío explícito (2026-12-06).
- [x] ADR 0007 aceptado con todas las banderas en `false` (2026-12-06).
- [x] ADR de stack, canal, reinicio y despliegue aprobado (ADR 0003, 2026-12-06).
- [ ] Canal real probado entre dos teléfonos y fallback declarado.
- [x] Flujo de dos faenas y recuperación implementado (dominio, HTTP y E2E de UI local).
- [ ] T-01 a T-11 ejecutadas o limitación registrada.
- [x] Offline y sincronización demostrados en local (deploy pendiente de redespliegue).
- [ ] Reinicio determinista probado desde dos estados distintos.
- [ ] Prototipo de contratista y trabajador con límites visibles.
- [ ] Prototipo mostrado a un contratista y un trabajador, con hallazgos agregados.
- [ ] Matriz afirmación–evidencia completa y sin promesas no probadas.
- [ ] Demo de 90 segundos y pitch de 1:30 ensayados.
- [ ] Despliegue reproducible con datos sintéticos.
- [x] `seleccion-proyecto` cerrado y archivado (ADR 0005).
- [x] `acceso-demo` y `competitive-release-90` archivados con deuda en `BACKLOG.md` (B-129).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md y PLAN.md. Después revisa ADR 0002,
la especificación del MVP, docs/knowledge/coordinacion-cuadrillas.md,
docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md, docs/guides/demo.md y
docs/guides/validacion-usuarios.md.

Acción manual: cargar `DEMO_PASSWORD_TRABAJADOR3/4`, redesplegar `develop`, confirmar `/data` y reiniciar la
base de demo. Coordinar con el compañero la evidencia live de dos teléfonos.
Acción de agente: repetir el E2E de 15 pasos contra la URL pública, registrar 7 migraciones y estado limpio,
y actualizar el handoff con la evidencia.

Mantén el P0 congelado y T0 cerrada. No actives las banderas de ADR 0007 ni incorpores audio, documentos
legales, Trust real, Croma, ranking, swipe, redes ni alcance internacional operativo. No declares validado
el canal, el mercado ni el impacto sin evidencia. Si el prompt y el handoff discrepan, manda el handoff.
Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan y tareas: `PLAN.md` · Núcleo archivado: `docs/archive/backend-core/HANDOFF.md`
- Reparto, roles y recursos: `ARRANQUE.md`, `ROLES.md`, `RECURSOS.md`
- Slugs archivados en este cierre: `docs/archive/acceso-demo/HANDOFF.md` y `docs/archive/competitive-release-90/HANDOFF.md`
- Selección archivada: `docs/archive/seleccion-proyecto/HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` · MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md` · ADR 0004: `docs/decisions/0004-alcance-ampliado-por-etapas.md` · ADR 0007: `docs/decisions/0007-extensiones-operacionales-por-bandera.md`
- Coordinación, estrategia y mentoría: `docs/knowledge/coordinacion-cuadrillas.md`,
  `docs/knowledge/estrategia-comercial.md`, `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Propuesta funcional: `docs/work/mvp-cuadrillas/features/00_LEEME.md`
- Contrato de backend: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Proveedores y extensiones: `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- Guías: demo, integración de backend, publicación y validación en `docs/guides/`
- Guion de demo y pitch: [`DEMO-90S.md`](DEMO-90S.md) · Canal real: [`../../guides/canal-whatsapp-live.md`](../../guides/canal-whatsapp-live.md)
