# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** cierre del mínimo crítico y evidencia externa
**Rama / base:** `develop` integrada con `origin/develop`; código, cierre y verificación ya en `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `develop` integra `origin/develop`; el código, el cierre y la verificación están publicados. `main` no se tocó.
- **T0:** cerrada el 2026-12-06 con vacíos explícitos; el P0 se ratifica y los roles nominales no bloquean
  la demo ni la verificación pendiente.
- **Slugs archivados:** `acceso-demo`, `competitive-release-90`, `release-passport-llm`, `croma-live-validation`,
  `release-core-or`, `agentes-dev` y `release-ui-qa`; su deuda vive en `BACKLOG.md`.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. Motores F05/F07/F08/F14/F09/F13/F10 integrados en solo lectura sobre cupos.
- **Verificación del Core:** `verificacion-core` corrigió aislamiento por actor, liberación de recuperación
  y discrepancias documentales, con prueba reproducible.
- **Implementación:** stack ADR 0003. Once migraciones, `Dockerfile` multi-stage (`VITE_API_MODE=http`,
  `optimization/` copiado, `WEB_DIST=/srv/web`) sirve API, motores, `/api/demo/*` y SPA.
- **Recorrido demostrable:** seis usuarios demo completan Faena A (3 cupos), dejan a W04 en espera,
  cancelan, recuperan y aceptan la vacante. El E2E local cubre además offline/IndexedDB, revisor y `429`.
- **Canal y voz:** Twilio Sandbox, webhook firmado y botones `es`/`ht` integrados; prueba de ida y vuelta
  con dos teléfonos confirmada por el usuario. ADR 0008 mantiene voz activa sin presentarla como probada.
- **Pendiente de autorización:** push a `main`, borrado de ramas remotas, publicación de cuentas o contenidos.

## Evidencia externa confirmada (2026-12-06)

Confirmada por el usuario; no se registran teléfonos, nombres ni capturas.

| Evidencia | Resultado | Límite |
|---|---|---|
| Canal real con dos teléfonos | **Ida y vuelta OK** (oferta, aceptación y cancelación) | Proveedor/fecha exactos no registrados; el handoff documenta Twilio Sandbox como canal integrado |
| Demo de 90 s y pitch de 1:30 | **Ensayados con cronómetro y grabación de respaldo** | Fecha, audiencia y formato definitivo no registrados |
| Reset y persistencia | **Verificado** | Persistencia local/Docker; la persistencia entre redespliegues de Railway sigue abierta (B-135) |

Con esto se cierra el **mínimo crítico** aprobado. Quedan como deuda aceptada: T-01..T-11 y matriz
completa (B-150), comparación tradicional vs Yunta (B-151) y prueba de comprensión con contratista y
trabajador (B-152).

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

`[manual: usuario]` — Confirmar el archivo del slug con la deuda B-150..B-152 y decidir si se abre el PR
de `develop` a `main`. No se publica `main` sin revisión.

`[agente]` — Mover el slug a `docs/archive/`, actualizar índice, `CHANGELOG` y `BACKLOG`, y dejar solo
`mvp-cuadrillas` como antecedente histórico. La persistencia entre redespliegues sigue en B-135 y la base
pública limpia en B-136.

## Decisiones cerradas

- T0 cerrada el 2026-12-06 con vacíos explícitos; el P0 congelado se ratifica sin reabrir el alcance.
- `acceso-demo`, `competitive-release-90` y los cinco slugs de release se archivan con deuda en `BACKLOG.md`.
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
- Los pilares Agent/Trust/Optimizer/Recovery/Compliance son visión; el Optimizer es solo lectura y What-If sigue bajo bandera apagada (ADR 0007).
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

**No verificado en esta sesión:** asignación nominal de roles, matriz T-01..T-11, comparación tradicional,
comprensión con ambos perfiles, persistencia entre redespliegues (B-135), piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. Los roles nominales siguen sin asignar (vacío explícito de T0); no bloquean el cierre mínimo.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. La validación de selección sigue pendiente y puede ajustar mensajes.
4. Persistencia del despliegue: el volumen no conserva `/data` entre redespliegues; `DEMO_SEED_IF_EMPTY=true`
   re-siembra, pero el estado de la demo se pierde en cada publicación (B-135). `/api/ready` y `/api/session`
   existen y responden.
5. El alcance legal de Croma no está definido; no bloquea el P0.
6. Redes sociales no tiene responsable ni slug todavía.

## Criterios de aceptación

- [x] T0 cerrada con roles confirmados o vacío explícito (2026-12-06).
- [x] ADR 0007 aceptado con todas las banderas en `false` (2026-12-06).
- [x] ADR 0008 de voz en demo aceptado; no se presenta como función probada.
- [x] ADR de stack, canal, reinicio y despliegue aprobado (ADR 0003, 2026-12-06).
- [x] Canal real probado entre dos teléfonos: ida y vuelta OK (fecha/proveedor exactos no registrados).
- [x] Flujo de dos faenas y recuperación implementado (dominio, HTTP y E2E de UI local).
- [ ] T-01 a T-11 ejecutadas y matriz completa; deuda B-150.
- [x] Offline y sincronización demostrados en local/Docker; persistencia Railway sigue B-135.
- [x] Reinicio determinista probado desde dos estados distintos (hash `104b22b4…`).
- [x] Prototipo de contratista y trabajador con límites visibles.
- [ ] Prototipo mostrado a un contratista y un trabajador, con hallazgos agregados; deuda B-152.
- [ ] Comparación tradicional vs Yunta etiquetada como simulación; deuda B-151.
- [x] Demo de 90 segundos y pitch de 1:30 ensayados con grabación de respaldo.
- [x] Despliegue reproducible con datos sintéticos; persistencia entre redespliegues en B-135/B-136.
- [x] `seleccion-proyecto` cerrado y archivado (ADR 0005).
- [x] `acceso-demo` y `competitive-release-90` archivados con deuda en `BACKLOG.md` (B-136).
- [x] `release-passport-llm`, `croma-live-validation`, `release-core-or`, `agentes-dev` y `release-ui-qa`
  archivados; su deuda quedó en `BACKLOG.md`.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/archive/mvp-cuadrillas/HANDOFF.md.
El MVP está cerrado en su mínimo crítico; la deuda vive en BACKLOG.md: B-150 (T-01..T-11 y matriz),
B-151 (comparación tradicional), B-152 (comprensión con ambos perfiles), B-135/B-136 (Railway).
No reabras el P0 ni actives banderas de ADR 0007. No publiques main sin autorización.
```

## Referencias

- Slugs archivados: `docs/archive/acceso-demo/HANDOFF.md`, `docs/archive/competitive-release-90/HANDOFF.md`, `docs/archive/seleccion-proyecto/HANDOFF.md` y `docs/archive/release-passport-llm/`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` · MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- ADR 0003, ADR 0004, ADR 0007 y ADR 0008 en `docs/decisions/`
- Verificación del Core: `docs/archive/verificacion-core/HANDOFF.md` y `AUDITORIA.md`
- Coordinación, estrategia y mentoría: `docs/knowledge/coordinacion-cuadrillas.md`,
  `docs/knowledge/estrategia-comercial.md`, `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Propuesta funcional, contrato y proveedores: `docs/archive/mvp-cuadrillas/features/00_LEEME.md`,
  `backend/INTEGRACION_BACKEND.md` y `backend/PROVEEDORES_Y_EXTENSIONES.md`
- Guías: demo, integración de backend, publicación y validación en `docs/guides/`
- Guion de demo y pitch: [`DEMO-90S.md`](DEMO-90S.md) · Canal real: [`../../guides/canal-whatsapp-live.md`](../../guides/canal-whatsapp-live.md)
