# HANDOFF — release-trust-proof

> Máximo ~175 líneas. No es bitácora.

**Slug:** `release-trust-proof` · **Actualizado:** `2026-12-06` · **Sesión:** apertura del slug, ADR 0009 y línea base
**Rama / base:** `feat/release-trust-proof` desde `develop` (`431714e`) · **Repositorio:** Yunta

## Objetivo

Completar y verificar confianza (F09), verificación, Yunta Proof (F13), evaluación bilateral (F10) y
sincronización offline backend (F16) con datos sintéticos, banderas externas apagadas y límites explícitos.

## Estado actual

- **Git:** worktree `E:\repos\yunta-release-trust-proof` en rama local `feat/release-trust-proof`.
  `develop` local está actualizado a `origin/develop` (`431714e`) por fast-forward. Sin push.
- **Documentación:** ADR 0009 creado; slug con `PLAN.md` y este `HANDOFF.md`; índice actualizado.
- **Decisiones:** alcance autorizado con datos sintéticos y puertas para datos reales (ADR 0009).
- **Pendiente inmediato:** implementar T2–T8 del plan y verificar T9.
- **Pendiente de autorización:** integración en `develop`, push, merge y cualquier dato real o proveedor
  de identidad activo.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| T1 línea base | Hecho | 159 backend + 65 optimization verdes en el worktree |
| T2–T8 implementación | Pendiente | Ver `PLAN.md` |
| T9 regresión y handoff | Pendiente | Se actualiza este archivo al cerrar |

### Deudas con fecha

| Deuda | Revisión | Responsable | Criterio de cierre |
|---|---|---|---|
| Acreditación externa de identidad | Sin fecha | Por asignar | Proveedor autorizado y revisión de privacidad |
| Revisión legal de Croma (`B-123`) | Sin fecha | Por asignar | Contrato, cobertura y permiso verificados |

## Completado en esta sesión

- Línea base verificada en el worktree con venv local (incluye `tzdata` para Windows).
- ADR 0009, `PLAN.md`, `HANDOFF.md` y entradas de índice.

**No se tocó:** frontend, autenticación, motor de asignación, agentes LLM, WhatsApp.

## Verificación real

| Verificación | Resultado |
|---|---|
| `pytest -q app/backend/tests` (venv local) | **159 passed** |
| `pytest -q optimization/tests` (`PYTHONPATH=optimization`) | **65 passed** |

**No verificado:** pruebas de la etapa nueva (aún no implementadas).

## Problemas conocidos y bloqueos

1. `develop` local estaba 13 commits detrás; se avanzó por fast-forward a `origin/develop`, sin merge ni push.
2. En Windows falta la base de zonas horarias del sistema; el venv instala `tzdata` para las pruebas.

## Siguiente acción

`[manual: usuario]` — ninguna para el avance; revisar el ADR 0009 y confirmar la coordinación con el
Agente 1 sobre `engines_routes.py`.

`[agente]` — implementar T2 (evidencia tipada y flujo de revisión) y correr sus pruebas.

## Criterios de aceptación pendientes

- [ ] Evidencia tipada con fuente, alcance, fecha, vigencia, procedencia, responsable, limitaciones e historial.
- [ ] Alertas 30/14/7 deduplicadas y sin cancelar cupos.
- [ ] Croma acotado e identidad en revisión manual con acreditación externa pendiente.
- [ ] Proof completo con ACK bilateral de la misma versión e invalidación por cambio material.
- [ ] Evaluación bilateral con rectificación, retiro, apelación, versionado y denominadores.
- [ ] Sincronización offline backend con check-in/check-out y conflictos.
- [ ] Contratos y métricas sin doble conteo entregados.
- [ ] Regresión verde y handoff cerrado.

## Prompt de continuación

```text
Lee AGENTS.md, docs/README.md y el handoff del slug `release-trust-proof`.
Acción manual: revisar el ADR 0009 y la coordinación con el Agente 1 sobre `engines_routes.py`.
Acción de agente: implementar la siguiente tarea pendiente del PLAN.md y verificar con pytest.
Si el prompt y el handoff discrepan, manda el handoff. No integres en `develop` ni hagas push sin autorización.
```

## Referencias

- Plan: `PLAN.md`
- Decisión: `docs/decisions/0009-etapa-confianza-verificacion-yunta-proof.md`
- Contexto: `docs/PROJECT_CONTEXT.md` · Roadmap: `docs/ROADMAP.md` · Reglas: `AGENTS.md`
