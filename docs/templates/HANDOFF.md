# HANDOFF — <SLUG>

> Máximo ~175 líneas. No es bitácora.

**Slug:** `<SLUG>` · **Actualizado:** `<DATE>` · **Sesión:** ...
**Rama / base:** `<BRANCH>` · **Repositorio:** Yunta

## Objetivo

...

## Estado actual

- **Git:** ...
- **Documentación:** ...
- **Decisiones:** ...
- **Pendiente inmediato:** ...
- **Pendiente de autorización:** ...

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| ... | ... | ... |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| ... | ... | ... | ... |

## Completado en esta sesión

- ...

**No se tocó:** ...

## Verificación real

| Verificación | Resultado |
|---|---|
| ... | ... |

**No verificado:** ...

## Problemas conocidos y bloqueos

1. ...

## Siguiente acción

`[manual: usuario]` — pasos y evidencia. Si no hay acción manual, escribir «ninguna».

`[agente]` — una sola acción ejecutable.

## Criterios de aceptación pendientes

- [ ] ...

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug correspondiente (`<SLUG>`).
Acción manual: <pasos o «ninguna»>.
Acción de agente: <una sola acción>.
Si el prompt y el handoff discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Prompt de análisis en Plan mode (opcional)

Usar cuando el siguiente paso sea evaluar evidencia, una propuesta o un cambio de alcance sin editar el
repositorio.

```text
Trabaja en Plan mode y no edites el repositorio. Lee AGENTS.md, docs/README.md, este HANDOFF, el PLAN del
slug y los documentos de la sección Referencias. Adjunta cualquier fuente privada fuera de Git; no la
incorpores al repositorio.

Analiza solo el delta propuesto. Separa hechos, opiniones, propuestas del equipo e hipótesis sin evidencia.
Decide qué entra al alcance actual, qué pasa a experimento posterior y qué se descarta. Evalúa riesgos,
documentos y ADR necesarios, backlog, criterios de verificación y orden de implementación. No conviertas
una recomendación externa en una decisión aprobada. Si el prompt y el handoff discrepan, manda el handoff.
```

## Referencias

- Plan: `PLAN.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Roadmap: `docs/ROADMAP.md`
- Reglas: `AGENTS.md`
