# HANDOFF - what-if-descriptivo-economico

**Slug:** `what-if-descriptivo-economico` · **Actualizado:** `2026-12-06` · **Sesión:** PLAN inicial
**Rama / base:** `feat/what-if-descriptivo-economico` / `develop` · **Repositorio:** Yunta

## Objetivo

Preparar F08 What-If prescriptivo y F14 What-If económico como biblioteca pura, read-only y lista para
integrarse después mediante contratos aprobados. La salida debe explicar déficits y cuantificar beneficio
estimado bajo supuestos declarados, sin reservar, convocar ni mutar cupos.

## Estado actual

- **Git:** rama de trabajo creada desde `origin/develop`; árbol limpio al iniciar.
- **Documentación:** PLAN y HANDOFF creados en este slug; se usó la ruta movida de features definida por ADR 0004.
- **Decisiones:** F05 sigue siendo autoridad matemática; F08/F14 quedan como propuesta independiente del P0.
- **Pendiente inmediato:** revisión y aprobación de este plan antes de BUILD.
- **Pendiente de autorización:** OR-Tools, cualquier dependencia nueva y futura conexión al backend.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| PLAN | Completo | Alcance, reconciliación, tareas y riesgos documentados. |
| BUILD | No iniciado | No se ha escrito código ni se han ejecutado pruebas. |
| Integración backend | Bloqueada por diseño | Requiere ADR/contrato aprobado y revalidación transaccional. |

## Completado en esta sesión

- Verificación de rama, estado y últimos commits.
- Lectura de reglas, ADR 0002/0003/0004, MVP, F05/F08/F14/F15/F17 y contrato de integración.
- Creación del plan y handoff del slug independiente.

**No se tocó:** motor F05, backend, frontend, voz, MVP P0, planes ni ADR.

## Verificación real

| Verificación | Resultado |
|---|---|
| `git status --short` al iniciar | Limpio |
| Rama | `feat/what-if-descriptivo-economico` desde `origin/develop` |
| Lectura documental | Ejecutada; ruta vigente `docs/work/mvp-cuadrillas/features/` |
| Pruebas Python | No ejecutadas: BUILD aún no autorizado |

**No verificado:** implementación, optimalidad, simulaciones, integración, rendimiento y contratos runtime.

## Problemas conocidos y bloqueos

1. El nombre `optimization-engine` ya pertenece al slug F05; reutilizarlo sobrescribiría responsabilidad.
2. F08/F14 no están aprobadas por ADR para el P0; este trabajo conserva la separación por etapas de ADR 0004.

## Siguiente acción

`[manual: usuario]` — revisar este PLAN y confirmar el paso a BUILD; indicar si se mantiene backtracking
stdlib y la ruta `optimization/yunta_what_if/`.

`[agente]` — con aprobación, implementar T1 y T2 y añadir sus pruebas unitarias sin tocar el backend.

## Criterios de aceptación pendientes

- [ ] Plan aprobado explícitamente.
- [ ] Contratos F08/F14 validados contra la interfaz F05 existente.
- [ ] Pruebas de diagnóstico, simulación, economía, aislamiento y determinismo ejecutadas y registradas.
- [ ] Handoff actualizado con resultados reales antes de cualquier integración.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y este PLAN/HANDOFF. Confirma la acción manual de BUILD.
Implementa T1 y T2 en optimization/yunta_what_if/ con biblioteca estándar, sin backend ni dependencias.
Ejecuta solo pruebas realmente corridas y actualiza este HANDOFF con comandos, salida y límites.
Si el prompt y el handoff discrepan, manda el handoff.
```
