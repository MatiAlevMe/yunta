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

## Mapa de capacidades propuesto (no vigente)

El equipo aportó una visión de cinco pilares para ordenar la conversación de producto. **No es una
arquitectura aprobada ni cinco módulos existentes**: no crea carpetas, servicios, slugs ni decisiones por
anticipado. El alcance ejecutable sigue siendo el del ADR 0002 y el MVP.

| Pilar | Visión propuesta | Subconjunto del P0 | Puerta antes de ampliarlo |
|---|---|---|---|
| **Agent** | Agente conversacional por WhatsApp y voz que captura información, identifica competencias y automatiza el contacto. | Adaptador de canal real de texto, oferta, respuesta y distinción de estados. La base de trabajadores ya existe. | Proveedor probado, voz y tratamiento de audio, evaluación de competencias y reglas contra filtros discriminatorios. |
| **Trust** | Prevalidación de identidad, acreditación de competencias, historial de jornadas y cumplimiento bilateral. | Solo hechos operacionales: aceptación, cancelación, asistencia registrada y bloqueo de doble compromiso. Sin sello ni índice. | ADR de confianza, revisión legal y de privacidad, fuente autorizada, corrección, apelación y evaluación de impacto. |
| **Optimizer** | Motor que asigna según competencias, disponibilidad, ubicación, transporte, horarios y restricciones. | Compatibilidad determinista y explicable con disponibilidad, horario, transporte y requisitos operacionales declarados. | Evidencia de que hace falta optimización adicional; presupuesto, explicabilidad y pruebas de sesgo. |
| **Recovery** | Detección de vacantes, cancelaciones e inasistencias con búsqueda automática de reemplazos. | Cancelación explícita, liberación del cupo, oferta al siguiente compatible y confirmación solo con aceptación. | Regla humana para cerrar una inasistencia y medir recuperación real; nunca confirmar a alguien por inferencia. |
| **Compliance** | Integración con Croma para consultar fuentes y asistir la revisión de requisitos laborales. | Ninguna integración. Solo límites visibles y prohibición de afirmar cumplimiento no verificado. | Memo de cobertura, términos, costo, privacidad, fuente y fecha; revisión legal y decisión posterior. |

Los pilares no reemplazan los requisitos transversales del proyecto: privacidad, accesibilidad, operación
sin conectividad confiable, `country-pack`, trazabilidad, datos sintéticos y demo honesta. Cualquier pilar
que pase a implementación necesita problema, usuario, alcance, verificación y responsable propios.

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

## Evaluación bidireccional diferida

La propuesta de evaluación bidireccional de los blueprints v6–v8 quedó **fuera del P0** y se implementó
después como etapa separada (ADR 0010). Incluye dos mecanismos distintos:

- trabajador → contratista: reporte de pago, horario, transporte y condiciones, agregado como índice de
  cumplimiento;
- contratista → trabajador: asistencia y disposición a reconvocar, usadas como prioridad para futuras
  faenas.

El P0 registra `ASISTIO` y `NO_ASISTIO` como hechos operacionales, igual que una cancelación. La etapa
posterior agrega evaluación bilateral con rectificación y apelación, pero no la convierte en ranking,
porcentaje de cumplimiento simulado ni prioridad automática de asignación.

### Riesgos

| Dimensión | Riesgo a resolver antes de evaluar |
|---|---|
| Legal y laboral | La prioridad histórica puede afectar el acceso al empleo aunque no expulse a nadie. Diferenciar por preferencias, asistencia o reportes sin sustento puede vulnerar reglas de no discriminación e idoneidad. Las afirmaciones sobre pago o condiciones también pueden generar disputas. |
| Datos y decisiones automatizadas | El régimen de la [Ley 21.719](https://www.bcn.cl/leychile/navegar?idLey=21719), vigente desde el 1 de diciembre de 2026, exige revisar finalidad, base de licitud, transparencia y derechos de los titulares. Si la priorización constituye una decisión automatizada con efecto relevante, también deben existir explicación, oposición, intervención humana y revisión. No se presume que un aviso o consentimiento resuelva el caso. |
| Sesgo | La respuesta voluntaria puede sobrerrepresentar a quien tiene mejor acceso digital o menos temor a represalias. La inasistencia puede deberse a transporte, salud o decisiones del empleador. Reconvocar solo a quienes ya trabajaron crea un círculo que perjudica a personas nuevas. “Buena evaluación” puede trasladar preferencias personales al motor. |
| Validez | Pagos parciales, atrasos, condiciones variables y emergencias no caben en respuestas binarias. Una respuesta no verifica un hecho; “avisó a tiempo” y “condiciones básicas” necesitan definiciones y contradicción. |
| Privacidad | La identidad queda vinculada a contratista, faena y respuesta aunque la vista sea anónima. En cuadrillas pequeñas la agregación puede permitir reidentificación. Audio y transcripción agregan datos, proveedores, retención y superficie de incidentes. |
| Agregación | Un porcentaje sin denominador, período, tasa de respuesta y número de respuestas es engañoso. Publicaciones sucesivas o filtros pequeños pueden revelar respuestas individuales. |
| Represalias y poder | El trabajador puede temer perder futuras convocatorias y el contratista puede castigar una respuesta negativa. Que la evaluación sea “positiva” o “sin listas negras” no elimina esa asimetría. |

La Dirección del Trabajo ha objetado el uso de registros para impedir contrataciones
([ORD. 1782/30](https://www.dt.gob.cl/legislacion/1624/w3-article-105416.html)) y ha exigido que los
antecedentes usados en selección se relacionen con idoneidad y capacidad
([ORD. 541/24](https://www.dt.gob.cl/legislacion/1624/w3-article-128171.html)). Son antecedentes para una
revisión jurídica específica, no una conclusión legal sobre este diseño.

### Puertas post-MVP

1. Validar el problema por separado con trabajadores y contratistas, incluida la posibilidad de
   represalias y la comprensión de las preguntas.
2. Decidir qué mecanismo se investiga; no asumir que ambas direcciones tienen el mismo riesgo.
3. Empezar con retroalimentación privada y operacional, sin índice público, sin prioridad automática y
   sin compartir historial entre contratistas.
4. Realizar evaluación de impacto, revisión legal y definición de finalidad, base de licitud,
   responsables, encargados, acceso, retención, rectificación, supresión, oposición y apelación.
5. Definir hechos observables, tratamiento de la falta de respuesta, denominadores, ventanas de tiempo y
   corrección de errores.
6. Definir agregación con tamaño mínimo de cohorte, supresión de grupos pequeños y protección contra
   reidentificación por filtros o publicaciones sucesivas. El umbral requiere revisión especializada; no
   se inventa aquí.
7. Probar sesgo, seguridad y abuso, y mantener revisión humana antes de cualquier efecto en asignación.
8. Crear un ADR nuevo antes de diseñar o implementar. Sin esas puertas, la evaluación no entra ni como
   piloto.

La interpretación comercial y sus demás hipótesis viven en
[`estrategia-comercial.md`](estrategia-comercial.md).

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
- [`estrategia-comercial.md`](estrategia-comercial.md): canvas, hipótesis de negocio y límites del pitch.
- [`candidatos.md`](candidatos.md): comparación de las ocho direcciones.
- [`competencia.md`](competencia.md): AgroJob, MiEst, Ganaz, Crew Check, portales y sustitutos.
- [`offline-internacional.md`](offline-internacional.md): límites de canales y captura local.
- [`agentes-confiables.md`](agentes-confiables.md): alcance, costo, evaluación y degradación.
- [`track-4.md`](track-4.md): rúbrica y encaje con industrias olvidadas.
