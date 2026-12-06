# ADR 0005 — Cierre de la selección sin evidencia consolidada

- **Fecha:** 2026-12-06
- **Estado:** Aceptada el 2026-12-06 por la coordinación documental (Matías). La ratificación del equipo
  queda pendiente.
- **Decisores:** Equipo Track 4 (por ratificar); coordinación documental provisional
- **Relacionadas:** [`ADR 0002`](0002-seleccion-coordinacion-cuadrillas.md),
  [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md),
  [`ADR 0004`](0004-alcance-ampliado-por-etapas.md) y [`BACKLOG.md`](../../BACKLOG.md)

## Contexto

`seleccion-proyecto` se abrió para validar con usuarios la dirección del ADR 0002 antes de declararla
validada. Sus criterios de cierre exigían revisar y aplicar los formularios, obtener respuestas elegibles
y conversaciones con contratista, trabajador y agricultor/referente INDAP, probar el canal real y
consolidar conclusiones agregadas en `docs/knowledge/`.

Al 2026-12-06 el repositorio no contiene respuestas agregadas, entrevistas ni resultado de una prueba de
canal. `BACKLOG.md` mantiene abiertos B-002 (validación con tres perfiles) y B-010 (canal real). Mientras
tanto, `mvp-cuadrillas` avanzó con datos sintéticos, el ADR 0003 aceptado y un backend mínimo desplegado.

Mantener `seleccion-proyecto` como slug activo sin evidencia registrada da la impresión de una validación
en curso y duplica la fuente de estado del trabajo real.

## Alternativas consideradas

| Alternativa | Motivo de rechazo o elección |
|---|---|
| Archivar como completado | No hay evidencia en el repositorio; afirmarlo violaría la regla de verificación real |
| Mantener el slug activo hasta consolidar evidencia | El equipo decidió cerrarlo; sin trabajo registrado se vuelve documentación inerte |
| Borrar el slug | Nada se borra: el antecedente se conserva congelado |
| **Cerrar sin evidencia consolidada, archivar y mantener la deuda abierta** | **Elegida** |

## Decisión

- **D1 · Cierre administrativo.** `seleccion-proyecto` se cierra el 2026-12-06 y se archiva en
  `docs/archive/seleccion-proyecto/`.
- **D2 · Sin declaración de validación.** El cierre no declara validada la dirección, el canal, el mercado
  ni la disposición de pago. El ADR 0002 sigue vigente como dirección elegida.
- **D3 · Deuda visible.** La validación pendiente permanece en `BACKLOG.md` (B-002 y B-010) y en el
  `HANDOFF.md` de `mvp-cuadrillas`.
- **D4 · Validación futura.** Cualquier validación posterior se registra en `docs/knowledge/` y, si cambia
  la dirección o el fallback, requiere un ADR nuevo; no se reabre el slug archivado.

## Consecuencias

- **Positivas:** una sola fuente de estado activa para la implementación; el cierre no simula evidencia;
  el antecedente queda disponible para consulta.
- **Negativas:** el recordatorio de validación deja de estar en el índice de trabajos activos; se mitiga
  manteniendo B-002 y B-010 abiertos y la referencia en el handoff activo.
- **Riesgo aceptado:** avanzar el MVP sin validación consolidada. Esto no autoriza presentar la demo como
  piloto ni afirmar validación de mercado, canal o impacto.

## Referencias

- [`ADR 0002`](0002-seleccion-coordinacion-cuadrillas.md)
- [`ADR 0003`](0003-arquitectura-mvp-cuadrillas.md)
- [`ADR 0004`](0004-alcance-ampliado-por-etapas.md)
- [`HANDOFF archivado`](../archive/seleccion-proyecto/HANDOFF.md)
- [`BACKLOG.md`](../../BACKLOG.md)
- [`MVP de coordinación de cupos`](../plans/2026-12-05-mvp-cuadrillas.md)
