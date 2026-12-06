# HANDOFF - what-if-descriptivo-economico

**Slug:** `what-if-descriptivo-economico` · **Actualizado:** `2026-12-06` · **Sesión:** revisión del PLAN
**Rama / base:** `feat/what-if-descriptivo-economico` / `develop` · **Repositorio:** Yunta

## Objetivo

Preparar F08 What-If prescriptivo y F14 What-If económico como biblioteca pura, read-only y lista para
integrarse después mediante contratos aprobados. La salida debe explicar déficits y cuantificar beneficio
estimado bajo supuestos declarados, sin reservar, convocar ni mutar cupos.

## Estado actual

- **Git:** rama de trabajo creada desde `origin/develop`; árbol limpio al iniciar.
- **Documentación:** PLAN revisado tras el rechazo de la primera versión. Define el contrato F08/F14,
  reglas de cálculo, tratamiento de incertidumbre y criterios para el ensayo de integración.
- **Decisiones:** F05 sigue siendo autoridad matemática; F08/F14 quedan como propuesta independiente del P0.
- **Pendiente inmediato:** revisión y aprobación de este plan antes de BUILD.
- **Pendiente de autorización:** OR-Tools, cualquier dependencia nueva y futura conexión al backend.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| PLAN | Revisado, pendiente de aprobación | Incluye casos adversariales y contrato de consumo. |
| BUILD | Pendiente | El paquete F08/F14 de este slug aún no existe. |
| Integración backend | Etapa futura | El registro de capacidades del Core actual no declara puertos F08/F14. |

## Completado en esta sesión

- Verificación de rama, estado y últimos commits.
- Lectura de reglas, ADR 0002/0003/0004, MVP, F05/F08/F14/F15/F17 y contrato de integración.
- Revisión de `Snapshot`, `Plan`, códigos de exclusión, cotas de F05 y puertos del Core.
- Definición de una simulación verificable con traslado compartido, pérdida local visible y economía
  condicionada al estado de cobertura. Se añadió la prueba de contrato como puerta de entrega.

**No se tocó:** motor F05, backend, frontend, voz, MVP P0, planes ni ADR.

## Verificación real

| Verificación | Resultado |
|---|---|
| `git status --short` al iniciar | Limpio |
| Rama | `feat/what-if-descriptivo-economico` desde `origin/develop` |
| Lectura documental | Ejecutada; ruta vigente `docs/work/mvp-cuadrillas/features/` |
| `python -m pytest optimization/tests -q` | Python 3.10.11 devolvió `No module named pytest`. La suite no arrancó. |
| Intérpretes alternativos con el mismo comando | 3.12, 3.13 y 3.14.5 devolvieron `No module named pytest`. |

**No verificado:** implementación, optimalidad, simulaciones, integración, rendimiento y contratos runtime.

## Problemas conocidos y bloqueos

1. El nombre `optimization-engine` ya pertenece al slug F05; reutilizarlo sobrescribiría responsabilidad.
2. El snapshot F05 agrupa compromisos fijos. Confirmaciones, reservas y respuestas requieren evidencia
   de la misma lectura operacional; si falta, la proyección debe mostrar información parcial.
3. El ensayo local de contrato y la conexión efectiva al Core son verificaciones distintas. Este
   último paso requiere habilitación y mapeo en un cambio futuro del backend.

## Siguiente acción

`[manual: usuario]` — aprobar esta revisión del PLAN para abrir BUILD.

`[agente]` — con aprobación, ejecutar T1–T7 en orden y documentar los resultados reales del ensayo
de contrato y de la suite de regresión, según el entorno disponible.

## Criterios de aceptación pendientes

- [ ] Plan aprobado explícitamente.
- [ ] Contratos F08/F14 validados contra la interfaz F05 existente.
- [ ] Pruebas de diagnóstico, simulación, economía, aislamiento y determinismo ejecutadas y registradas.
- [ ] Handoff actualizado con resultados reales antes de cualquier integración.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y este PLAN/HANDOFF. Confirma la acción manual de BUILD.
Implementa T1–T7 en optimization/yunta_what_if/ con biblioteca estándar.
Usa el backend únicamente como referencia de contrato.
Ejecuta solo pruebas realmente corridas y actualiza este HANDOFF con comandos, salida y límites.
Si el prompt y el handoff discrepan, manda el handoff.
```
