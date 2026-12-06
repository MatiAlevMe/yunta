# PLAN — agentes-dev

> Máximo ~300 líneas. Si no cabe, el trabajo son dos slugs.

**Slug:** `agentes-dev` · **Actualizado:** 2026-12-06
**Repositorio:** Yunta · **Rama/base:** `docs/orquestacion-agentes` desde `develop`

## Objetivo

Dejar un orquestador y dos workers de proyecto, más una guía de uso, para dividir tareas de desarrollo
en OpenCode sin agregar dependencias ni tocar la configuración global. Verificación mínima: OpenCode
detecta los agentes y una delegación real devuelve un resultado trazable.

## Alcance

**Dentro:**

- Tres agentes versionados en `.opencode/agents/`: `orchestrator`, `worker`, `verifier`.
- Guía de uso en `docs/guides/orquestacion-agentes.md`.
- Verificación de descubrimiento por OpenCode y una delegación acotada.

**Fuera:**

- Runtime de agentes de producto, colas, reintentos o multi-tenant.
- Frameworks externos y dependencias nuevas.
- Cambios en `~/.config/opencode` o instalación de Gentle AI.
- Medición formal de costo y calidad; queda como deuda.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Decisión: `docs/decisions/0009-orquestacion-agentes-opencode.md`
- Evidencia: `docs/knowledge/orquestacion-agentes.md`
- Mapa: `docs/README.md`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| OpenCode `v2.4.5` instalado | `opencode --version` |
| Los agentes de proyecto se descubren en `.opencode/agents/` | Documentación de agentes de OpenCode |
| `.opencode/` no está ignorado por Git | `.gitignore` |
| Mistral está autenticado | `opencode auth list` |
| El modelo barato existe | `opencode models` lista `mistral/mistral-small-latest` |

## Decisiones cerradas

1. OpenCode nativo es el orquestador del flujo de desarrollo (ADR 0009, D1).
2. Gentle AI no se instala; se adopta el método (ADR 0009, D2).
3. La configuración vive en el repositorio y no en `~/.config/opencode`.

## Decisiones abiertas

- D3: modelo definitivo por rol. `mistral/mistral-small-latest` es provisional y no está medido.
- D4: APIs internas por MCP o por tool de plugin.
- D5: límite de pasos, hijos y gasto por tarea.
- D6: runtime de producto; fuera de esta etapa.

## Tareas

### T1 · Crear los agentes

- **Qué:** `orchestrator` primario sin edición; `worker` con edición y sin commit/push; `verifier`
  sin edición.
- **Cómo:** archivos Markdown en `.opencode/agents/` con frontmatter de OpenCode.
- **Criterio de aceptación:** OpenCode lista los tres agentes.
- **Verificación:** `opencode api get /agent`.

### T2 · Escribir la guía

- **Qué:** procedimiento con prompts, reglas de delegación, límites y cómo ajustar modelos.
- **Criterio de aceptación:** una persona puede invocar el orquestador sin leer el ADR.
- **Verificación:** revisión de enlaces y de comandos citados.

### T3 · Probar una delegación

- **Qué:** pedir al orquestador que use `verifier` para comprobar un archivo existente.
- **Criterio de aceptación:** el resultado nombra el subagente, el archivo y el veredicto.
- **Verificación:** `opencode run --agent orchestrator ...`.

### T4 · Integrar índices

- **Qué:** enlazar guía y slug desde `docs/README.md` y `docs/guides/README.md`.
- **Criterio de aceptación:** ambos documentos aparecen en el mapa.
- **Verificación:** enlaces relativos sin romper.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| `mistral-small-latest` no soporta herramientas | El worker no puede editar ni ejecutar | Cambiar `model`; la guía lo explica |
| Delegación excesiva o innecesaria | Costo y latencia sin beneficio | Regla de “delegar por razón” y tareas pequeñas inline |
| Workers en paralelo sobre los mismos archivos | Conflictos de edición | Superficies disjuntas por unidad |
| Expectativa de durabilidad | Pérdida de tareas en background | Declarar que no hay cola ni reintento |
| Configuración de proyecto pisa preferencias | Cambio de comportamiento inesperado | No se define `default_agent` |

## Registro

- 2026-12-06: plan creado; configuración y guía escritas; verificación pendiente.
- 2026-12-06: descubrimiento y delegación real verificados; pendiente el merge a `develop`.
