# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** cierre de T0, archivo de slugs y verificación del Core
**Rama / base:** `develop` integrada con `origin/develop`; código, cierre y verificación ya en `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `develop` integra `origin/develop` (`f1f3745`), el cierre de T0 y la verificación del Core.
  `origin` conserva `main`, `develop` y una rama de trabajo pendiente de limpieza.
- **T0:** cerrada el 2026-12-06 con vacíos explícitos; el P0 se ratifica y los roles nominales no bloquean
  la demo ni la verificación pendiente.
- **Slugs archivados:** `acceso-demo` y `competitive-release-90` ya están en `docs/archive/`; su deuda
  operativa quedó en `BACKLOG.md` (B-136) y en este handoff.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. Motores F05/F07/F08/F14/F09/F13/F10 integrados en solo lectura sobre cupos.
- **Verificación del Core:** `verificacion-core` corrigió aislamiento por actor, liberación de recuperación
  y discrepancias documentales, con prueba reproducible.
- **Implementación:** stack ADR 0003. Ocho migraciones (`001`–`008`), `Dockerfile` multi-stage
  (`VITE_API_MODE=http`, `optimization/` copiado, `WEB_DIST=/srv/web`) sirve API, motores, `/api/demo/*` y SPA.
- **Recorrido demostrable:** seis usuarios demo completan Faena A (3 cupos), dejan a W04 en espera,
  cancelan, recuperan y aceptan la vacante. El E2E local cubre además offline/IndexedDB, revisor y `429`.
- **Canal y voz:** Twilio Sandbox, webhook firmado y botones `es`/`ht` están integrados; la prueba live
  con dos teléfonos sigue delegada. ADR 0008 mantiene voz activa en demo, sin presentarla como probada.
- **Pendiente de autorización:** push a `main`, borrado de ramas remotas, publicación de cuentas o contenidos.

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

`[manual: usuario]` — **B-136.** Cargar `DEMO_PASSWORD_TRABAJADOR3` y `DEMO_PASSWORD_TRABAJADOR4` en
Railway, redesplegar `develop`, confirmar el volumen `/data` con `DATABASE_PATH=/data/demo.sqlite` y
reiniciar la base de demo antes del pitch. Coordinar con el compañero la evidencia fechada de los dos
teléfonos. La persistencia entre despliegues sigue abierta en B-135.

`[agente]` — Tras el redespliegue, repetir el E2E de 15 pasos contra la URL pública, confirmar 8 migraciones
y estado limpio, y actualizar la matriz de evidencia. Canal live y persistencia (B-135) siguen pendientes.

## Decisiones cerradas

- T0 cerrada el 2026-12-06 con vacíos explícitos; el P0 congelado se ratifica sin reabrir el alcance.
- `acceso-demo` y `competitive-release-90` se archivan porque su trabajo ya está en `develop`; su deuda
  operativa queda en `BACKLOG.md` (B-136) y en este handoff.
- ADR 0007 aceptado con todas las banderas en `false`; no se activa ninguna extensión para la demo.
- ADR 0008 mantiene la voz activa en el entorno de demo, sin presentarla como función probada.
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
  del Optimizer está integrado como capacidad de solo lectura; las convocatorias optimizadas y la
  aplicación de What-If siguen bajo banderas apagadas (ADR 0007) y no reemplazan `FIFO_COMPATIBLE`.
- Arquitectura, stack, canal, reinicio, voz opcional y hosting: ADR 0003 (D1–D23).
- La visión ampliada es hoja de ruta por etapas, no alcance: ADR 0004. Sus especificaciones viven en el
  slug y no autorizan implementar fuera del P0.

## Decisiones pendientes

- Asignación nominal de Product Owner y roles (vacío explícito; no bloquea la demo).
- Fecha, audiencia y formato de demo y pitch.
- Evidencia live del canal con dos teléfonos (B-010/B-124, delegada a un compañero).
- Persistencia de `/data` entre redespliegues (B-135) y base pública sin reset limpio.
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
| Playwright local 2026-12-06 (build HTTP + Uvicorn) | **15 pasos OK**: login, dos faenas, cuatro ofertas, tres confirmaciones, W04 en espera, cancelación, recuperación, aceptación de W04, offline/IndexedDB, sync única, revisor y `429` |
| Ensayo mecánico de repetibilidad 2026-12-06 | Dos corridas E2E desde bases sucias distintas; `reset` converge al hash `104b22b4…` y ambas terminan OK (16 s y 14 s) |
| Docker build + contenedor 2026-12-06 (volumen `/data`) | Build `VITE_API_MODE=http` OK; siembra y migraciones; `/` 200; E2E de 15 pasos OK contra el contenedor |
| Twilio Sandbox 2026-12-06 (tests, sin red) | Webhook firmado, botones `es`/`ht`, auto-despacho y WorkerView bilingüe; falta prueba live con dos teléfonos |
| Smoke del despliegue 2026-12-06 11:23 | `/`, `/api/salud` y `/api/ready` 200; **8 migraciones**; `siembra_demo: SEMBRADA`; `auth_demo: OK`; canal `twilio_whatsapp` en `configured_awaiting_live_smoke`; voz `configured_not_probed` |
| Persistencia tras el redespliegue 11:23 | Base recreada: `arranques: 1` y `primer_arranque` igual al arranque del contenedor. El volumen no conserva `/data` entre despliegues (B-135) |

**No verificado:** asignación nominal de roles, canal live, recorrido del núcleo tras el último redespliegue, prototipo, demo, Croma, validación, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. Los roles nominales siguen sin asignar (vacío explícito de T0); no bloquean la demo ni la verificación.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado; la evidencia live está delegada a un compañero.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. Persistencia del despliegue: tras el redespliegue del 2026-12-06 11:23 la base volvió a nacer
   (`arranques: 1`). El volumen no conserva `/data`; `DEMO_SEED_IF_EMPTY=true` re-siembra, pero el estado
   de la demo se pierde en cada publicación (B-135). `/api/ready` y `/api/session` existen y responden.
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
- [x] ADR 0008 de voz en demo aceptado; no se presenta como función probada.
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
- [ ] Despliegue reproducible con datos sintéticos y persistencia entre redespliegues (B-135).
- [x] `seleccion-proyecto` cerrado y archivado (ADR 0005).
- [x] `acceso-demo` y `competitive-release-90` archivados con deuda en `BACKLOG.md` (B-136).

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md y PLAN.md. Revisa ADR 0002, la
especificación del MVP, docs/guides/demo.md y docs/guides/validacion-usuarios.md.

Acción manual: cargar `DEMO_PASSWORD_TRABAJADOR3/4`, redesplegar, confirmar `/data` y reiniciar la base
(B-136). Coordinar la evidencia live de dos teléfonos y revisar la persistencia (B-135).
Acción de agente: repetir el E2E de 15 pasos contra la URL pública, registrar 8 migraciones y estado limpio,
y actualizar el handoff y la matriz de evidencia.

Mantén el P0 congelado y T0 cerrada. No actives banderas de ADR 0007 ni incorpores audio, documentos
legales, Trust real, Croma, ranking, swipe, redes ni alcance internacional. No declares validado el canal,
el mercado ni el impacto sin evidencia. Si el prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Slugs archivados: `docs/archive/acceso-demo/HANDOFF.md`, `docs/archive/competitive-release-90/HANDOFF.md` y `docs/archive/seleccion-proyecto/HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` · MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- ADR 0003, ADR 0004, ADR 0007 y ADR 0008 en `docs/decisions/`
- Verificación del Core: `docs/work/verificacion-core/HANDOFF.md` y `AUDITORIA.md`
- Coordinación, estrategia y mentoría: `docs/knowledge/coordinacion-cuadrillas.md`,
  `docs/knowledge/estrategia-comercial.md`, `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Propuesta funcional, contrato y proveedores: `docs/work/mvp-cuadrillas/features/00_LEEME.md`,
  `backend/INTEGRACION_BACKEND.md` y `backend/PROVEEDORES_Y_EXTENSIONES.md`
- Guías: demo, integración de backend, publicación y validación en `docs/guides/`
- Guion de demo y pitch: [`DEMO-90S.md`](DEMO-90S.md) · Canal real: [`../../guides/canal-whatsapp-live.md`](../../guides/canal-whatsapp-live.md)
