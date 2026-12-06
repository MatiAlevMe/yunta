# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** arreglo C04, acceso demo D16 y siembra en Railway
**Rama / base:** `fix/core-acceso-c04` y `docs/verificacion-siembra-railway` (locales) → `develop`; Railway despliega `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `fix/core-acceso-c04` integrada en `develop` con `merge --no-ff`. `origin/feat/backend-core` ya no
  existe. `origin/fix/core-acceso-c04` sigue publicada en `ad97666`, sin contenido propio: borrarla requiere autorización.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. No se reabre por los
  blueprints v5–v8.
- **Selección:** `seleccion-proyecto` archivado el 2026-12-06 sin evidencia consolidada (ADR 0005); B-002 y B-010 abiertos.
- **Implementación:** stack decidido en el ADR 0003 (Python 3.14 + FastAPI, React + Vite, SQLite,
  WhatsApp, PWA, Railway con respaldo Fly.io). Railway sirve el Core de `develop` (cerrado READY en
  `backend-core`); demo sembrada con `DEMO_ACCESS_CODE` (D16); el frontend sigue en `app/web` (mock); no hay canal.
- **Documentación:** la propuesta funcional ampliada (`features/`) y la integración de backend
  (`backend/`) viven en este slug; no son ADR ni alcance aprobado (ADR 0004).
- **Roles:** se definen en T0. Tomás es candidato a Product Owner por acceso y contexto; no está confirmado.
- **Voz:** `develop` contiene `voice/` (Python/ElevenLabs) integrado antes del ADR. Según D23 es un extra
  opcional apagado por defecto, usado solo como biblioteca; su router sin autenticación no se monta.
- **Fuentes:** la transcripción privada disponible se revisó completa fuera de Git; audio y DOCX quedan
  fuera. v7 y v8 están rotulados como propuestas no vigentes. Los cinco pilares se documentan como visión.
- **Prototipo:** vistas de contratista, trabajador, terreno y zona futura en `app/web` (modo mock); pendiente
  recorrido manual y conexión HTTP.
- **Pendiente de autorización:** publicación de cuentas o contenidos.

## Completado en esta sesión

- Revisión del Core frente al slug archivado `backend-core`; se corrigen dos brechas:
  - **C04** (`870fdb5`): dos aceptaciones simultáneas de faenas superpuestas ya no se confirman ambas;
    `accept()` revisa el solape dentro de `write_tx` y deja la oferta en `SUPERSEDED`.
  - **D16** (`ae61dcf`): códigos `X-Demo-Access` derivados de `DEMO_ACCESS_CODE` (≥ 16 caracteres, sin
    defecto); sin `DEMO-C`/`DEMO-W0x`. `DEMO_SEED_IF_EMPTY` siembra solo base vacía (`siembra_demo`).
- No se integra `backup/docs-backend-core-5c58946`: mueve `features/` a `knowledge/` y crea un plan en
  `plans/` (contra ADR 0004 D3 y la decisión 2 del PLAN archivado), reabre `work/backend-core/` y
  `git merge-tree` contra `develop` da 24 conflictos.

**Variables de Railway:** `DEMO_ACCESS_CODE` y `DEMO_SEED_IF_EMPTY=true`, configuradas por el usuario.
**No se tocó:** frontend, canal, Meta, Fly.io ni marca.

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

`[agente]` — Tras el próximo redespliegue, confirmar persistencia (`arranques` 2, mismo `primer_arranque`,
`siembra_demo` en `BASE_CON_DATOS`); luego conectar el frontend por HTTP (`docs/guides/integracion-backend.md`) y preparar T2 contra el puerto de canal.

## Decisiones cerradas

- Cerrar `seleccion-proyecto` sin evidencia consolidada y ejecutar el MVP en este slug (ADR 0005).
- Congelar el P0 del ADR 0002: dos faenas, 8–10 trabajadores sintéticos, texto real, aceptación, no viaje,
  cancelación, recuperación, panel, histórico y captura offline.
- Usar datos sintéticos y etiquetar la comparación como simulación.
- No contratos, pagos, nómina, ERP, ranking, audio ni *What-If* en el P0.
- Prototipo con contratista y trabajador; zona futura separada, rotulada “no implementado / sin validez”.
- La aceptación es operacional, no contrato ni consentimiento legal.
- `NO_ASISTIO` requiere revisión humana; falta de respuesta no equivale a inasistencia.
- Sin sello, índice, scoring ni prioridad por historial. Trust real requiere ADR, fuente, corrección, apelación
  y revisión legal.
- Croma es evaluación candidata no bloqueante, no certificación ni dependencia del P0.
- v7 y v8 no amplían el alcance. Se rescatan matriz afirmación–evidencia, congelamiento de funciones no
  probadas, timebox de canal y reinicio determinista seguro.
- La transcripción cruda, el audio y los datos sensibles no se incorporan a Git.
- Los pilares Agent/Trust/Optimizer/Recovery/Compliance son mapa de visión para el producto. El motor
  matemático experimental del Optimizer existe en `optimization/`, pero no está integrado al Core ni
  habilita convocatorias.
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
| `pytest -q` en `app/backend`, rama y `develop` integrada (Python 3.14.6, SQLite 3.50.4) | 92 pasan; aviso de obsolescencia de Starlette; OpenAPI local con 13 rutas |
| `yunta.demo reset --yes` y `smoke` en `demo.sqlite` temporal | Con secreto: 10 sesiones, smoke OK y el código no aparece en la salida; sin secreto: aviso, 0 sesiones, smoke OK |
| Uvicorn y Docker locales | Uvicorn: `arranques` 1 → 2, mismo `primer_arranque`, salida HTTPS a Meta (HTTP 400). Docker local no verificado (apagado); la imagen compila en Railway |
| Railway, puerta D22, 2026-12-06 04:13–04:24 UTC | `--host ::` daba 502; con `0.0.0.0` (`8d2138e`, `b5d3bdc`) 200, Python 3.14.10, SQLite 3.46.1, `arranques` conservados y salida HTTPS true. **Puerta D22 aprobada** |
| Railway desde `develop` (cabeza `03b87dc` al verificar), 06:53:03 UTC | `/api/salud` 200; 4 migraciones aplicadas sobre el volumen; `arranques` 7 con el mismo `primer_arranque` (04:11:46); salida HTTPS true (HTTP 400); `/openapi.json` 12 rutas y `/docs` 200; `/api/faenas` 401 sin código y con `DEMO-C`; `/api/voice/x` y `/api/ready` 404 |
| Railway con `c9eb64c`, 07:24 UTC, sin variables demo | `/api/salud` 200, `siembra_demo` `DESACTIVADA`, `arranques` 12 con `primer_arranque` 04:11:46; `/openapi.json` 13 rutas; `/docs` 200 |
| Railway con variables demo, 07:34 UTC | `siembra_demo` `SEMBRADA`; `/docs` 200; `/` 404 (sin ruta raíz). `arranques` 1 y migraciones aplicadas a las 07:34:28: arrancó con una base nueva; causa no confirmada (volumen o `DATABASE_PATH`) |
| gitleaks 8.30.1 y datos personales | Sin hallazgos (una constante de prueba pasó a baja entropía); sin contactos ni documentos |

**No verificado:** roles, canal, recorrido del núcleo en Railway, prototipo, demo, Croma, validación, piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; T0 es la primera puerta.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. Railway arrancó con base nueva al aplicar las variables: persistencia de `/data` sin confirmar; faltan `/api/ready`, `/api/session`.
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
- [ ] Flujo de dos faenas y recuperación implementado.
- [ ] T-01 a T-11 ejecutadas o limitación registrada.
- [ ] Offline y sincronización demostrados.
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
