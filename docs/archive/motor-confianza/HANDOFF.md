# HANDOFF — motor-confianza

> **Archivado el 2026-12-06.** BUILD verificado y publicado en `develop`; la integración con el Core y la
> prueba autenticada de Croma quedan diferidas en `BACKLOG.md` (B-123, B-107). No se mantiene activo sin
> autorización de etapa.

**Slug** `motor-confianza` · **Actualizado** 2026-12-06 · **Sesión** BUILD verificado
**Rama/base** `feat/motor-confianza` desde `origin/develop` · **Repositorio** Yunta

## Objetivo

Construir un motor explicable que vincule cada afirmación con evidencia de alcance conocido y
permita corregirla. Priorizar F09, después F13 y F10, con F03 como proyección de perfil.

## Estado actual

| Fase | Estado | Evidencia |
|---|---|---|
| PLAN | Revisado | Flujos, contratos, puertas y matriz de aceptación en PLAN.md. |
| BUILD | Verificado | Contratos, F09, F13, F10, tarjeta y puerto Croma sin red. |
| Croma | Documentación pública contrastada | Ley Chile con búsqueda y versiones. Dirección del Trabajo identificada en catálogo. Acceso de la cuenta y consultas reales pendientes. |
| Integración | Etapa posterior | Core conserva persistencia, control de acceso, llegadas y cupos. |

## Completado en BUILD

- Se sustituyó el plan centrado en entidades por un recorrido con decisiones y pruebas observables.
- Se delimitó Croma a normativa contextual en el primer corte. La verificación documental y de
  contratistas tiene fuentes y permisos independientes. El plan distingue fecha consultada,
  vigencia de la referencia y frescura de los datos.
- F13 reutiliza llegadas del Core como insumo y exige dos ACK de la misma versión. F10 informa
  declaraciones por ítem con controles de muestra y rectificación.
- `optimization/yunta_confianza/contracts.py` define contratos inmutables para fuentes, evidencia,
  Proof, evaluaciones, claims y tarjetas, con IDs tecnicos, timestamps explicitos y validacion.
- `engine.py` proyecta vencimientos, alertas 30/14/7, correcciones, apelaciones, Proof bilateral,
  ACK idempotentes, disputas, agregados por pregunta y tarjeta sin score global.
- `providers.py` define `NormativeProvider` y normaliza respuestas Croma. No realiza red ni acepta
  una referencia sin campos de cita.
- Las vistas se aislan por tenant y cada afirmacion conserva IDs de evidencia y fuente.
- Se corrigio una fuga potencial detectada durante la revision. Las tarjetas ahora filtran Proof y
  evaluaciones por `tenant_id` y sujeto antes de proyectar claims.

## Verificación real

- Git inició limpio en `feat/motor-confianza`. Se contrastaron F09, F13, F10 y el contrato de
  proveedores del repositorio.
- Se revisaron la referencia pública de Ley Chile y el catálogo de Croma. No se usaron
  credenciales ni se ejecutaron consultas autenticadas.
- `python -m unittest discover -s optimization/tests -q`, Python 3.10.11, **48 pruebas OK**.
- `uv python find 3.14 -m pytest optimization/tests -q`, Python 3.14.5, **48 pruebas y 29 subpruebas OK**.
- `git diff --check`, sin errores.

## Siguiente acción

`[manual: usuario]` Coordinar la aprobación de integración del adaptador con el backend y autorizar
por separado una prueba real de Croma con consulta normativa publica sin identificadores de sujetos.

`[agente]` Preparar el adaptador de contratos cuando el backend autorice la integración, preservando
las invariantes y el flujo puro verificado en este slug.

## Referencias

- [Plan](PLAN.md)
- [F09](../mvp-cuadrillas/features/09_Confianza_Croma.md)
- [F13](../mvp-cuadrillas/features/13_Yunta_Proof.md)
- [F10](../mvp-cuadrillas/features/10_Evaluacion_Bilateral.md)
- [F03](../mvp-cuadrillas/features/03_Perfil_Laboral.md)
- [Contrato de proveedores](../mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md)
- [Ley Chile en Croma](https://docs.usecroma.com/guides/chile/leychile)
- [Catálogo de Croma](https://docs.usecroma.com/llms.txt)
