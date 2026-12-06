# HANDOFF — worker-intelligence-passport

**Slug:** `worker-intelligence-passport` · **Actualizado:** 2026-12-06  
**Rama / base:** `feat/pasaporte-yunta` / `develop` · **Repositorio:** Yunta

## Objetivo

Pasaporte Laboral y agentes LLM estructurados, listos para integración backend sin mutaciones
automáticas ni secretos.

## Estado actual

- **Git:** cambios existentes de Antigravity conservados; se añadieron correcciones de seguridad y
  compatibilidad de fixture. No se hizo push.
- **Documentación:** este plan/handoff creado.
- **Decisiones:** Mistral configurable, fail-closed sin key, confirmación humana obligatoria.
- **Pendiente inmediato:** revisión humana y commit/push autorizado.
- **Pendiente de autorización:** API key/proveedor productivo y despliegue.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| Persistencia | Completa | Migración 008 y servicio de pasaporte |
| Agentes LLM | Completa | Schema estricto, trazas, errores explícitos |
| Seguridad | Completa | Actor y dirección de evaluación verificados |
| Integración motores | Completa | Snapshot e historial consumen pasaporte |
| Frontend | Implementada | Vista/componentes sin verificación de build web |
| Integración externa | Bloqueada | Requiere credenciales/contrato aprobados |

## Completado en esta sesión

- Corregido historial de llegadas para usar `arrivals.actor_id` real.
- Confirmación Smart Profile cuenta una confirmación como una mutación lógica.
- Fixture LLM cubre explicación de Smart Enrichment.
- Confirmación de entrevista restringida al trabajador propietario.
- Apelación y evaluaciones validan dirección y participación.

**No se tocó:** `main`, datos reales, credenciales, despliegues ni conectores externos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `python -m compileall -q app/backend app/web` | OK |
| `git diff --check` | OK |
| Suite backend con `uv run ... pytest app/backend/tests -q` | **128 passed, 13 warnings** |
| API Mistral real | No ejecutada; requiere key autorizada |
| Build frontend | No ejecutado en esta sesión |

## Problemas conocidos y bloqueos

1. La integración real Mistral/Croma/mensajería no puede declararse verificada sin credenciales y
   contrato aprobados.
2. El árbol contiene cambios previos amplios; antes de integrar conviene revisar el diff por commit.

## Siguiente acción

`[manual: usuario]` — revisar el diff y autorizar commit/push a la rama de trabajo; proporcionar una
API key Mistral solo mediante el gestor de secretos del entorno de ejecución.

`[agente]` — ejecutar el build frontend disponible y separar los cambios en commits atómicos.

## Criterios de aceptación pendientes

- [ ] Revisión humana del diff y contrato de migración.
- [ ] Build frontend real en el entorno del proyecto.
- [ ] Smoke test Mistral con secreto externo autorizado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y este HANDOFF. No borres cambios existentes.
Ejecuta el build frontend disponible, registra el resultado y prepara commits atómicos.
No uses ni publiques secretos; si falta una credencial, detente y solicítala.
```
