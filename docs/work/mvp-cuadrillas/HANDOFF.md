# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** despliegue de `develop` en Railway
**Rama / base:** `develop`; Railway despliega `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** `feat/mvp-cuadrillas` integrada en `develop` y ya ausente de `origin`; Railway sigue a `develop`.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. No se reabre por los
  blueprints v5–v8.
- **Selección:** `seleccion-proyecto` archivado el 2026-12-06 sin evidencia consolidada (ADR 0005); B-002 y B-010 abiertos.
- **Implementación:** stack decidido en el ADR 0003 (Python 3.14 + FastAPI, React + Vite, SQLite,
  WhatsApp, PWA, Railway con respaldo Fly.io). Railway sirve el Core de `develop` (cerrado READY en
  `backend-core`) sin datos de demo; el frontend sigue en `app/web` (mock); no hay canal.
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

- Railway pasó de `feat/mvp-cuadrillas` (borrada de `origin`) a `develop`, mismo volumen `/data`.
- Simulación previa: `develop` migró dos veces una copia de la base de la fase 1 sin perder datos.
- Sin datos de demo en Railway a propósito: los códigos de `X-Demo-Access` son fijos y públicos.

**No se tocó:** código, variables de Railway, frontend, canal, Meta, Fly.io, marca ni validación.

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

`[manual: usuario]` — Ejecutar T0: revisar este handoff y el `PLAN.md`; confirmar PO, roles, disponibilidad,
insumos del ADR, fecha de demo y responsables. Dejar en este archivo el acta breve con acuerdos, vacíos y
próxima revisión.

`[agente]` — El núcleo (T3–T5) vive en `docs/archive/backend-core/HANDOFF.md`, cerrado READY. En este
slug: conectar el frontend por HTTP según `docs/guides/integracion-backend.md` y preparar la prueba T2
de WhatsApp contra el puerto de canal.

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
| `pytest -q tests` local (Python 3.14.6, SQLite 3.50.4) | 3 pasan; aviso de obsolescencia de Starlette |
| Uvicorn local | `arranques` 1 → 2 con el mismo `primer_arranque`; salida HTTPS a Meta con HTTP 400 |
| Build Docker local | No verificado (Docker Desktop apagado); la imagen sí compiló en Railway |
| Railway con `--host ::`, 2026-12-06 04:13–04:19 UTC | `/api/salud` → 502 “Application failed to respond” |
| Railway con `0.0.0.0` (`8d2138e`), 04:21:56 UTC | 200; Python 3.14.10, SQLite 3.46.1; `arranques` 2 con `primer_arranque` del despliegue de 04:11:46; `salida_https.alcanzable` true (HTTP 400) |
| Railway tras redesplegar (`b5d3bdc`), 04:24:10 UTC | 200; `arranques` 3, mismo `primer_arranque`; salida HTTPS true (HTTP 400). **Puerta D22 aprobada**; corte breve sin respuesta durante el cambio |
| Railway desde `develop` (cabeza `03b87dc` al verificar), 06:53:03 UTC | `/api/salud` 200; 4 migraciones aplicadas sobre el volumen; `arranques` 7 con el mismo `primer_arranque` (04:11:46); salida HTTPS true (HTTP 400); `/openapi.json` 12 rutas y `/docs` 200; `/api/faenas` 401 sin código y con `DEMO-C`; `/api/voice/x` y `/api/ready` 404 |
| gitleaks 8.30.1 (41 commits, árbol y cambios preparados) | Sin hallazgos |
| Datos personales | Sin contactos, documentos ni respuestas; fuentes privadas no trackeadas |

El valor `arranques = 1` no se pudo leer por HTTP (502); se infiere del `primer_arranque` conservado.

**No verificado:** roles, canal, recorrido del núcleo en Railway, prototipo, demo, Croma, validación,
piloto, marca e impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; T0 es la primera puerta.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. El Core en Railway aún no sirve para la demo: sin datos; acceso con códigos fijos y públicos (el PLAN
   de `backend-core` pedía secreto de entorno, D16); faltan `/api/ready`, `/api/session` y otras de §8.1.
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

Acción manual: ejecutar T0 y registrar en el handoff PO, roles, acuerdos, vacíos y próxima revisión.
Acción de agente: preparar T2 (WhatsApp) contra el puerto de canal; el núcleo vive en backend-core.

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
