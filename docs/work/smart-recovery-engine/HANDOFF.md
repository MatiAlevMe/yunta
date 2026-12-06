# HANDOFF — smart-recovery-engine

**Slug** `smart-recovery-engine` · **Actualizado** 2026-12-06 · **Sesión** PLAN
**Rama/base** `feat/smart-recovery-engine` desde `origin/develop` · **Repositorio** Yunta

## Objetivo

Evaluar recuperación y continuidad F07 usando el solver F05 en memoria.

## Estado actual

| Fase | Estado | Evidencia |
|---|---|---|
| PLAN | Preparada | F07 reconciliada con ADR y contratos H1 |
| BUILD | Pendiente de ejecutar | Función pura y pruebas según PLAN |
| Core / F15 | Pendiente | H2 y simulación dinámica aún fuera de esta entrega |

## Verificación real

- Base `4a8e1e7` con árbol limpio al abrir rama. Se inspeccionaron contratos, migraciones y árbol
  del backend. Incluye `Vacancy` y `recovery_attempts`; el servicio aparece en la propuesta de H2.

## Siguiente acción

`[manual: usuario]` — ninguna para el BUILD aislado.

`[agente]` — implementar y probar T2–T5 del PLAN con F05 existente.

## Referencias

- [Plan](PLAN.md)
- [F07](../mvp-cuadrillas/features/07_Recuperacion_Continuidad.md)
- [Integración](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
