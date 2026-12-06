# Guía — dividir tareas entre agentes en OpenCode

**Usa esto cuando** una tarea necesita más de tres lecturas o unos 10k tokens, o cuando hay unidades
independientes que pueden ejecutarse por separado. Para un cambio de un archivo, no delegues: cuesta más
que hacerlo.

La decisión de fondo vive en [`../decisions/0009-orquestacion-agentes-opencode.md`](../decisions/0009-orquestacion-agentes-opencode.md).
Esta guía es el procedimiento; no guarda estado ni resultados.

## 1. Agentes disponibles

Los agentes se descubren desde `.opencode/agents/` en la raíz del repositorio.

| Agente | Modo | Para qué |
|---|---|---|
| `orchestrator` | primario | Divide, delega y sintetiza. No edita archivos. |
| `worker` | subagente | Implementa una unidad acotada. No hace commit ni push. |
| `verifier` | subagente | Ejecuta pruebas y reporta. No corrige. |
| `explore` | subagente | Incorporado de OpenCode; solo lectura y búsqueda. |
| `general` | subagente | Incorporado de OpenCode; investigación multi-paso. |

El orquestador hereda el modelo de la sesión. `worker` y `verifier` usan
`mistral/mistral-small-latest` como modelo barato provisional. Si ese modelo no puede usar
herramientas, cambia el campo `model` en el archivo del agente.

## 2. Cómo invocarlo

**Sesión interactiva:** selecciona `orchestrator` como agente primario en el selector de la TUI y escribe
el pedido en lenguaje natural.

**Una corrida puntual:**

```sh
opencode run --agent orchestrator "Divide y ejecuta: <pedido>"
```

**Solo un worker, sin orquestador:**

```sh
opencode run --agent worker "Edita <archivo> para <cambio>. Verifica con <comando>."
```

OpenCode relee la configuración al guardar; no hace falta reiniciar.

## 3. Prompts que funcionan

### 3.1 Explorar antes de tocar

```text
Usa el subagente explore para mapear cómo funciona <flujo>.
Devuelve rutas y líneas exactas, no un resumen.
No edites nada.
```

### 3.2 Implementar una unidad

```text
Usa el subagente worker para <cambio acotado>.
Archivos permitidos: <rutas>.
Criterio de aceptación: <resultado observable>.
Verifica con: <comando>.
No toques <rutas fuera de alcance> ni hagas commit.
```

### 3.3 Verificar sin corregir

```text
Usa el subagente verifier para ejecutar <comando>.
Reporta comando, salida relevante y veredicto.
No corrijas nada; si falla, solo descríbelo.
```

### 3.4 Un pedido completo

```text
Divide este pedido en unidades independientes y delega:
1. explore mapea <zona> y devuelve rutas exactas.
2. worker implementa <unidad 1> y <unidad 2> por separado.
3. verifier ejecuta <prueba> sobre cada unidad.
Integra los resultados y dime qué se verificó, qué no y qué quedó pendiente.
```

## 4. Reglas de delegación

1. **Delegar por una razón, no por tamaño.** Explora si necesitas más de una tanda de lecturas; delega
   escritura si hay unidades independientes; verifica si el cambio toca comportamiento.
2. **Una unidad por worker.** No mezcles refactor, feature y tests en la misma delegación.
3. **Superficies disjuntas.** Dos workers en paralelo no deben editar los mismos archivos.
4. **Contexto completo.** El subagente arranca en una sesión limpia: incluye objetivo, rutas y criterio.
5. **Profundidad uno.** Un subagente no lanza otro subagente. Si hace falta, el orquestador lo hace.
6. **Verificación separada.** Quien implementa no se autoevalúa como aprobado.
7. **Nada sensible.** No pases `.env`, credenciales, tokens ni datos personales a un worker.

## 5. Límites y costo

- La delegación no es gratis: cada subagente abre sesión, lee contexto y consume tokens.
- El modelo barato reduce costo, no garantiza calidad. Mide tasa de resultados aceptados.
- No hay cola durable: si el proceso muere, la tarea en background no se reintenta sola.
- El orquestador no reemplaza la revisión humana en decisiones de producto, datos o seguridad.
- Si el trabajo es de producto y necesita reintentos, auditoría o aislamiento por cliente, esto no es la
  herramienta: ver [`../knowledge/orquestacion-agentes.md`](../knowledge/orquestacion-agentes.md).

## 6. Ajustar

| Quiero… | Dónde |
|---|---|
| Cambiar el modelo del worker | `.opencode/agents/worker.md`, campo `model` |
| Limitar pasos de un agente | Campo `steps` en su frontmatter |
| Permitir otra herramienta | Lista `permissions` del agente |
| Cambiar el agente por defecto | `default_agent` en `opencode.jsonc` (no configurado) |
| Ver qué agentes detecta OpenCode | `opencode api get /agent` |
