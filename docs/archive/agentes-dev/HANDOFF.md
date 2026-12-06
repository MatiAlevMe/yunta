# HANDOFF — agentes-dev

> Máximo ~175 líneas. No es bitácora.

**Slug:** `agentes-dev` · **Actualizado:** 2026-12-06 · **Sesión:** integración en `develop`
**Rama / base:** `docs/orquestacion-agentes` actualizada con `develop` (7df9aca) · **Repositorio:** Yunta

## Objetivo

Dejar un orquestador y dos workers de proyecto, con guía de uso y una delegación real verificada, sin
dependencias nuevas ni cambios en la configuración global.

## Estado actual

- **Git:** rama local `docs/orquestacion-agentes` actualizada con `develop` (merge `4e7f1aa`), sin
  conflictos pendientes; merge a `develop` y push a `origin/develop` autorizados el 2026-12-06.
- **Documentación:** ADR 0009, investigación en `knowledge/`, guía, plan y este handoff.
- **Decisiones:** D1 y D2 cerradas. D3 (modelo) es provisional; D4, D5 y D6 siguen abiertas.
- **Pendiente inmediato:** ninguna acción de integración; medir costo, latencia y calidad de delegación.
- **Pendiente de autorización:** promover a `main` mediante pull request revisado.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Documentación | Completa | ADR, comparativa y guía enlazados desde los índices |
| Configuración | Completa | `orchestrator`, `worker` y `verifier` en `.opencode/agents/` |
| Verificación de descubrimiento | Completa | OpenCode lista los tres agentes |
| Verificación de delegación | Completa | El orquestador delegó en `verifier` y sintetizó |
| Costo y calidad | Pendiente | Sin medición; no se declara mejora |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| D3: modelo definitivo por rol | próxima sesión | Quien retome el slug | Medir 5 tareas con costo y resultado aceptado |
| D5: límite de pasos y gasto | próxima sesión | Quien retome el slug | Fijar `steps` y presupuesto con evidencia |
| Medición de delegación | próxima sesión | Quien retome el slug | Registrar costo, latencia y tasa de aceptación |

## Completado en esta sesión

- Investigación comparativa y ADR 0009 aceptado.
- `.opencode/agents/orchestrator.md`: primario, sin edición, allowlist de subagentes.
- `.opencode/agents/worker.md`: subagente con edición, sin commit/push/reset destructivo.
- `.opencode/agents/verifier.md`: subagente sin edición, solo verificación.
- `docs/guides/orquestacion-agentes.md`: procedimiento, prompts y límites.
- Índices actualizados: `docs/README.md` y `docs/guides/README.md`.

**No se tocó:** backend, MVP, `~/.config/opencode`, dependencias ni servicios.

## Verificación real

| Verificación | Resultado |
|---|---|
| `opencode api get /api/agent?location[directory]=<repo>` | Lista `orchestrator` (`primary`), `worker` y `verifier` (`subagent`) |
| `opencode run --agent orchestrator --auto "Usa el subagente verifier..."` | El orquestador delegó, el verifier ejecutó 4 comandos de solo lectura y el orquestador corrigió una inferencia errónea sobre `git ls-files` |
| Enlaces relativos de los documentos nuevos | Sin roturas |
| `git status` | Solo archivos del slug; sin secretos |

**No verificado:** costo por delegación, latencia, tasa de resultados aceptados y comportamiento de
`mistral-small-latest` en tareas de edición más largas.

## Problemas conocidos y bloqueos

1. `mistral/mistral-small-latest` no está medido para uso de herramientas en tareas largas. Si falla,
   cambiar el campo `model` en `worker.md` y `verifier.md`.
2. No hay cola durable ni reintento: una tarea en background no sobrevive a la caída del proceso.
3. El worker puede inferir mal un resultado; el diseño lo mitiga separando implementación y verificación,
   pero no lo elimina.
4. La configuración no define `default_agent`: el orquestador se elige por sesión.

## Siguiente acción

- **Manual:** revisar `docs/guides/orquestacion-agentes.md` y usar el orquestador en una tarea real.
- **Agente:** medir una delegación real (costo, latencia y resultado) y ajustar D3/D5 con esos datos.
