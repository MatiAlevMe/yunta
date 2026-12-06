# HANDOFF - motor-confianza

**Slug:** `motor-confianza` · **Actualizado:** 2026-12-06 · **Sesion:** PLAN
**Rama / base:** `feat/motor-confianza` desde `origin/develop` · **Repositorio:** Yunta

## Objetivo

Abrir el motor puro de confianza para F09 Confianza Croma, F13 Yunta Proof, F10 Evaluacion
Bidireccional y F03 Perfil Laboral. La salida sera evidencia sintetica, explicable, versionada,
corregible y limitada por alcance.

## Estado actual

- **Git:** rama local creada desde `origin/develop`. No hay cambios de codigo ni dependencias.
- **Documentacion:** PLAN y HANDOFF creados para este slug. No se edito el slug `optimization-engine`.
- **Decisiones:** F09/F10/F13 permanecen como ampliacion por etapas segun ADR 0004 y el documento de integracion.
- **Pendiente inmediato:** aprobar la etapa de confianza y construir los contratos puros.
- **Pendiente de autorizacion:** fuentes externas, Croma/Firecrawl, datos reales, revision legal y privacidad.

### Estado por fase

| Fase | Estado | Nota |
|---|---|---|
| PLAN | Completada | Alcance F09/F13/F10/F03, matriz y riesgos documentados |
| BUILD | No iniciada | Requiere aprobacion de etapa o instruccion posterior |
| Integracion | No iniciada | El backend queda fuera de este slug |
| F15 / simulacion | No iniciada | No existe evidencia cuantitativa de confianza aun |

## Completado en esta sesion

- Se leyeron las reglas del repositorio, el mapa documental, el contexto, roadmap, ADR 0002/0003/0004,
  el plan del MVP, las propuestas F03/F09/F10/F13 y la integracion backend.
- Se verifico que `docs/work/optimization-engine/` ya pertenece al motor matematico. Por eso este
  trabajo usa `docs/work/motor-confianza/` y la rama ASCII `feat/motor-confianza`.
- Se definieron contratos previstos para procedencia, evidencia, Proof, evaluacion, apelacion y tarjeta.

**No se toco:** `app/backend/`, `app/web/`, `voice/`, `docs/plans/`, `docs/decisions/`,
`docs/work/mvp-cuadrillas/`, `optimization/` y el slug existente del motor matematico.

## Verificacion real

| Verificacion | Resultado |
|---|---|
| `git status --short` al iniciar | Arbol limpio |
| `git branch --show-current` | `feat/motor-confianza` |
| Lectura documental requerida | Completada para PLAN mode |
| Pruebas de confianza | No ejecutadas. No existe BUILD |

## Problemas conocidos y bloqueos

1. F09/F10/F13 estan fuera del P0 aprobado. El estado de esta feature no puede presentarse como
   certificacion, compliance oficial ni validacion de identidad.
2. Croma/Firecrawl son propuestas de proveedor. No hay consultas reales ni autorizacion para red.
3. El backend puede cambiar sus DTO. El adaptador se definira despues de estabilizar contratos puros.
4. No existe una metrica de confianza aprobada. El plan evita inventar un score.

## Siguiente accion

`[manual: usuario]` Confirmar si se autoriza la etapa experimental F09/F13/F10/F03 y la revision
legal/privacidad correspondiente. Si se autoriza, mantener datos sinteticos y sin red para P0.

`[agente]` Implementar T1, contratos puros de procedencia y validacion en `optimization/yunta_confianza/`.

## Criterios de aceptacion pendientes

- [ ] Contratos inmutables y validacion independiente.
- [ ] F09 con estados, vencimientos, fuentes y correccion.
- [ ] F13 con dos ACK de la misma version, idempotencia y disputa.
- [ ] F10 con denominadores, retiro, correccion y supresion de muestras pequenas.
- [ ] F03 referenciado por IDs, sin documentos ni datos personales.
- [ ] Tarjeta bilateral explicable y sin score punitivo.
- [ ] Suite sintetica reproducible y handoff actualizado con resultados reales.

## Prompt de continuacion

```text
Lee AGENTS.md, docs/README.md, docs/work/motor-confianza/PLAN.md y este HANDOFF.
Mantente en feat/motor-confianza. Implementa solo T1 en optimization/yunta_confianza/.
No toques app/backend, app/web, voice, docs/plans, docs/decisions ni mvp-cuadrillas.
Usa biblioteca estandar, IDs sinteticos y sin red. Ejecuta las pruebas reales y registra resultados.
Si el prompt y el HANDOFF discrepan, manda el HANDOFF.
```

## Referencias

- [PLAN](PLAN.md)
- [F09 Confianza Croma](../mvp-cuadrillas/features/09_Confianza_Croma.md)
- [F13 Yunta Proof](../mvp-cuadrillas/features/13_Yunta_Proof.md)
- [F10 Evaluacion Bidireccional](../mvp-cuadrillas/features/10_Evaluacion_Bilateral.md)
- [F03 Perfil Laboral](../mvp-cuadrillas/features/03_Perfil_Laboral.md)
- [Integracion backend](../mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
