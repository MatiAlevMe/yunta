# Coordinación de cuadrillas agrícolas

> Dirección elegida como corte inicial del MVP. **No valida un piloto ni un mercado.** La decisión y sus
> condiciones viven en el [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md) y el
> alcance ejecutable en la
> [`especificación del MVP`](../plans/2026-12-05-mvp-cuadrillas.md). Este documento conserva el problema,
> el flujo y los límites reutilizables; el nombre comercial sigue pendiente.

## Problema

La oferta y la demanda de trabajo agrícola de temporada se coordinan con llamadas, mensajes, contactos
informales y convocatorias presenciales. El resultado posible es:

- personas que viajan a una faena sin cupo confirmado;
- cuadrillas incompletas mientras otro predio cercano tiene disponibilidad;
- dobles compromisos por horarios incompatibles;
- cancelaciones que no se recuperan a tiempo;
- carga administrativa para confirmar, avisar y preparar la asistencia.

El problema no es solo publicar ofertas. Es mantener un estado consistente entre varias faenas, cupos,
personas, transporte y aceptación explícita.

## Usuarios

| Actor | Necesidad |
|---|---|
| Trabajador de temporada | Saber si hay cupo antes de viajar, entender condiciones y aceptar o rechazar |
| Contratista o productor | Cubrir faenas con personas compatibles, reducir ausencias y recuperar vacantes |
| Encargado de operación | Ver cobertura, lista de espera, cancelaciones y bloqueos |
| Organización de apoyo | Entender brechas agregadas sin acceder a datos personales innecesarios |

El cliente pagador propuesto es un contratista o encargado que ya tiene una base de trabajadores. Es una
hipótesis comercial, no una disposición a pagar validada. El piloto y el modelo de negocio siguen sin
definirse.

## Dirección seleccionada

La decisión reduce el alcance a **un contratista, su base existente y dos faenas**. No se construye un
marketplace abierto ni una bolsa de empleo pública. La promesa es confirmar el cupo antes del viaje,
impedir dobles compromisos y recuperar una vacante cuando alguien cancela.

La selección es una decisión de producto para el siguiente corte, no una conclusión de las entrevistas.
Las puertas de validación y el fallback AgroRecovery están en el ADR.

## Flujo de ciclo cerrado

```text
Necesidad de una o más faenas
  → estructuración y confirmación de la oferta
  → disponibilidad de trabajadores
  → propuesta de compatibilidad
  → reserva temporal
  → aceptación explícita
  → confirmación, lista de espera o aviso "no viajes"
  → recordatorio y reconfirmación
  → cancelación o asistencia
  → recuperación de vacante o cierre
```

La acción final no es una postulación. Es una **reserva o confirmación trazable** que evita un viaje
inútil o permite recuperar una vacante. La asistencia se registra por separado de la confirmación.

## Reglas mínimas

1. Una persona no puede quedar confirmada en dos faenas incompatibles.
2. Confirmados y reservas activas no pueden superar los cupos publicados.
3. No existe confirmación sin aceptación explícita.
4. Una reserva vencida no se convierte en confirmación silenciosa.
5. Una cancelación no libera el cupo hasta aplicar una regla explícita.
6. Falta de respuesta no equivale a rechazo ni a inasistencia.
7. El estado persistido es la fuente de verdad, no el historial de mensajes.
8. Los reintentos y webhooks duplicados no crean una segunda reserva.

## Diferenciación posible

La oportunidad no es “otra bolsa de empleo” ni “otra app con perfil y match”. Es una capa de
coordinación posterior al descubrimiento de la oferta:

- múltiples faenas y cupos en una misma decisión;
- reserva y aceptación explícita;
- lista de espera y aviso claro de no viajar;
- recuperación de vacantes;
- restricciones de transporte u horario visibles;
- canal sin instalar una aplicación;
- estado operacional compartido entre quien ofrece y quien trabaja.

El canal puede ser WhatsApp con voz, pero eso no basta como diferenciador. La mensajería sin app, la
reconfirmación por SMS y la reposición de turnos ya existen en productos internacionales. El valor a
validar está en la **consistencia del ciclo de cupos entre varias faenas**, no en la simpleza del canal.

## Competencia observada

AgroJob declara una beta Android desde el 2026-03-28, con perfil, ofertas por región, *match* y
postulación directa. La página oficial de MiEst declara reclutamiento, contratos y un portal de empleo
compartible por WhatsApp o QR. Ganaz declara SMS bidireccional traducido y alertas de ausencia, y Crew
Check declara comunicación y confirmaciones por SMS sin aplicación. SWARM documenta planificación
laboral y de transporte con escenarios *What-If* para operaciones de gran escala.

La diferencia que Yunta puede explorar es la coordinación transaccional de cupos y la recuperación
operativa, no afirmar que ningún competidor tiene mensajería, voz, *matching* o reemplazo de turnos. La
tabla completa, las fuentes y los límites de cada declaración viven en
[`competencia.md`](competencia.md).

## Corte vertical seleccionado

El MVP obligatorio debe ser un recorrido pequeño y verificable:

| Pieza | Alcance mínimo |
|---|---|
| Faenas | Dos faenas con cupos y condiciones distintas, en horario superpuesto |
| Personas | 8–10 trabajadores sintéticos con disponibilidad y restricciones |
| Entrada | Un canal real de texto elegido y probado entre dos teléfonos |
| Matching | Compatibilidad explicable, orden explícito y bloqueo de doble compromiso |
| Cupos | Oferta, aceptación, lista de espera, vencimiento y aviso de no viaje |
| Contingencia | Una cancelación con recuperación de vacante y aceptación explícita |
| Offline | Una llegada capturada en modo avión y sincronizada una sola vez |
| Salida | Panel con estados; CSV genérico solo si se implementa |
| Evidencia | Historial de eventos y límites visibles, sin fuentes inventadas |

Quedan fuera del MVP:

- contrato, pago o liquidación;
- firma o certificación oficial;
- prevalidación documental, OCR y vencimiento de documentos;
- voz multilingüe, *What-If* y optimización de flota;
- integración declarada con Croma, Mi DT, MiEst u otro sistema;
- app móvil nativa;
- ranking reputacional o predicción de inasistencia;
- integración institucional no verificada.

## Límite de conectividad

WhatsApp requiere datos. No cumple por sí solo el escenario L1 de Yunta —sin datos móviles, con
cobertura telefónica— ni el escenario sin señal.

Si se elige este flujo:

- declarar el límite en la demo y en la propuesta;
- no afirmar “funciona offline” porque el estado se conserve en el servidor;
- probar SMS o llamada solo si se implementan de verdad;
- mantener una alternativa de lectura y confirmación por texto;
- registrar el estado de entrega del canal sin confundirlo con aceptación.

## Evidencia y verificación

El flujo utiliza fuentes y cifras que deben contrastarse con su publicación primaria antes de un
pitch. No se incorporan aquí los valores del documento interno.

Reglas:

- No usar cifras de demanda, informalidad o desempleo sin fuente primaria y fecha.
- No presentar una simulación como piloto.
- No afirmar que una empresa está “verificada” por consultar una fuente pública.
- Croma puede citar normativa o evidencia disponible; no certifica identidad, solvencia ni
  cumplimiento.
- Una consulta sin resultados se muestra como “no verificable”, no como falta de infracciones.
- No usar RUT, documentos, fotos de cédulas ni antecedentes penales en la demo.
- No filtrar por nacionalidad, idioma, origen ni atributos sensibles.
- No crear listas negras por inasistencia.
- Toda prevalidación laboral requiere revisión legal y de privacidad antes de implementarse.

## Métricas a validar

Las metas del documento interno son hipótesis, no resultados. Antes de prometerlas hay que medir:

- viajes realizados sin cupo;
- jornadas cubiertas y asistencia real;
- tiempo administrativo por convocatoria;
- vacantes recuperadas después de una cancelación;
- dobles compromisos y confirmaciones sin aceptación;
- comprensión de condiciones por parte del trabajador;
- porcentaje de personas que completan el canal sin ayuda.

No se atribuyen mejoras a la app si provienen de más trabajadores, más vehículos o mejores salarios.

## Preguntas de validación

1. ¿Quién decide hoy los cupos y cómo avisa que no hay espacio?
2. ¿Cuántos viajes sin cupo ocurren y con qué frecuencia?
3. ¿Qué restricción impide cubrir una faena: personas, transporte, horario o condiciones?
4. ¿Qué canal usan realmente quienes trabajan en terreno?
5. ¿Qué datos están dispuestos a entregar y cuáles no?
6. ¿Qué significa “confirmado” para un trabajador y para un contratista?
7. ¿Qué ocurre cuando alguien cancela o no responde?
8. ¿Qué revisión legal se exige antes de hablar de habilitación o verificación?

## Relación con otros documentos

- [`../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../decisions/0002-seleccion-coordinacion-cuadrillas.md):
  decisión, descartes, puertas y fallback.
- [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md): requisitos,
  escenario y pruebas del corte vertical.
- [`candidatos.md`](candidatos.md): comparación de las ocho direcciones.
- [`competencia.md`](competencia.md): AgroJob, MiEst, Ganaz, Crew Check, portales y sustitutos.
- [`offline-internacional.md`](offline-internacional.md): límites de canales y captura local.
- [`agentes-confiables.md`](agentes-confiables.md): alcance, costo, evaluación y degradación.
- [`track-4.md`](track-4.md): rúbrica y encaje con industrias olvidadas.
