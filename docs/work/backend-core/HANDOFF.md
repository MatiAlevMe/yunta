# HANDOFF — backend-core

> Máximo ~175 líneas. No es bitácora.

**Slug:** `backend-core` · **Actualizado:** `2026-12-06` · **Sesión:** apertura del slug
**Rama / base:** `feat/backend-core` → `develop` (rama local, sin push) · **Repositorio:** `yunta`

## Objetivo

Llegar a **Backend Core READY** según
[`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) §14.2 y §15.1: recorrido
vertical del P0 con canal simulado, puerta C01–C24 y contratos tipados para conectar funciones.

## Estado actual

- **Git:** `feat/backend-core` actualizada por avance rápido a `develop` (`c8ba236`). El código del Core
  está en el árbol de trabajo, sin commitear.
- **Documentación:** la especificación técnica vive en `docs/work/mvp-cuadrillas/backend/` (ADR 0004 D3).
  Este slug la ejecuta y no la duplica.
- **Decisiones:** el Core implementa el P0 de los ADR 0002 y 0003; las funciones F02–F16 quedan como
  contratos y capacidades deshabilitadas. La ratificación del Core como etapa autorizada queda para T0.
- **Código observado (no ejecutado en esta sesión):** `contracts/`, `domain/`, `persistence/` (migrador y
  migraciones), `services/`, `integrations/`, `jobs/`, `demo/`, `country_packs/` y cambios en `config.py` y
  `db.py`. Solo existe `tests/test_salud.py`; aún no hay pruebas del Core ni `api/`.
- **Pendiente inmediato:** cerrar H1 con pruebas C01, C05 y C16 y hacer el primer commit atómico.
- **Pendiente de autorización:** `tzdata==2026.6` agregado a `app/backend/requirements.txt` sin
  autorización registrada (`AGENTS.md` §7, ADR 0004 D8); lo usa `zoneinfo` en `country_packs/`.

### Estado por hito

| Hito | Estado | Nota |
|---|---|---|
| H0 Inventario | Parcial | Sin baseline de pruebas registrado |
| H1 Contratos y esquema | En curso | Archivos presentes sin commitear ni probar |
| H2 Núcleo de dominio | En curso | Servicios iniciados |
| H3 Runtime | En curso | `jobs/` e `integrations/` iniciados |
| H4 Recorrido vertical | En curso | `demo/` iniciado |
| H5 Congelamiento | No iniciado | — |
| H6 Cierre | No iniciado | — |

## Completado en esta sesión

- Rama actualizada con `develop` (ADR 0004, `backend/`, `features/`, `optimization-engine`, archivo).
- Abierto el slug con `PLAN.md` y `HANDOFF.md`, indexado en `docs/README.md`.
- Una versión anterior que movía la especificación a `plans/` y `knowledge/` se descartó por contradecir
  el ADR 0004; queda respaldada solo en la rama local `backup/docs-backend-core-5c58946`.

**No se tocó:** código de `app/`, dependencias, Railway, Meta ni `optimization/`.

## Verificación real

| Verificación | Resultado |
|---|---|
| Integración con `develop` | Avance rápido sin conflictos; árbol de `app/` intacto |
| Enlaces de los documentos tocados | Sin enlaces rotos |
| Límites de líneas | `PLAN.md` y `HANDOFF.md` bajo 300 y 175 |

**No verificado:** pruebas del Core, migraciones, OpenAPI, C01–C24 y build Docker de esta rama.

## Problemas conocidos y bloqueos

1. Sin responsable confirmado ni ratificación del Core: T0 de `mvp-cuadrillas` sigue pendiente.
2. `tzdata` necesita autorización antes de commitearse.
3. `feat/mvp-cuadrillas`, `feat/optimization-engine` y esta rama pueden divergir en contratos; coordinar
   antes de integrar.

## Siguiente acción

`[manual: usuario]` — Autorizar o rechazar `tzdata`; en T0, confirmar responsable del slug y ratificar el
Core como etapa autorizada.

`[agente]` — En `feat/backend-core`: ejecutar `pytest -q tests` como baseline, escribir C01, C05 y C16
para migraciones y *country packs*, y commitear H1 de forma atómica.

## Criterios de aceptación pendientes

- [ ] Baseline de pruebas registrado (H0).
- [ ] C01–C24 ejecutados y registrados con SHA y comandos.
- [ ] Comando de *smoke* falla con código no cero si se viola una invariante.
- [ ] OpenAPI real, contrato de extensiones y guía de integración en la rama.
- [ ] Sin secretos ni datos personales; `tzdata` autorizada o retirada.
- [ ] Rama integrada en `develop` y handoff de `mvp-cuadrillas` actualizado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/backend-core/HANDOFF.md y PLAN.md. Después lee
docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md y los ADR 0002, 0003 y 0004.
Acción manual: autorizar tzdata; en T0, responsable y ratificación del Core.
Acción de agente: baseline de pruebas, C01/C05/C16 y commit atómico de H1 en feat/backend-core.
F02–F16 son propuesta: solo contratos y capacidades deshabilitadas. Si el prompt y el handoff
discrepan, manda el handoff. Confirma la acción manual antes de ejecutar.
```

## Referencias

- Plan: `PLAN.md`
- Especificación: `docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- Funciones: `docs/work/mvp-cuadrillas/features/00_LEEME.md`
- Slugs relacionados: `docs/work/mvp-cuadrillas/HANDOFF.md`, `docs/work/optimization-engine/HANDOFF.md`
- Reglas: `AGENTS.md`
