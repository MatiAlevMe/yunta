# ADR 0004 — Alcance ampliado por etapas y ubicación de sus especificaciones

- **Fecha:** 2026-12-06
- **Estado:** Aceptada el 2026-12-06 por la coordinación documental (Matías). La ratificación del equipo
  y la asignación de responsables quedan para T0.
- **Decisores:** Equipo Track 4 (por ratificar); coordinación documental provisional
- **Relacionadas:** [`ADR 0002`](0002-seleccion-coordinacion-cuadrillas.md),
  [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md) y
  [especificación del MVP](../plans/2026-12-05-mvp-cuadrillas.md)

## Contexto

El 2026-12-06 se incorporaron a `develop` veinte documentos que describen una visión funcional amplia:
motor multifaena, *What-If*, Yunta Proof, evaluación bilateral, exportación, simulación de impacto y
agentes de perfilado. No son ADR: no registran una decisión con alternativas y consecuencias. Tampoco
son el P0: describen funciones que el ADR 0002 dejó fuera del corte vertical.

Además, el paquete se contradice con decisiones ya aceptadas. Propone PostgreSQL opcional, carpetas
`backend/`, `agents/` y `frontend/` en la raíz, estado `RESERVADA` que consume cupo, `POST /api/demo/reset`
por HTTP y montar el router `/api/voice`. El ADR 0003 fijó lo contrario: SQLite, una aplicación bajo
`app/`, la oferta no reserva cupo, reinicio solo por CLI y voz como biblioteca.

Los archivos se ubicaron en `docs/decisions/` y en una carpeta nueva `docs/yunta_features/`. Eso les da
una autoridad que no tienen y rompe las reglas de estructura de `AGENTS.md` §3.

## Alternativas consideradas

| Alternativa | Motivo de rechazo o elección |
|---|---|
| Aceptar la visión completa como alcance del MVP | Vacía el P0 congelado, promete funciones sin evidencia y contradice el ADR 0003 |
| Archivar y descartar el paquete | Pierde trabajo útil de especificación que el equipo pidió deliberadamente |
| Dejar los documentos en `docs/decisions/` | No son decisiones; un agente futuro los leería como contrato vigente |
| Promover todo a `docs/plans/` como aprobado | Ninguna etapa fue revisada, financiada ni probada |
| **Adoptar la visión por etapas y ubicar las especificaciones en el slug** | **Elegida** |

## Decisión

- **D1 · El P0 no cambia.** El corte vertical del ADR 0002 y la arquitectura del ADR 0003 siguen
  vigentes. Este ADR no reabre el alcance, el stack, el canal ni el despliegue del MVP.
- **D2 · La visión ampliada es hoja de ruta, no alcance comprometido.** Se reconoce como dirección
  documentada y por etapas. Nada fuera del P0 se implementa, activa ni presenta como producto sin una
  autorización por etapa registrada en un ADR o en una especificación aprobada.
- **D3 · Las especificaciones viven en el slug.** El paquete funcional queda en
  `docs/archive/mvp-cuadrillas/features/` y la integración de backend en
  `docs/archive/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`. No van en `decisions/`, no crean carpetas
  nuevas en la raíz de `docs/` y no pasan a `plans/` hasta su aprobación.
- **D4 · Precedencia documental.** Para arquitectura, persistencia, estados, API, eventos y QA manda el
  documento de integración de backend. Para comportamiento funcional mandan los archivos `00–17`. Ante
  cualquier contradicción con los ADR 0002 y 0003, mandan los ADR.
- **D5 · Estados de una función.** Cada función se registra como `propuesta`, `autorizada`,
  `implementada` o `probada`. Solo lo probado puede aparecer en el pitch o la demo.
- **D6 · Datos reales y funciones sensibles requieren puerta propia.** Verificación de identidad,
  documentos, evaluación, evidencia legal, exportación con datos personales y contacto real necesitan
  revisión de privacidad y legal, y autorización explícita antes de activarse.
- **D7 · La política de cupos sigue siendo FIFO.** La convocatoria optimizada por solver
  (`OPTIMIZED_WAVES`) requiere un ADR complementario. El motor y el *What-If* se presentan como
  capacidad prescriptiva y simulación, no como ejecución del baseline.
- **D8 · Las especificaciones no crean infraestructura.** No autorizan dependencias, servicios,
  migraciones, cuentas, despliegues ni secretos. Eso sigue requiriendo autorización en el momento
  (`AGENTS.md` §7).

## Consecuencias

- `docs/decisions/` recupera su convención `NNNN-tema.md` y solo contiene ADR.
- El slug `mvp-cuadrillas` crece con documentación de propuesta. Si alguna etapa se vuelve trabajo
  independiente, se abre un slug propio (por ejemplo `backend-core`) en lugar de editar este.
- Los límites de `PLAN.md` (≤300 líneas) y `HANDOFF.md` (≤175) se mantienen; el detalle de producto no
  entra en ellos.
- Cuando una etapa se autorice, su especificación se promueve a `docs/plans/` o se registra en un ADR,
  y el documento del slug se marca como superado.
- El repositorio conserva una sola fuente de verdad para el backend: el documento de integración
  fusionado. Las features describen comportamiento y no repiten su arquitectura.

## Verificación

- `docs/decisions/` solo contiene archivos `NNNN-tema.md`; no quedan `18_` ni `19_`.
- `docs/yunta_features/` ya no existe en la raíz de `docs/`.
- `docs/README.md` y `docs/decisions/README.md` enlazan este ADR y la ubicación del paquete.
- `grep` no encuentra referencias colgantes a las rutas anteriores.
- El `HANDOFF.md` del slug registra la decisión y su siguiente acción.

## Referencias

- [`0002-seleccion-coordinacion-cuadrillas.md`](0002-seleccion-coordinacion-cuadrillas.md)
- [`0003-arquitectura-mvp-cuadrillas.md`](0003-arquitectura-mvp-cuadrillas.md)
- `docs/archive/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`
- `docs/archive/mvp-cuadrillas/backend/PROVEEDORES_Y_EXTENSIONES.md`
- `docs/archive/mvp-cuadrillas/features/00_LEEME.md`
- [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md)
