# ADR 0009 — Orquestación de agentes en el flujo de desarrollo

- **Estado:** Aceptada el 2026-12-06 por la persona que coordinó esta investigación; ratificación del
  equipo pendiente.
- **Relación con ADRs previos:** no cambia el producto ni el stack del MVP del
  [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md). Aplica solo al flujo de desarrollo del repositorio.
- **Evidencia:** [`../knowledge/orquestacion-agentes.md`](../knowledge/orquestacion-agentes.md).

## Contexto

El equipo quiere un agente fuerte que divida trabajo y lo reparta entre agentes más débiles o baratos,
conectando APIs propias. La investigación comparó tres caminos: usar OpenCode nativo, instalar Gentle AI
sobre OpenCode, o adoptar un framework de orquestación (CrewAI, LangGraph, smolagents).

Hallazgos que sostienen la decisión:

1. OpenCode ya soporta agentes `primary` y `subagent`, modelo por agente, contexto aislado, ejecución en
   background y allowlist de delegación. No requiere una dependencia nueva.
2. Gentle AI es un configurador, no un motor: inyecta un prompt de orquestador y workers en OpenCode.
   Escribe configuración global y su valor está en el método, no en la capacidad.
3. Los frameworks resuelven otra cosa: durabilidad, colas, estado y multi-tenant para un runtime de
   producto. No aportan ventaja para editar este repositorio.
4. AutoGen está archivado desde el 2026-11-20; cualquier comparación que lo recomiende está desactualizada.

La ambigüedad relevante era de alcance: orquestar el trabajo de desarrollo no es lo mismo que operar
agentes de negocio en producción. Esta decisión cubre solo lo primero.

## Decisión

1. **OpenCode nativo es el orquestador del flujo de desarrollo.** Se usarán agentes de OpenCode con un
   primario que delega y subagentes acotados. No se construye un orquestador propio ni se agrega un
   framework para esta función.
2. **La configuración vive en el repositorio, no en la configuración global.** Cuando se implemente,
   los agentes se declaran en `.opencode/agents/` y en `opencode.jsonc` del proyecto, versionados y
   revisables. No se modifica `~/.config/opencode` para este fin.
3. **Gentle AI no se instala.** Se adoptan sus principios de coordinación —delegar por una razón
   nombrada, presupuesto de evidencia antes de explorar, verificación acotada y handoff con evidencia—
   y se escriben donde correspondan: `AGENTS.md` o el system prompt del agente orquestador.
4. **No se suma CrewAI, LangGraph, smolagents ni Microsoft Agent Framework** al repositorio en esta
   etapa. Su evaluación queda condicionada a que exista un flujo de producto que exija durabilidad,
   reintentos o aislamiento por organización.

### Fuera de alcance de esta decisión

| Tema | Por qué no se decide acá |
|---|---|
| Modelo del orquestador y de los workers | Requiere medir costo y calidad con modelos reales |
| APIs internas por MCP o por tool de plugin | Depende de si el servicio ya expone MCP |
| Límite de pasos, hijos y gasto por tarea | Se fija al implementar y se valida con una prueba |
| Runtime de agentes de producto | No hay flujo E2E ni requisito que lo justifique |

## Alternativas consideradas

- **Instalar Gentle AI global.** Acelera la puesta en marcha, pero escribe configuración fuera del
  repositorio, impone un workflow completo y agrega una dependencia que el equipo todavía no evaluó en
  uso real.
- **Adoptar un framework ahora.** Da durabilidad y estado, pero introduce Python, colas y operación para
  un problema que hoy es editar archivos en una sesión.
- **Construir un orquestador propio.** Duplica capacidades de OpenCode y crea deuda de mantenimiento sin
  una ventaja verificable.
- **No decidir.** Deja el trabajo sin criterio común y cada sesión improvisa su forma de delegar.

## Consecuencias

- No hay dependencia nueva, servicio nuevo ni cambio global de configuración.
- La calidad de la delegación sigue dependiendo del modelo y del prompt: la decisión habilita el patrón,
  no garantiza el resultado.
- Implementar los agentes exige un cambio posterior con plan y verificación; este ADR no autoriza
  escribir configuración todavía.
- El costo por tarea no está medido. Antes de escalar el número de workers hay que registrar costo,
  latencia y tasa de resultados aceptados.
- La decisión es reversible: si se abandona el patrón, se eliminan los archivos de agentes y no hay
  migración ni dato que revertir.
- Si más adelante se necesita orquestación de producto, se evalúa en un ADR nuevo; este no la prejuzga.

## Verificación

- `docs/knowledge/orquestacion-agentes.md` registra la evidencia, las fuentes y la fecha de consulta.
- No se ejecutó una prueba de costo ni de calidad; queda declarado como límite.
- No se modificó `develop`, no se instalaron dependencias y no se tocó la configuración global.
