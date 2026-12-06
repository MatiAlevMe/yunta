# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** integración de motores y full-stack HTTP en Railway
**Rama / base:** `feat/engines-railway-integration` → `develop`; Railway despliega `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `develop` en `48f05e6`, sincronizado con `origin/develop`; las ramas de esta integración ya están fusionadas. `origin` solo conserva `main`, `develop` y una rama de trabajo pendiente de limpieza.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. Motores F05/F07/F08/F14/F09/F13/F10 integrados en solo lectura sobre cupos.
- **Implementación:** stack ADR 0003. `Dockerfile` multi-stage (`VITE_API_MODE=http`, `optimization/` copiado, `WEB_DIST=/srv/web`) sirve API, motores, `/api/demo/*` y SPA.
- **Recorrido demostrable:** seis usuarios demo permiten completar Faena A (3 cupos), dejar a W04 en
  espera, cancelar, recuperar y aceptar la vacante solo con la UI. El E2E local recorre además offline
  con IndexedDB, revisor y el `429` del login.
- **Completado en esta sesión:** migración `005_extensions.sql`, adaptadores `yunta/engines/`, rutas `/api/ready`, `/api/session`, `/api/workers*`, `/api/faenas/{id}/recover`, `/api/faenas/{id}/roster.csv`, `/api/assignments/{id}/waitlist`, `/api/arrivals`, `/api/optimization/*`, `/api/scenarios*`, `/api/evidence*`, `/api/proof*`, `/api/evaluations*`, `/api/trust-card*`.
- **Pendiente de autorización:** push a `main`, borrado de ramas remotas, publicación de cuentas o contenidos.

## Próxima reunión del equipo

Objetivo: convertir el P0 documentado en responsabilidades y decisiones ejecutables.

1. Revisar el `HANDOFF.md` y el `PLAN.md`; confirmar que el P0 congelado es el alcance común.
2. Confirmar Product Owner, roles, disponibilidad, reemplazos y propiedad de archivos/slugs.
3. Confirmar quién verifica los 5 teléfonos en Meta y qué teléfono usa el encargado en `/terreno`.
4. Elegir fecha, audiencia y formato de demo y pitch.
5. Acordar cómo se consolidará la validación pendiente (B-002 y B-010), ya fuera de `seleccion-proyecto`.
6. Confirmar el alcance acotado de Croma, su revisión y que no bloquea el P0.
7. Asignar responsable del prototipo y acordar fidelidad, pantallas y guion de prueba.

## Siguiente acción

`[manual: usuario]` — En Railway, revisar que el volumen esté montado en `/data` y que `DATABASE_PATH` sea
`/data/demo.sqlite`. Después, ejecutar T0 (ver «Próxima reunión»).

`[agente]` — Mantener la matriz de afirmación y evidencia al día con lo que el despliegue y la suite
demuestran; el canal real y la interfaz tienen responsables fuera de este slug. El frontend ya opera por
HTTP y la persistencia entre despliegues quedó registrada como pendiente (B-135).

## Decisiones cerradas

- Cerrar `seleccion-proyecto` sin evidencia consolidada y ejecutar el MVP en este slug (ADR 0005).
- Congelar el P0 del ADR 0002: dos faenas, 8–10 trabajadores sintéticos, texto real, aceptación, no viaje,
  cancelación, recuperación, panel, histórico y captura offline.
- Usar datos sintéticos y etiquetar la comparación como simulación.
- No contratos, pagos, nómina, ERP, ranking ni *What-If* en el P0.
- La voz queda habilitada en el entorno de demo por [`ADR 0008`](../../decisions/0008-voz-habilitada-en-demo.md);
  no se presenta como función de la demo mientras B-124 siga abierto.
- Prototipo con contratista y trabajador; zona futura separada, rotulada “no implementado / sin validez”.
- La aceptación es operacional, no contrato ni consentimiento legal.
- `NO_ASISTIO` requiere revisión humana; falta de respuesta no equivale a inasistencia.
- Sin sello, índice, scoring ni prioridad por historial. Trust real requiere ADR, fuente, corrección, apelación
  y revisión legal.
- Croma es evaluación candidata no bloqueante, no certificación ni dependencia del P0.
- v7 y v8 no amplían el alcance. Se rescatan matriz afirmación–evidencia, congelamiento de funciones no
  probadas, timebox de canal y reinicio determinista seguro.
- La transcripción cruda, el audio y los datos sensibles no se incorporan a Git.
- Los pilares Agent/Trust/Optimizer/Recovery/Compliance son mapa de visión para el producto. Los motores
  matemáticos de `optimization/` están integrados en el Core detrás de banderas apagadas por defecto
  (ADR 0007, propuesto): las convocatorias optimizadas requieren `OPTIMIZED_WAVES_ENABLED=true` y la
  aplicación de escenarios, `WHAT_IF_APPLY_ENABLED=true`.
- Arquitectura, stack, canal, reinicio, voz opcional y hosting: ADR 0003 (D1–D23).
- La visión ampliada es hoja de ruta por etapas, no alcance: ADR 0004. Sus especificaciones viven en el
  slug y no autorizan implementar fuera del P0.

## Decisiones pendientes

- Product Owner y roles definitivos.
- Fecha, audiencia y formato de demo y pitch.
- Casos de uso legales de Croma y necesidad de revisión externa.
- Responsable, herramienta y fidelidad del prototipo.
- Evidencia mínima para cerrar selección.
- Futuro slug de lanzamiento y redes.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q` completo (`app/backend/tests`, `optimization/tests`, `tests/test_voice.py -k "not live"`, Python 3.14.5) | **164 passed**, 3 deselected (live), 29 subtests passed |
| `pytest -q tests` desde `app/backend` con `PYTHONPATH=""` | **108 passed** (`ensure_optimization_on_path()` verificado) |
| `app/web` (`npm run typecheck && VITE_API_MODE=http npm run build`) | Exit 0 |
| `yunta.demo reset --yes`, `smoke` e `inspect` + `voice_smoke` + `compileall` | Exit 0 (`{"estado": "OK", "violaciones": []}`) |
| Railway previo a esta integración (`https://yunta-production.up.railway.app/`) | `/api/salud` 200 (Python 3.14.10, SQLite 3.46.1, 4 migraciones, `SEMBRADA`, egress OK), `/api/voice/health` 404, `/` 200 |
| Playwright local 2026-12-06 (build HTTP + Uvicorn) | **15 pasos OK**: login, dos faenas, cuatro ofertas, tres confirmaciones, W04 en espera, cancelación, recuperación, aceptación de W04, offline/IndexedDB, sync única, revisor y `429` |
| Ensayo mecánico de repetibilidad 2026-12-06 | Dos corridas E2E desde bases sucias distintas; `reset` converge al hash `104b22b4…` y ambas terminan OK (16 s y 14 s) |
| Smoke del deploy 2026-12-06 | `/`, `/api/salud` y `/api/ready` 200; `/api/auth/me` y `/api/demo/dashboard` 401; reset y voz 404; formulario de login renderiza sin errores JS |
| Docker build + contenedor 2026-12-06 (volumen `/data`) | Build `VITE_API_MODE=http` OK; siembra y 6 migraciones; `/` 200; E2E de 15 pasos OK contra el contenedor |
| Smoke del despliegue 2026-12-06 11:23 | `/`, `/api/salud` y `/api/ready` 200; **8 migraciones**; `siembra_demo: SEMBRADA`; `auth_demo: OK`; canal `twilio_whatsapp` en `configured_awaiting_live_smoke`; voz `configured_not_probed` |
| Incidente 502 del 2026-12-06 08:10 | El cargador de `.env` de `af7bcf3` usaba `parents[3]` y fallaba con `IndexError` en `/srv/yunta/config.py`; el contenedor no arrancaba. Corregido en `a26b9d3` y publicado en `develop`; el servicio volvió a 200 |
| Persistencia tras el redespliegue 11:23 | Base recreada: `arranques: 1` y `primer_arranque` igual al arranque del contenedor. El volumen no conserva `/data` entre despliegues; `DEMO_SEED_IF_EMPTY` vuelve a sembrar |

**No verificado:** roles, canal, recorrido del núcleo en Railway, prototipo, demo, Croma, validación, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; T0 es la primera puerta.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. Persistencia del despliegue: tras el redespliegue del 2026-12-06 11:23 la base volvió a nacer
   (`arranques: 1`, `primer_arranque` igual al arranque). El volumen no está conservando `/data` entre
   despliegues; `DEMO_SEED_IF_EMPTY=true` re-siembra, pero el estado de la demo se pierde en cada
   publicación (B-135). `/api/ready` y `/api/session` existen y responden.
6. El alcance legal de Croma no está definido.
7. Redes sociales no tiene responsable ni slug todavía.
8. La CLI de Railway (`@railway/cli` 5.77.2, global por npm) la bloquea el Control de aplicaciones de
   Windows; no se intenta evitar. Se opera desde el panel web. `flyctl` podría chocar igual (no probado).
9. Railway avisa que el plan gratis no admite dominios propios y mostró el servicio “Sleeping”: la
   cuenta podría estar en Free y no en Trial como asume D22. No confirmado.

## Criterios de aceptación pendientes

- [ ] Roles y Product Owner confirmados y registrados.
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

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md y PLAN.md. Después revisa ADR 0002,
la especificación del MVP, docs/knowledge/coordinacion-cuadrillas.md,
docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md, docs/guides/demo.md y
docs/guides/validacion-usuarios.md.

Acción manual: revisar volumen `/data` y `DATABASE_PATH` en Railway; luego T0 (PO, roles, acuerdos, vacíos).
Acción de agente: confirmar persistencia en Railway, conectar el frontend y preparar T2 contra el puerto de canal.

Mantén el P0 congelado. No incorpores audio, transcripción, documentos legales, Trust real, Croma,
evaluación, ranking, What-If, swipe, redes ni alcance internacional operativo. No declares validado el canal,
el mercado ni el impacto sin evidencia. Si el prompt y el handoff discrepan, manda el handoff. Confirma la
acción manual antes de ejecutar.
```

## Referencias

- Plan y tareas: `PLAN.md` · Núcleo archivado: `docs/archive/backend-core/HANDOFF.md`
- Reparto, roles y recursos: `ARRANQUE.md`, `ROLES.md`, `RECURSOS.md`
- Selección archivada: `docs/archive/seleccion-proyecto/HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` · MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md` · ADR 0004: `docs/decisions/0004-alcance-ampliado-por-etapas.md`
- Coordinación, estrategia y mentoría: `docs/knowledge/coordinacion-cuadrillas.md`,
  `docs/knowledge/estrategia-comercial.md`, `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Propuesta funcional: `docs/work/mvp-cuadrillas/features/00_LEEME.md`
- Contrato de backend: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Proveedores y extensiones: `docs/work/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- Guías: demo, integración de backend, publicación y validación en `docs/guides/`
- Guion de demo y pitch: [`DEMO-90S.md`](DEMO-90S.md) · Canal real: [`../../guides/canal-whatsapp-live.md`](../../guides/canal-whatsapp-live.md)
