# HANDOFF — motor-confianza

**Slug** `motor-confianza` · **Actualizado** 2026-12-06 · **Sesión** PLAN revisado
**Rama/base** `feat/motor-confianza` desde `origin/develop` · **Repositorio** Yunta

## Objetivo

Construir un motor explicable que vincule cada afirmación con evidencia de alcance conocido y
permita corregirla. Priorizar F09, después F13 y F10, con F03 como proyección de perfil.

## Estado actual

| Fase | Estado | Evidencia |
|---|---|---|
| PLAN | Revisado | Flujos, contratos, puertas y matriz de aceptación en PLAN.md. |
| BUILD | Pendiente | T1 tras registrar autorización de etapa según ADR 0004. |
| Croma | Documentación pública contrastada | Ley Chile con búsqueda y versiones. Dirección del Trabajo identificada en catálogo. Acceso de la cuenta y consultas reales pendientes. |
| Integración | Etapa posterior | Core conserva persistencia, control de acceso, llegadas y cupos. |

## Completado en esta sesión

- Se sustituyó el plan centrado en entidades por un recorrido con decisiones y pruebas observables.
- Se delimitó Croma a normativa contextual en el primer corte. La verificación documental y de
  contratistas tiene fuentes y permisos independientes. El plan distingue fecha consultada,
  vigencia de la referencia y frescura de los datos.
- F13 reutiliza llegadas del Core como insumo y exige dos ACK de la misma versión. F10 informa
  declaraciones por ítem con controles de muestra y rectificación.

## Verificación real

- Git inició limpio en `feat/motor-confianza`. Se contrastaron F09, F13, F10 y el contrato de
  proveedores del repositorio.
- Se revisaron la referencia pública de Ley Chile y el catálogo de Croma. No se usaron
  credenciales ni se ejecutaron consultas autenticadas.
- Sesión documental. Sin pruebas de software ejecutadas.

## Siguiente acción

`[manual: usuario]` Coordinar el registro de la autorización de etapa sintética en ADR o
especificación aprobada. La prueba real de Croma se autoriza por separado y queda acotada a
una consulta normativa pública sin identificadores de sujetos.

`[agente]` Tras esa autorización, implementar T1 en la rama local y registrar pruebas reales
antes de avanzar a T2.

## Referencias

- [Plan](PLAN.md)
- [F09](../mvp-cuadrillas/features/09_Confianza_Croma.md)
- [F13](../mvp-cuadrillas/features/13_Yunta_Proof.md)
- [F10](../mvp-cuadrillas/features/10_Evaluacion_Bilateral.md)
- [F03](../mvp-cuadrillas/features/03_Perfil_Laboral.md)
- [Contrato de proveedores](../mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md)
- [Ley Chile en Croma](https://docs.usecroma.com/guides/chile/leychile)
- [Catálogo de Croma](https://docs.usecroma.com/llms.txt)
