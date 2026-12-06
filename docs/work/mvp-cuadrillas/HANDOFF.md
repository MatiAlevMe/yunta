# HANDOFF — mvp-cuadrillas

> Máximo ~175 líneas. No es bitácora.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05` · **Sesión:** alcance congelado, fuentes y documentación
**Rama / base:** `docs/mvp-cuadrillas-alcance` desde `develop` · **Repositorio:** `yunta`

## Objetivo

Implementar el P0 de coordinación de cupos con dos faenas, datos sintéticos, canal real de texto,
aceptación, cancelación y recuperación; entregar un prototipo para contratista y trabajador, demo de 90
segundos, pitch de 1:30 y despliegue reproducible. Audio, evaluación, verificación real, Croma como
dependencia, back office legal y redes sociales quedan fuera.

## Estado actual

- **Git:** rama local `docs/mvp-cuadrillas-alcance` creada desde `develop`; cambio documental atómico, sin
  push ni integración. No hay rama de código ni implementación.
- **Producto:** P0 congelado conforme al ADR 0002 y a la especificación del MVP. No se reabre por los
  blueprints v5–v8.
- **Selección:** `seleccion-proyecto` sigue activo hasta completar evidencia, formularios y canal.
- **Implementación:** no hay código, stack, repositorio desplegado ni rol definitivo.
- **Roles:** se definen en T0. Tomás es candidato a Product Owner por acceso y contexto; no está confirmado.
- **Fuentes:** la transcripción privada disponible se revisó completa fuera de Git; audio y DOCX quedan
  fuera. v7 y v8 están rotulados como propuestas no vigentes. Los cinco pilares se documentan como visión.
- **Prototipo:** requerido para contratista y trabajador; aún no existe. La zona futura de boletas,
  liquidaciones, facturas, trámites y verificación se muestra separada y sin validez.
- **Pendiente de autorización:** push, integración, despliegue público y publicación de cuentas o contenidos.

## Completado en esta sesión

- P0 congelado y precisado contra ADR 0002, especificación, mentoría y pilares.
- Transcripción privada revisada sin incorporarla; atribuciones y límites corregidos.
- v8 rotulado como propuesta no vigente; prácticas útiles incorporadas al plan.
- Documentación, backlog, guías, `PLAN.md`, `HANDOFF.md` e índice actualizados.

**No se tocó:** código, stack, dependencias, canal, despliegue, marca, precios ni validación de mercado.

## Próxima reunión del equipo

Objetivo: convertir el P0 documentado en responsabilidades y decisiones ejecutables.

1. Revisar el `HANDOFF.md` y el `PLAN.md`; confirmar que el P0 congelado es el alcance común.
2. Confirmar Product Owner, roles, disponibilidad y reemplazos.
3. Acordar lenguaje, framework, persistencia, proveedor de canal, reinicio y hospedaje como insumos del ADR.
4. Elegir fecha, audiencia y formato de demo y pitch.
5. Definir evidencia mínima para cerrar `seleccion-proyecto` y quién la consigue.
6. Confirmar el alcance acotado de Croma, su revisión y que no bloquea el P0.
7. Asignar responsable del prototipo y acordar fidelidad, pantallas y guion de prueba.

## Siguiente acción

`[equipo]` — Revisar juntos este handoff y el `PLAN.md`; ejecutar T0 y registrar roles, PO, acuerdos y vacíos
en este archivo. La revisión documental es la acción manual inmediata.

`[PO por confirmar]` — Coordinar la evidencia que falta para cerrar `seleccion-proyecto`: formularios,
conversaciones, límites y continuidad.

`[responsable técnico por confirmar]` — Después de T0, escribir el ADR de arquitectura, stack, persistencia,
canal, reinicio y despliegue. No agregar dependencias antes de aprobarlo.

`[canal por confirmar]` — Probar oferta, aceptación y cancelación entre dos teléfonos con timebox y fallback
declarado. No prometer el canal hasta tener evidencia.

`[prototipo por confirmar]` — Preparar vistas de contratista y trabajador y probarlas con una persona de cada
perfil, sin presentar módulos futuros como funciones reales.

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

## Decisiones pendientes

- Product Owner y roles definitivos.
- Stack, persistencia, canal, reinicio y despliegue.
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
| `gitleaks detect --no-git` | Sin hallazgos |
| `git diff --check` | OK |
| Aplicación/build | No aplica: cambio documental; no hay código |

**No verificado:** roles, stack, canal, prototipo, demo, despliegue, Croma, validación, piloto, marca e
impacto.

## Problemas conocidos y bloqueos

1. No hay roles ni Product Owner confirmados; T0 es la primera puerta.
2. No hay ADR de stack; no se debe iniciar código sin él.
3. El canal real no está probado.
4. La validación de selección sigue pendiente y puede ajustar mensajes.
5. No hay código, fixtures, demo ni entorno desplegado.
6. El alcance legal de Croma no está definido.
7. Redes sociales no tiene responsable ni slug todavía.
8. La rama documental requiere revisión del equipo antes de integrarse.

## Criterios de aceptación pendientes

- [ ] Roles y Product Owner confirmados y registrados.
- [ ] ADR de stack, canal, reinicio y despliegue aprobado.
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

Retoma por T0: revisar este handoff con el equipo, confirmar PO y roles, y registrar la decisión.
Después de T0, escribir el ADR de arquitectura y stack antes de cualquier código.

Mantén el P0 congelado. No incorpores audio, transcripción, documentos legales, Trust real, Croma,
evaluación, ranking, What-If, swipe, redes ni alcance internacional operativo. No declares validado el canal,
el mercado ni el impacto sin evidencia. Si este prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Plan y tareas: `PLAN.md`
- Selección activa: `docs/work/seleccion-proyecto/HANDOFF.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Coordinación y pilares: `docs/knowledge/coordinacion-cuadrillas.md`
- Estrategia comercial: `docs/knowledge/estrategia-comercial.md`
- Mentoría y comparativa: `docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md`
- Demo: `docs/guides/demo.md`
- Publicación: `docs/guides/publicacion-segura.md`
- Validación: `docs/guides/validacion-usuarios.md`
