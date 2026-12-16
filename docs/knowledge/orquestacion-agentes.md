# Orquestación de agentes: OpenCode, Gentle AI y frameworks

**Consultado:** 2026-12-06 · **Naturaleza:** investigación durable · **No es un ADR ni autoriza dependencias.**
**Alcance:** cómo repartir una tarea entre un agente orquestador y agentes más débiles, con qué herramienta,
y qué falta antes de decidir. No elige stack, no instala nada y no reemplaza una prueba de costo o calidad.

## 1. La pregunta tiene dos respuestas distintas

“Orquestador” puede significar dos cosas que no comparten solución:

| Uso | Qué ejecuta | Dónde vive | Herramienta natural |
|---|---|---|---|
| **Flujo de desarrollo** | Investigar, escribir, revisar y verificar este repositorio | Sesión de una persona frente a OpenCode | OpenCode nativo |
| **Runtime del producto** | Tareas de negocio en producción: documentos, cupos, mensajes, reintentos | Backend, colas y base de datos | Un framework o motor de workflows |

Mezclarlas lleva a comparar cosas que no compiten. Un agente que edita archivos no necesita colas ni
multi-tenant; un proceso que corre de noche para 500 usuarios no necesita un editor de código.

El alcance acordado para esta investigación es el **flujo de desarrollo**. La opción de producto queda
documentada solo como referencia y no se recomienda ahora; si se elige, exige su propio ADR.

## 2. Lo verificado en el entorno local

| Elemento | Estado |
|---|---|
| OpenCode | `v2.4.5`, instalado |
| Licencia de OpenCode | MIT |
| Configuración global | `~/.config/opencode/` (`opencode.jsonc`, `cli.json`, `AGENTS.md`) |
| Configuración de proyecto en Yunta | `opencode.json` y `.opencode/` presentes (ADR 0009) |
| Gentle AI | No instalado (`gentle-ai` no está en el `PATH`) |

Conclusión de la investigación original (2026-12-06): en esa fecha la orquestación se hacía con lo que
OpenCode ya trae. El ADR 0009 y la guía posterior adoptaron una configuración de proyecto; este
documento conserva el análisis, no el estado vigente.

## 3. OpenCode nativo: sí puede hacerlo

### 3.1 Agentes y subagentes

La documentación de agentes (consultada el 2026-12-06) define tres modos:

| Modo | Comportamiento |
|---|---|
| `primary` | Agente principal de una sesión |
| `subagent` | Solo corre en una sesión hija, lanzada por la herramienta `subagent` |
| `all` | Puede usarse en ambos |

Lo relevante para este caso:

- **Modelo por agente.** Un orquestador puede usar un modelo fuerte y cada worker un modelo barato.
- **Contexto limpio.** Cada subagente corre en su propia sesión hija; no arrastra la conversación del padre.
- **Ejecución en background.** El padre recibe el resultado cuando el hijo queda inactivo y puede seguir trabajando.
- **Allowlist de delegación.** El padre declara qué subagentes puede lanzar con `permissions` →
  `subagent`; el hijo usa sus propios permisos.
- **Profundidad de anidamiento por defecto: uno.** Alcanza para “orquestador → worker”, no para cadenas
  de tres niveles sin configuración adicional.
- **Agentes incorporados útiles:** `general` (investigación multi-paso, no lanza más subagentes) y
  `explore` (solo lectura). `build` y `plan` son primarios.

Ejemplo mínimo, solo como referencia de forma (no se aplicó):

```md
---
description: Divide el trabajo y delega en workers
mode: primary
model: <proveedor>/<modelo-fuerte>
permissions:
  - action: subagent
    resource: "*"
    effect: deny
  - action: subagent
    resource: worker
    effect: allow
---

Coordina. No edites archivos: delega y sintetiza resultados.
```

### 3.2 Conectar cualquier API

| Necesidad | Mecanismo de OpenCode | Evidencia |
|---|---|---|
| Cualquier modelo con API compatible con OpenAI | `providers` con `package` y `settings.baseURL` | Documentación de providers |
| Modelo local | Ollama, LM Studio o vLLM con descubrimiento propio | Documentación de providers |
| API propia o servicio interno | Servidor MCP o tool custom en un plugin | Documentación de MCP y plugins |
| Control desde otro programa | HTTP API del servidor o `@opencode/sdk` embebido | Documentación de SDK |

El SDK permite crear un host de OpenCode dentro de una aplicación y manejar sesiones por código. Eso
abre la puerta a un uso más cercano a producto, pero no resuelve persistencia, colas, auditoría ni
aislamiento multi-tenant por sí solo.

### 3.3 Lo que OpenCode no resuelve

- No es una cola durable: si el proceso muere, la tarea en background no se reintenta sola.
- No es multi-tenant: no separa datos de clientes ni aplica cuotas por organización.
- No entrega por sí solo el registro de costo por operación que pide
  [`agentes-confiables.md`](agentes-confiables.md).
- La delegación depende del criterio del modelo; sin reglas explícitas puede intentar hacer todo inline
  o delegar de más.

## 4. Gentle AI: método, no motor

Gentle AI (`Gentleman-Programming/gentle-ai`, MIT, Go) se define como un **configurador de ecosistema**:
no instala agentes, adapta los que ya existen. Soporta OpenCode entre 17–18 integraciones.

Qué inyecta:

| Componente | Qué aporta |
|---|---|
| Engram | Memoria persistente entre sesiones vía MCP |
| ODD | Workflow de desarrollo con presupuesto de evidencia y handoffs |
| Skills | Biblioteca curada de instrucciones |
| MCP | Context7 y otros servidores |
| Persona | Tono y rol del agente |
| Permissions | Barreras de seguridad |
| Orquestador | Prompt que convierte al agente principal en coordinador |

Su “Agent Teams Orchestrator” es un **prompt de sistema**: define cuándo delegar, qué workers existen y
cómo se verifica. La capacidad de lanzar subagentes es la de OpenCode. Por eso Gentle AI no compite con
OpenCode: lo configura.

### 4.1 Valor real y riesgos

**Valor:** trae un método probado (delegar por razón, no por tamaño; contexto limpio; verificación
acotada) y evita inventar el prompt del orquestador desde cero.

**Riesgos:**

- Escribe configuración **global** (`~/.config/opencode`), con backups, pero fuera del repositorio.
- Es opinionado: impone ODD, persona y estructura de trabajo.
- Tiene releases frecuentes y documentación espejo con versiones distintas; hay que fijar una versión.
- No mejora la calidad del modelo ni la del subagente; solo la coordinación.
- Su beneficio se pierde si el equipo no sigue el método.

Alternativa de bajo riesgo: **tomar las ideas** (presupuesto de evidencia, delegar por razón, verificación
acotada) y escribirlas en `AGENTS.md`, sin instalar nada global.

## 5. Frameworks open source

| Framework | Licencia | Lenguaje | Modelo de orquestación | Encaje |
|---|---|---|---|---|
| **CrewAI** | MIT | Python | “Crews” con proceso jerárquico y manager; “Flows” para control explícito | Tareas de negocio con roles; rápido de prototipar |
| **LangGraph** | MIT | Python / JS | Grafo de estado; paquete `supervisor`; checkpoints durables; `interrupt()` para humano en el loop | Mayor control y durabilidad; más código y operación |
| **smolagents** | Apache-2.0 | Python | `CodeAgent` con `managed_agents`; jerarquía simple | Prototipos pequeños; poca infraestructura |
| **AutoGen** | Archivado | Python / .NET | Equipos y group chat | **No adoptar:** archivado el 2026-11-20; sucesor es Microsoft Agent Framework |
| **Microsoft Agent Framework** | No verificado | Python / .NET | Workflows gráficos, checkpointing, HITL, multi-proveedor | Sucesor de AutoGen; evaluar solo si se va a producto |

Notas verificadas:

- **LangGraph** exige un checkpointer para que `interrupt()` funcione: la persistencia es parte del
  diseño, no un extra.
- **smolagents** distingue `CodeAgent` (escribe Python) de `ToolCallingAgent` (JSON estructurado). El
  primero es más expresivo y más riesgoso.
- **AutoGen** ya no recibe correcciones ni parches de seguridad de Microsoft. Cualquier comparación que
  lo recomiende está desactualizada.

## 6. Comparación por criterio

Criterios tomados de [`agentes-confiables.md`](agentes-confiables.md): alcance, costo, observabilidad,
degradación y evaluación.

| Criterio | OpenCode nativo | OpenCode + Gentle AI | CrewAI | LangGraph | smolagents |
|---|---|---|---|---|---|
| Sirve para editar este repo | Sí | Sí | No sin adaptador | No sin adaptador | No sin adaptador |
| Modelo distinto por agente | Sí | Sí | Sí | Sí | Sí |
| Contexto aislado por worker | Sí | Sí | Parcial | Sí | Sí |
| Durabilidad / reintentos | No | No | Flows con estado | Sí, con checkpointer | No |
| Humano en el loop | Permisos y `question` | Igual + método | Parcial | `interrupt()` | Manual |
| Registro de costo por operación | Limitado | Igual | Limitado | A cargo del código | Limitado |
| Dependencia nueva | Ninguna | Binario global | Python | Python/JS | Python |
| Carga operativa | Baja | Media | Media | Alta | Baja |
| Aísla datos por tenant | No | No | No por defecto | No por defecto | No |

Lectura: para el flujo de desarrollo, agregar un framework no compra nada que OpenCode no tenga. Para
producto, ningún framework entrega aislamiento multi-tenant “de fábrica”; eso se construye aparte.

## 7. Recomendación (no vinculante)

1. **Usar OpenCode nativo como orquestador del flujo de desarrollo.** Configurar un agente primario
   `orchestrator` y dos o tres subagentes acotados (`explore`, `worker`, `verify`) con modelos distintos.
   Es configuración, no dependencia.
2. **No instalar Gentle AI todavía.** Su valor es el método; se puede adoptar sin escribir configuración
   global. Si se prueba, hacerlo con una versión fijada y en un perfil aislado.
3. **No sumar CrewAI, LangGraph ni smolagents al repositorio.** No hay flujo de producto que los justifique
   y el repo prohíbe fijar stack sin ADR.
4. **Si más adelante aparece un runtime de producto**, evaluar LangGraph (durabilidad y HITL) o Microsoft
   Agent Framework antes que CrewAI o smolagents. Esa es otra decisión y otro ADR.
5. **Medir antes de escalar:** costo por tarea, latencia, tasa de delegación correcta y tasa de resultados
   aceptados. Sin esos números, “agentes débiles” es una hipótesis.

## 8. Decisiones abiertas

| ID | Decisión | Opción recomendada | Estado |
|---|---|---|---|
| D1 | ¿OpenCode nativo es el orquestador del flujo de desarrollo? | Sí, con agentes de proyecto | Resuelta en [`ADR 0009`](../decisions/0009-orquestacion-agentes-opencode.md) |
| D2 | ¿Instalar Gentle AI o solo adoptar su método? | Solo el método, por ahora | Resuelta en [`ADR 0009`](../decisions/0009-orquestacion-agentes-opencode.md) |
| D3 | ¿Qué modelo usa el orquestador y cuáles los workers? | Definir por costo y capacidad, con presupuesto | Abierta |
| D4 | ¿Las APIs internas se exponen por MCP o por tool de plugin? | MCP si ya existe el servidor; plugin si es código propio | Abierta |
| D5 | ¿Límite de delegación y de gasto por tarea? | `steps` por agente y presupuesto acumulado | Abierta |
| D6 | ¿Se construye runtime de producto en esta etapa? | No; esperar un flujo E2E que lo exija | Abierta |

Ninguna de estas decisiones se tomó en este documento.

## 9. Límites de esta investigación

- No se ejecutó una prueba de costo ni de calidad con modelos reales.
- No se verificó la licencia de Microsoft Agent Framework.
- Las versiones de Gentle AI varían entre espejos de documentación; se cita el repositorio, no un número.
- No se evaluó el comportamiento de subagentes con modelos locales pequeños.
- No se revisó el código fuente de ningún framework, solo su documentación publicada.

## 10. Relación con otros documentos

- [`agentes-confiables.md`](agentes-confiables.md): costo, permisos, degradación y evaluación.
- [`ejecucion-rural.md`](ejecucion-rural.md): niveles de automatización y límites.
- [`../decisions/`](../decisions/): donde vivirá la decisión, si se toma.
- [`../ROADMAP.md`](../ROADMAP.md): fase y criterio de cierre.
