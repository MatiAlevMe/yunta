# HANDOFF — backend-core

> Máximo ~175 líneas. No es bitácora.

**Slug:** `backend-core` · **Actualizado:** `2026-12-06` · **Sesión:** reconciliación con `develop` y baseline
**Rama / base:** `feat/backend-core` local → `develop` · **Repositorio:** `yunta`

## Objetivo

Llegar a **Backend Core READY** según
[`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) §14.2 y §15.1: recorrido
vertical del P0 con canal simulado, puerta C01–C24 y contratos tipados para conectar funciones.

## Estado actual

- **Git:** el slug quedó registrado en `develop` y la rama remota se eliminó según la regla de `AGENTS.md`.
  La rama local `feat/backend-core` conserva el trabajo y ya contiene `develop`.
- **Código:** no hay código del Core en la rama. `app/backend/` sigue con el backend mínimo
  (`config.py`, `db.py`, `main.py`, `tests/test_salud.py`). La versión anterior decía que había
  `contracts/`, `domain/` y `persistence/` en el árbol de trabajo, pero esos archivos no existen en la
  rama, no están en `develop` y no se pudieron recuperar en esta sesión.
- **Documentación:** la especificación técnica vive en `docs/work/mvp-cuadrillas/backend/` (ADR 0004 D3).
  Este slug la ejecuta y no la duplica.
- **Decisiones:** el Core implementa el P0 de los ADR 0002 y 0003; las funciones F02–F16 quedan como
  contratos y capacidades deshabilitadas. La ratificación del Core como etapa autorizada queda para T0.
- **Pendiente inmediato:** ejecutar H1 (contratos, migración y triggers) con C01, C05 y C16.
- **Autorizado:** `tzdata==2026.6` para `zoneinfo` en los *country packs* (2026-12-06).

### Estado por hito

| Hito | Estado | Nota |
|---|---|---|
| H0 Inventario | Completado | Baseline de salud ejecutado y registrado |
| H1 Contratos y esquema | No iniciado | Sin archivos ni pruebas del Core |
| H2 Núcleo de dominio | No iniciado | — |
| H3 Runtime | No iniciado | — |
| H4 Recorrido vertical | No iniciado | — |
| H5 Congelamiento | No iniciado | — |
| H6 Cierre | No iniciado | — |

## Completado en esta sesión

- `feat/backend-core` actualizada con `origin/develop` (`3e45b7c`) sin conflictos.
- Baseline en `app/backend`: venv con Python 3.14.6 y `pytest -q tests` → 3 pasan.
- Slug `backend-core` indexado en `develop`; `mvp-cuadrillas` delega el núcleo en este slug.
- Ramas remotas de trabajo eliminadas; `origin` conserva `main` y `develop`.

**No se tocó:** `app/web/`, `optimization/`, `voice/`, `Dockerfile`, Railway, Meta ni datos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests` en `app/backend` (Python 3.14.6, SQLite 3.50.4) | 3 pasan; aviso de obsolescencia de Starlette |
| Merge de `origin/develop` en `feat/backend-core` | Sin conflictos |
| `git status` tras la reconciliación | Árbol limpio |
| Límites de línea de este slug | `PLAN.md` 161 y `HANDOFF.md` bajo 175 |

**No verificado:** contratos, migraciones, triggers, C01–C24, OpenAPI y build Docker de esta rama.

## Problemas conocidos y bloqueos

1. Sin responsable confirmado ni ratificación del Core: T0 de `mvp-cuadrillas` sigue pendiente.
2. El código del Core que el handoff anterior daba por existente no está en la rama; H1 se reconstruye
   desde `INTEGRACION_BACKEND.md`.
3. `app/web/` define tipos en `src/contracts/types.ts`; los DTO del Core deben reconciliarse con ellos
   antes de conectar HTTP.
4. `optimization/` ya está en `develop`; el puerto del optimizador debe respetar que el motor no escribe
   estado.

## Siguiente acción

`[manual: usuario]` — En T0, confirmar responsable del slug y ratificar el Core como etapa autorizada.

`[agente]` — En `feat/backend-core`: implementar H1 con `contracts/`, `persistence/migrations/` y
triggers I1–I8; cubrir C01, C05 y C16 y commitear de forma atómica.

## Criterios de aceptación pendientes

- [ ] C01–C24 ejecutados y registrados con SHA y comandos.
- [ ] Comando de *smoke* falla con código no cero si se viola una invariante.
- [ ] OpenAPI real, contrato de extensiones y guía de integración en la rama.
- [ ] Sin secretos ni datos personales.
- [ ] Rama integrada en `develop` con aprobación y handoff actualizado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/backend-core/HANDOFF.md y PLAN.md. Después lee
docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md y los ADR 0002, 0003 y 0004.
Acción manual: en T0, responsable y ratificación del Core.
Acción de agente: H1 en feat/backend-core con C01/C05/C16 y commit atómico.
F02–F16 son propuesta: solo contratos y capacidades deshabilitadas. Si el prompt y el handoff
discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Especificación: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Funciones: `docs/work/mvp-cuadrillas/features/00_LEEME.md`
- Slugs relacionados: `docs/work/mvp-cuadrillas/HANDOFF.md`, `docs/work/frontend-mvp/HANDOFF.md`,
  `docs/work/optimization-engine/HANDOFF.md`
- Reglas: `AGENTS.md`
