# HANDOFF — backend-core

> Máximo ~175 líneas. No es bitácora.

**Slug:** `backend-core` · **Actualizado:** `2026-12-06` · **Sesión:** H1, contratos, migraciones e invariantes
**Rama / base:** `feat/backend-core` local → `develop` · **Repositorio:** `yunta`

## Objetivo

Llegar a **Backend Core READY** según
[`INTEGRACION_BACKEND.md`](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md) §14.2 y §15.1: recorrido
vertical del P0 con canal simulado, puerta C01–C24 y contratos tipados para conectar funciones.

## Estado actual

- **Git:** la rama local `feat/backend-core` contiene `develop` y el commit de H1; su rama remota se
  eliminó según la regla de `AGENTS.md`.
- **Código H1:** `yunta/contracts/` (enums, DTO estrictos, errores, eventos, reloj y puertos),
  `yunta/persistence/` (migrador con checksum y migraciones 001–004), `yunta/country_packs/` (`cl` y
  `lab`) y `db.write_tx` con rollback ante fallo de `COMMIT`. `GET /api/salud` informa migraciones.
- **Documentación:** la especificación técnica vive en `docs/work/mvp-cuadrillas/backend/` (ADR 0004 D3).
  Este slug la ejecuta y no la duplica.
- **Decisiones:** el Core implementa el P0 de los ADR 0002 y 0003; las funciones F02–F16 quedan como
  contratos y capacidades deshabilitadas. La ratificación del Core como etapa autorizada queda para T0.
- **Pendiente inmediato:** H2, servicios de dominio sobre los contratos de H1.
- **Autorizado:** `tzdata==2026.6` para `zoneinfo` en los *country packs* (2026-12-06).

### Estado por hito

| Hito | Estado | Nota |
|---|---|---|
| H0 Inventario | Completado | Baseline de salud ejecutado y registrado |
| H1 Contratos y esquema | Verificado | C01, C05 y C16 pasan; triggers I1–I8 |
| H2 Núcleo de dominio | No iniciado | — |
| H3 Runtime | No iniciado | — |
| H4 Recorrido vertical | No iniciado | — |
| H5 Congelamiento | No iniciado | — |
| H6 Cierre | No iniciado | — |

## Completado en esta sesión

- `feat/backend-core` reconciliada con `origin/develop` (`eadb21c`).
- H1: contratos, migraciones 001–004, triggers I1–I8, country packs, reloj inyectable y pruebas.
- `tzdata==2026.6` agregado a `app/backend/requirements.txt` con autorización registrada.
- `app/backend/README.md` documenta migraciones, country packs y las pruebas del Core.

**No se tocó:** `app/web/`, `optimization/`, `voice/`, `Dockerfile`, Railway, Meta ni datos.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q tests` en `app/backend` (Python 3.14.6, SQLite 3.50.4) | **28 pasan**; aviso de obsolescencia de Starlette |
| C01 · migraciones aplicadas y repetidas | 4 migraciones; segunda aplicación devuelve `[]`; checksum alterado aborta |
| C05 · SQL inválido por triggers I1–I8 | Rechazado con `IntegrityError`; rollback completo sin filas huérfanas |
| C16 · country pack `lab` | Auckland con DST (+13/+12), `XTS` y `en-US`; `cl` no está hardcodeado |
| `git status` tras H1 | Árbol limpio antes del commit |

**No verificado:** C02–C04, C06–C15, C17–C24, OpenAPI, servicio de dominio, build Docker de esta rama
ni ejecución contra `app/web/`.

## Problemas conocidos y bloqueos

1. Sin responsable confirmado ni ratificación del Core: T0 de `mvp-cuadrillas` sigue pendiente.
2. `app/web/` define tipos en `src/contracts/types.ts`; los DTO del Core deben reconciliarse con ellos
   antes de conectar HTTP (C17/C19).
3. `optimization/` ya está en `develop`; el puerto del optimizador debe respetar que el motor no escribe
   estado.
4. Los triggers I8 validan asientos por opción y capacidad del recurso por tramo con la misma
   `departure_at`; la asignación por intervalos con traslados variables queda para el servicio de H2.

## Siguiente acción

`[manual: usuario]` — En T0, confirmar responsable del slug y ratificar el Core como etapa autorizada.

`[agente]` — En `feat/backend-core`: H2 con servicios de trabajadores, faenas, asignaciones FIFO,
recuperación y llegadas sobre los contratos de H1; cubrir C02–C04, C07–C09, C13, C22 y C23.

## Criterios de aceptación pendientes

- [x] H1: C01, C05 y C16 ejecutados y registrados.
- [ ] C02–C24 ejecutados y registrados con SHA y comandos.
- [ ] Comando de *smoke* falla con código no cero si se viola una invariante.
- [ ] OpenAPI real, contrato de extensiones y guía de integración en la rama.
- [ ] Sin secretos ni datos personales.
- [ ] Rama integrada en `develop` con aprobación y handoff actualizado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y docs/work/backend-core/HANDOFF.md y PLAN.md. Después lee
docs/work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md y los ADR 0002, 0003 y 0004.
Acción manual: en T0, responsable y ratificación del Core.
Acción de agente: H2 en feat/backend-core (servicios de dominio) con C02–C04, C07–C09, C13, C22 y C23.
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
