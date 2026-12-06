# HANDOFF - what-if-descriptivo-economico

> **Archivado el 2026-12-06.** BUILD verificado; la integración al Core y la persistencia quedan
> diferidas en `BACKLOG.md` (B-122). No se mantiene activo sin contrato transaccional aprobado.

**Slug:** `what-if-descriptivo-economico` · **Actualizado:** `2026-12-06` · **Sesión:** BUILD
**Rama / base:** `feat/what-if-descriptivo-economico` / `develop` · **Repositorio:** Yunta

## Objetivo

Preparar F08 What-If prescriptivo y F14 What-If económico como biblioteca pura, read-only y lista para
integrarse después mediante contratos aprobados. La salida debe explicar déficits y cuantificar beneficio
estimado bajo supuestos declarados, sin reservar, convocar ni mutar cupos.

## Estado actual

- **Git:** rama de trabajo creada desde `origin/develop`; árbol limpio al iniciar.
- **Documentación:** PLAN revisado y handoff actualizado con implementación, contratos, pruebas y límites.
- **Decisiones:** F05 sigue siendo autoridad matemática; F08/F14 quedan como propuesta independiente del P0.
- **Pendiente inmediato:** revisión humana del contrato antes de conectarlo al Core.
- **Pendiente de autorización:** conexión al backend, persistencia, apply y cualquier dependencia nueva.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| PLAN | Aprobado | Alcance y contrato revisados. |
| BUILD | Implementado y verificado | Paquete puro F08/F14, puertos, economía y pruebas sintéticas. |
| Integración backend | Preparada | `ScenarioPort`/`EconomicsPort` consumibles. El Core aún no los registra. |

## Completado en esta sesión

- Verificación de rama, estado y últimos commits.
- Lectura de reglas, ADR 0002/0003/0004, MVP, F05/F08/F14/F15/F17 y contrato de integración.
- Implementación de `optimization/yunta_what_if/` con contratos F08, simulación, diagnóstico, recomendaciones,
  cálculo económico exacto y puertos de integración.
- Pruebas sintéticas de aislamiento, ganancia combinada, economía, rangos y regresión completa del motor.

**No se tocó:** motor F05, backend, frontend, voz, MVP P0, planes ni ADR.

## Verificación real

| Verificación | Resultado |
|---|---|
| `git status --short` al iniciar | Limpio |
| Rama | `feat/what-if-descriptivo-economico` desde `origin/develop` |
| Lectura documental | Ejecutada; ruta vigente `docs/work/mvp-cuadrillas/features/` |
| `python -m compileall -q optimization` | Correcto con Python 3.10.11. |
| `PYTHONPATH=optimization python -m unittest discover -s optimization/tests -p 'test_*.py'` | 52 pruebas, OK, 0 fallos. |
| Pruebas F08/F14 | 4 pruebas, aislamiento y economía exacta, OK. |
| `python -m pytest optimization/tests -q` | No ejecutable en los intérpretes disponibles porque `pytest` no está instalado. |

**No verificado:** implementación, optimalidad, simulaciones, integración, rendimiento y contratos runtime.

## Problemas conocidos y bloqueos

1. El snapshot F05 agrupa compromisos fijos. Confirmaciones, reservas y respuestas requieren evidencia
   de la misma lectura operacional. Si falta, el diagnóstico informa información parcial.
2. El Core actual no registra capacidades F08/F14. La integración efectiva requiere un cambio backend
   posterior y revalidación transaccional.

## Siguiente acción

`[manual: usuario]` — revisar el contrato de puertos y autorizar la conexión futura al Core cuando el backend
defina su ciclo transaccional.

`[agente]` — conservar este paquete como dependencia pura y preparar el adaptador del Core en un slug
separado cuando exista contrato de lectura consistente.

## Criterios de aceptación pendientes

- [x] Plan aprobado explícitamente.
- [x] Contratos F08/F14 implementados sobre la interfaz F05 existente.
- [x] Pruebas de diagnóstico, simulación, economía, aislamiento, determinismo y regresión ejecutadas.
- [x] Handoff actualizado con resultados reales antes de cualquier integración.
- [ ] Adaptador conectado al Core con transacción, persistencia y autorización aprobadas.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y este PLAN/HANDOFF. Revisa el contrato de puertos y la salida serializada.
No conectes el módulo al backend hasta que exista un contrato transaccional aprobado.
Si el prompt y el handoff discrepan, manda el handoff.
```
