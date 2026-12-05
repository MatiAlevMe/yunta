# SESSION-START — prompts para abrir una sesión

## Retomar un trabajo activo

```text
Estamos en BUILD mode y continuamos Yunta en docs/work/<SLUG>/.
Lee AGENTS.md, docs/PROJECT_CONTEXT.md, docs/ROADMAP.md, docs/README.md,
docs/work/<SLUG>/PLAN.md y docs/work/<SLUG>/HANDOFF.md.
Revisa git status, git branch -vv y los últimos commits.
No modifiques archivos todavía. Contrasta el handoff con los archivos y con Git. Si coincide, ejecuta
la siguiente acción única; si no, explica la diferencia antes de actuar.
```

## Planificar un slug nuevo

```text
Estamos en PLAN mode. Vamos a definir docs/work/<SLUG>/PLAN.md para Yunta.
Lee AGENTS.md, docs/PROJECT_CONTEXT.md, docs/ROADMAP.md y docs/README.md.
Propón objetivo, alcance, fuera de alcance, decisiones abiertas, tareas verificables y riesgos.
No modifiques archivos todavía.
```

## Validar una idea

```text
Estamos en BUILD mode. Prepara un guion de validación para <PERFIL> usando
docs/guides/validacion-usuarios.md. No inventes respuestas ni datos. Separa preguntas de evidencia,
define consentimiento y deja el material crudo fuera de Git.
```

## Elegir una dirección

```text
Estamos en BUILD mode. Con las conclusiones agregadas de validación, actualiza
docs/knowledge/candidatos.md y propone un ADR de selección en docs/decisions/.
Incluye usuario, problema, flujo E2E, acción final, datos, límites, fallback y razón para descartar.
No implementes todavía.
```

## Implementar una unidad

```text
Estamos en BUILD mode. Implementa una sola unidad verificable del plan activo.
Antes de empezar, lee el plan y el handoff. Al terminar, ejecuta la verificación real, actualiza el
handoff y publica en develop o en la rama de trabajo; no hagas push a main sin autorización.
```

## Cambio puntual sin slug

```text
Estamos en BUILD mode. Este cambio es acotado y no requiere un slug nuevo.
Lee AGENTS.md, docs/README.md y los archivos afectados; revisa git status y la rama.
Trabaja en una rama corta, con commits atómicos y verificación real. Si el alcance crece, detente y
propone un slug. Publica en develop o en la rama de trabajo; no hagas push a main sin autorización.
```
