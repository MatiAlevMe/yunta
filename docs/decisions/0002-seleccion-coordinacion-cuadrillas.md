# ADR 0002 — Selección de coordinación de cuadrillas agrícolas

- **Fecha:** 2026-12-05
- **Estado:** Aceptada con validación de usuarios pendiente
- **Decisores:** Equipo Track 4 y responsable del repositorio

## Contexto

La comparación de ocho direcciones dejó dos candidatos empatados en la matriz teórica: recuperación
agrícola/AgroRecovery y empleo estacional. El equipo también presentó un blueprint detallado de
coordinación laboral agrícola, pero su alcance completo no cabe en el tiempo disponible ni cumple la
regla de un solo corte vertical.

La recomendación se documenta antes de cerrar las entrevistas y pruebas de canal. Por tanto, esta ADR
elige una dirección de trabajo, no valida un mercado, un piloto, una marca ni resultados de impacto.

## Alternativas consideradas

1. **Coordinación de cupos para un contratista con base propia.** Un solo cliente operativo, dos faenas,
   trabajadores sintéticos, reserva, aceptación, lista de espera, aviso de no viaje y recuperación de
   una cancelación.
2. **AgroRecovery.** Captura offline de daños y preparación de un expediente para entrega humana, sin
   declararlo como FAS oficial.
3. **Prevención con ejecución.** Convertir señales fragmentadas en una orden de mitigación cerrada.
4. **Las otras cinco direcciones.** HarvestGuard, mantención, comercialización, abastecimiento y
   AgroReserve.
5. **Implementar el blueprint completo.** Incluye canal, voz multilingüe, optimización multifaena,
   *What-If*, Croma, exportaciones, dashboard, consentimiento y simulación en un solo plazo.

## Decisión

Se elige **coordinación de cupos y recuperación de cuadrillas agrícolas** como dirección del MVP. El
nombre de trabajo sigue siendo **Yunta**; el descriptor es “coordinación de cuadrillas”. No se cierra
una marca comercial ni se afirma disponibilidad de “Yunta”.

La promesa acotada es:

> Para un contratista que ya tiene su base de trabajadores, Yunta confirma quién tiene cupo antes de
> viajar, evita dobles compromisos entre faenas y recupera vacantes cuando alguien cancela.

Condiciones de la decisión:

1. **Un solo contratista y su base existente.** No se construye un marketplace abierto ni una bolsa de
   empleo pública.
2. **Dos faenas compatibles en el tiempo.** La demo debe probar cupos, incompatibilidad y reasignación.
3. **Una acción final trazable.** Reserva o confirmación explícita, aviso de no viaje, cancelación y
   reemplazo; no una postulación.
4. **Canal real probado.** El canal principal será texto en una vía real entre teléfonos. La voz es una
   mejora posterior, no un requisito para demostrar el núcleo.
5. **Motor determinista.** Las reglas de cupos, compatibilidad, expiración e idempotencia no dependen de
   un modelo generativo.
6. **Offline declarado con precisión.** Se puede capturar localmente una llegada o salida sin señal; la
   coordinación en vivo no se presenta como offline. SMS o llamada se prueban antes de prometerlos.
7. **Corte vertical obligatorio.** El alcance ejecutable se registra en
   [`2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md).
8. **El blueprint completo queda fuera.** Croma, documentos, alertas de vencimiento, voz multilingüe,
   exportaciones con formato de terceros, contratos, pagos y scoring no son requisitos del primer flujo.
9. **Fallback: AgroRecovery.** Se activa solo si falla el acceso a un contratista o a un canal real y,
   además, un agricultor o referente INDAP confirma el proceso de recuperación.
10. **Corrección de promesas.** WhatsApp, la mensajería sin app, el *What-If* y la optimización no se
    presentan como invenciones de Yunta. El diferencial es el cierre consistente del ciclo de cupos.

## Por qué no las demás

- **AgroRecovery** tiene impacto y encaje offline fuertes, pero su demo puede reducirse a un formulario
  con PDF y la entrega oficial no puede simularse. Queda como fallback.
- **Prevención con ejecución** depende de fuentes, autoridad y protocolos de seguridad que elevan el
  riesgo de sobrepromesa.
- **HarvestGuard** requiere datos de cultivo, capacidades logísticas y un socio que no están disponibles.
- **Mantención, comercialización y abastecimiento** necesitan un activo, comprador o proveedor real para
  probar su valor principal; sin ellos, la demo queda genérica.
- **AgroReserve** depende de inventario y confianza entre dos partes; un catálogo vacío no demuestra la
  reserva.
- **El blueprint completo** distribuye el esfuerzo entre demasiadas integraciones y reduce la
  probabilidad de terminar un flujo verificable. Se conserva como fuente de ideas, no como alcance.

## Consecuencias

- El equipo puede especificar e implementar un recorrido pequeño con una acción observable.
- La validación con empleador, trabajador y agricultor/INDAP sigue abierta y puede ajustar o revertir la
  decisión.
- La disponibilidad de un canal real es una puerta de continuidad, no un detalle de implementación.
- No se pueden usar cifras de impacto, compatibilidad con ERP, precios de competidores ni certificación
  de contratistas sin nueva evidencia.
- Cualquier prevalidación laboral o tratamiento de documentos requiere una decisión posterior y revisión
  legal; queda fuera del MVP.
- La marca “Yunta” sigue pendiente de verificación y el nombre comercial no está decidido.

## Puertas de continuidad

1. Un empleador o contratista describe una convocatoria reciente y confirma que el problema ocurre.
2. Un trabajador confirma cómo recibe ofertas, confirma y evita o no evita viajar sin cupo.
3. Dos teléfonos completan oferta, aceptación y cancelación por el canal elegido.
4. Dos aceptaciones simultáneas no superan los cupos y un mensaje duplicado no crea otra reserva.
5. Se distingue una captura local sin señal de una coordinación que requiere comunicación.

Si fallan las puertas 1 o 3, se evalúa el fallback con sus propias puertas. No se presenta ninguna de las
dos direcciones como validada por el solo hecho de esta ADR.

## Referencias

- [`../knowledge/candidatos.md`](../knowledge/candidatos.md)
- [`../knowledge/coordinacion-cuadrillas.md`](../knowledge/coordinacion-cuadrillas.md)
- [`../knowledge/competencia.md`](../knowledge/competencia.md)
- [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md)
- [`../archive/seleccion-proyecto/HANDOFF.md`](../archive/seleccion-proyecto/HANDOFF.md)
