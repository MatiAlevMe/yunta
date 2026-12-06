# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06` · **Sesión:** ADR 0003 de arquitectura aceptado
**Rama / base:** `docs/adr-0003-arquitectura` → `develop`; código en `feat/mvp-cuadrillas` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** documentación integrada y publicada en `develop`; no hay rama de código ni implementación.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. No se reabre por los
  blueprints v5–v8.
- **Selección:** `seleccion-proyecto` sigue activo hasta completar evidencia, formularios y canal.
- **Implementación:** stack decidido en el ADR 0003 (Python 3.14 + FastAPI, React + Vite, SQLite,
  WhatsApp, PWA, Railway con respaldo Fly.io). Aún no hay código, dependencias ni despliegue.
- **Roles:** se definen en T0. Tomás es candidato a Product Owner por acceso y contexto; no está confirmado.
- **Voz:** `develop` contiene `voice/` (Python/ElevenLabs) integrado antes del ADR. Según D23 es un extra
  opcional apagado por defecto, usado solo como biblioteca; su router sin autenticación no se monta.
- **Fuentes:** la transcripción privada disponible se revisó completa fuera de Git; audio y DOCX quedan
  fuera. v7 y v8 están rotulados como propuestas no vigentes. Los cinco pilares se documentan como visión.
- **Prototipo:** requerido para contratista y trabajador; aún no existe. La zona futura de boletas,
  liquidaciones, facturas, trámites y verificación se muestra separada y sin validez.
- **Pendiente de autorización:** despliegue público y publicación de cuentas o contenidos.

## Completado en esta sesión

- ADR 0003 redactado con D1–D23, fuentes primarias leídas el 2026-12-06 y supuestos separados.
- Aprobado por Matías; enlazado desde `PROJECT_CONTEXT.md` y el índice de decisiones; B-004 cerrado.
- Hosting comparado (Railway, Fly.io, Render, Google Cloud, AWS) con páginas oficiales.

**No se tocó:** código, dependencias, cuentas de proveedores, canal, despliegue, marca ni validación.

## Próxima reunión del equipo

Objetivo: convertir el P0 documentado en responsabilidades y decisiones ejecutables.

1. Revisar el `HANDOFF.md` y el `PLAN.md`; confirmar que el P0 congelado es el alcance común.
2. Confirmar Product Owner, roles, disponibilidad, reemplazos y propiedad de archivos/slugs.
3. Confirmar quién verifica los 5 teléfonos en Meta y qué teléfono usa el encargado en `/terreno`.
4. Elegir fecha, audiencia y formato de demo y pitch.
5. Definir evidencia mínima para cerrar `seleccion-proyecto` y quién la consigue.
6. Confirmar el alcance acotado de Croma, su revisión y que no bloquea el P0.
7. Asignar responsable del prototipo y acordar fidelidad, pantallas y guion de prueba.

## Siguiente acción

`[manual: usuario]` — Ejecutar T0: revisar este handoff y el `PLAN.md`; confirmar PO, roles, disponibilidad,
insumos del ADR, fecha de demo y responsables. Dejar en este archivo el acta breve con acuerdos, vacíos y
próxima revisión.

`[agente]` — En `feat/mvp-cuadrillas` desde `develop`: puerta de Railway de 20 min y esqueleto de `app/`
según el ADR 0003, pidiendo autorización antes de instalar cada grupo de dependencias.

## Decisiones cerradas

- Mantener `seleccion-proyecto` activo y ejecutar el MVP en este slug.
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
- Los pilares Agent/Trust/Optimizer/Recovery/Compliance son mapa de visión, no módulos aprobados.
- Arquitectura, stack, canal, reinicio, voz opcional y hosting: ADR 0003 (D1–D23).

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
| Alcance | P0 documentado contra ADR 0002, MVP y decisiones confirmadas |
| Fuente de mentoría | Transcripción completa disponible revisada fuera de Git; sin incorporarla |
| Blueprints | v7 y v8 rotulados como propuestas no vigentes |
| Pilares | Documentados como visión acotada, sin arquitectura ni módulos nuevos |
| Límites de documentos | `PLAN.md` 299/300; `HANDOFF.md` dentro de 175 |
| Enlaces y rutas Markdown | 10 archivos modificados revisados; 0 destinos relativos rotos |
| Datos personales | Sin transcripción, contactos, documentos ni respuestas; fuentes privadas no trackeadas |
| gitleaks 8.30.1 `git` (41 commits) y `dir`, 2026-12-06 | Sin hallazgos |
| `git diff --check` | OK |
| Integración | Merge documental en `develop` y publicación en `origin/develop` |
| Aplicación/build | No aplica: cambio documental; no hay código |

**No verificado:** roles, stack, canal, prototipo, demo, despliegue, Croma, validación, piloto, marca e
impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; T0 es la primera puerta.
2. ADR 0003 aceptado; dependencias y cuentas (Meta, Railway, `cloudflared`) requieren autorización en el momento.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. No hay código, fixtures, demo ni entorno desplegado.
6. El alcance legal de Croma no está definido.
7. Redes sociales no tiene responsable ni slug todavía.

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
- [ ] `seleccion-proyecto` cerrado y archivado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md, docs/work/mvp-cuadrillas/HANDOFF.md y PLAN.md. Después revisa ADR 0002,
la especificación del MVP, docs/knowledge/coordinacion-cuadrillas.md,
docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md, docs/guides/demo.md y
docs/guides/validacion-usuarios.md.

Acción manual: ejecutar T0 y registrar en el handoff PO, roles, acuerdos, vacíos y próxima revisión.
Acción de agente: según el ADR 0003, puerta de Railway y esqueleto de app/ con autorización de dependencias.

Mantén el P0 congelado. No incorpores audio, transcripción, documentos legales, Trust real, Croma,
evaluación, ranking, What-If, swipe, redes ni alcance internacional operativo. No declares validado el canal,
el mercado ni el impacto sin evidencia. Si el prompt y el handoff discrepan, manda el handoff. Confirma la
acción manual antes de ejecutar.
```

## Referencias

- Plan y tareas: `PLAN.md`
- Arranque y reparto: `ARRANQUE.md`
- Roles y cobertura: `ROLES.md`
- Recursos de hackathon: `RECURSOS.md`
- Selección activa: `docs/work/seleccion-proyecto/HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Coordinación y pilares: `docs/knowledge/coordinacion-cuadrillas.md`
- Estrategia comercial: `docs/knowledge/estrategia-comercial.md`
- Mentoría y comparativa: `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Demo: `docs/guides/demo.md`
- Publicación: `docs/guides/publicacion-segura.md`
- Validación: `docs/guides/validacion-usuarios.md`
