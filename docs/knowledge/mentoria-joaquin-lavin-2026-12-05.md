# Mentoría externa — confianza, verificación y formalización

> **Síntesis no literal de una mentoría, no una decisión de producto.** La conversación ocurrió el
> 2026-12-05 con Joaquín Lavín en el contexto de Hack Infra Futuro 2026. Este documento resume ideas y
> separa lo conversado de las propuestas del equipo. No valida mercado, canal, modelo de negocio ni
> viabilidad legal.

## Fuente y límites

- **Fuente privada:** audio y transcripción conservados fuera de Git. No se incorporan el audio, el DOCX,
  la transcripción cruda ni datos de contacto.
- **Revisión directa:** la transcripción disponible se revisó completa y llega hasta `05:45`. Es automática,
  contiene errores, frases incompletas y nombres de instituciones distorsionados; no se usan citas
  textuales ni cifras del audio como evidencia.
- **Atribución:** el DOCX no identifica formalmente a los hablantes. La separación entre equipo y mentor se
  infiere del diálogo y coincide con esta síntesis; no se verificó la identidad por voz.
- **Naturaleza:** opiniones y recomendaciones de un mentor externo. No constituyen compromiso de Corfo,
  Startup Chile, una institución pública ni un empleador.
- **Regla:** cualquier idea que cambie el MVP requiere análisis, evidencia y un ADR; no se implementa por
  aparecer en la conversación.

## Ideas rescatadas

| Tema | Señal de la mentoría | Interpretación para Yunta |
|---|---|---|
| Coordinación informal | El reclutamiento agrícola de temporada sigue siendo rudimentario y fragmentado. | Refuerza el problema de coordinación, pero no reemplaza entrevistas ni mediciones. |
| Trabajo migrante | Se mencionan trabajadores nacionales y extranjeros, especialmente temporadas con trabajadores bolivianos y situación de visas. | Existe una oportunidad de formalización y claridad documental; también un riesgo alto de discriminación y promesas legales. No usar nacionalidad u origen para ordenar personas. |
| Formalización | Digitalizar y ordenar la relación podría reducir explotación y dar visibilidad al empleador y a la autoridad. | Es una hipótesis de valor con consecuencias laborales, migratorias y de privacidad. Requiere revisión legal antes de mostrarse como solución. |
| Confianza y verificación | El empleador necesita confiar en que las personas están aptas, son responsables y tienen sus papeles en orden; se propone un sello o certificación. | La confianza puede ser un diferenciador, pero “verificado” exige una fuente real, alcance, vigencia, corrección y apelación. Un sello visual no verifica por sí solo. |
| Modelo de negocio | No está resuelto quién paga: se exploran suscripción del empleador, un pago bajo del trabajador y financiamiento público. | Sigue siendo una hipótesis abierta. La decisión vigente del canvas es que el trabajador no paga; no se cambia sin evidencia. |
| Financiamiento | Se recomienda con énfasis explorar Startup Chile y Corfo. | Es una recomendación de financiamiento, no una ruta validada, postulación, contacto ni compromiso. No debe aparecer como respaldo en el pitch. |
| Alcance internacional | La aplicación podría conectar personas desde su país de origen con empleadores chilenos y dar visibilidad pública. | Es una visión de largo plazo con requisitos migratorios, laborales, de datos y de interoperabilidad no disponibles. Fuera del P0. |
| Diferenciación | La confianza y la formalización podrían distinguir a Yunta de un portal o una app de matching. | Hipótesis a validar; la competencia declara funciones de verificación y cumplimiento, por lo que no se afirma exclusividad. |

## Verificación directa de atribuciones

La revisión de la transcripción permite precisar el alcance de lo conversado:

| Tema | Lectura verificada |
|---|---|
| Confianza | El mentor insistió en la confianza y en algún tipo de verificación o certificación como posible diferenciación y argumento de venta. Es una recomendación fuerte, no una validación de disposición de pago. |
| Formalización | Planteó que ordenar o formalizar la relación podría reducir explotación y dar visibilidad. Es una hipótesis de impacto; no demuestra que una aplicación produzca ese resultado. |
| Trabajo internacional | Mencionó trabajadores nacionales y extranjeros, incluidos temporeros bolivianos, pero reconoció no saber cuántos son ni si ya vienen contratados. Preguntó por visas sin resolver el punto. |
| Prearribo | Sugirió explorar que una persona conozca desde su país al empleador y las condiciones antes de viajar. No especificó canal, voz, verificación de visas ni integración pública. |
| Financiamiento | Recomendó con énfasis explorar Startup Chile y Corfo. No afirmó elegibilidad, contacto, postulación ni respaldo institucional. |
| Modelo de negocio | Exploró un cobro bajo al trabajador y luego se inclinó por que paguen los empleadores. No cerró un modelo ni validó disposición de pago. |
| Nicho | Mencionó productores medianos que entran en cereza y avellano europeo como posible segmento. Es una pista de prospección, no una medición de mercado. |

La conversación **no especifica ni respalda** las implementaciones concretas de audio, WhatsApp,
ElevenLabs, Croma, *swipe*, boletas o liquidaciones, evaluación bidireccional, prioridad por historial,
*What-If*, B0/B1/B2, exportaciones a ERP o un stack determinado. Tampoco contiene el caso de “100 personas
para 50 cupos”. Esos elementos pueden tener otras fuentes, pero no deben atribuirse a esta mentoría.

La recomendación de certificar la calidad general de una persona es más amplia que verificar un hecho
acotado. Adoptarla como sello, ranking o criterio de asignación abriría riesgos de discriminación,
privacidad, represalias y falsa confianza. El P0 solo registra hechos operacionales y no crea un sello.

## Propuestas del equipo derivadas de la mentoría

Estas ideas **no son citas del mentor** ni funcionalidad aprobada:

1. **Descubrimiento tipo *swipe*.** Explorar tarjetas de trabajadores u oportunidades con filtros y
   verificación. Podría probarse después de validar el flujo de cupos; no reemplaza aceptación explícita,
   lista de espera ni recuperación.
2. **Capa de confianza y verificación.** Mostrar identidad, documentos, visas o experiencia con estados y
   fuentes claras. Requiere proveedores, consentimiento, retención, corrección y reglas anti-discriminación.
3. **Back office para contratistas.** Boletas, liquidaciones, facturas y documentos legales con apoyo de
   Croma. Es un producto distinto y de alto riesgo; fuera del P0.
4. **Trámites legales dentro de la app.** Orientación para trabajadores nacionales e internacionales,
   incluyendo personas mayores o con menos recursos, facilidad de uso y tolerancia a conectividad
   limitada. Debe ser información oficial citada, no asesoría automática ni promesa de aprobación.
5. **Financiamiento y valor para empleadores.** Explorar Corfo, Startup Chile o beneficios para el
   empleador no cambia la prioridad de validar primero quién paga y por qué.
6. **Analogía Airbnb.** La confianza fue una barrera de adopción en plataformas de dos lados. Es una
   analogía útil para investigar, no evidencia de que Yunta tendrá el mismo resultado.

## Comparativa desde los ojos del temporero

![Comparativa hipotética del temporero](assets/comparativa-temporero-2026-12-05.png)

- **Asset original:** PNG de 1083 × 688, incorporado sin modificar.
- **SHA-256:** `22ba4987674d873d0f30cee1cf2e84c6540dc23e49e62961b1013f8dd6b59e5c`.
- **Naturaleza:** material de comunicación e hipótesis, no estudio de usuarios ni promesa validada.

Lectura responsable:

| Mensaje de la imagen | Límite |
|---|---|
| “Sin Yunta” implica filas, incertidumbre y formularios complejos. | Es una descripción hipotética del método actual; debe contrastarse con relatos. |
| La respuesta por audio de WhatsApp reduce fricción. | El P0 usa texto real; audio es P1 y WhatsApp no está confirmado como proveedor. |
| “Índice de cumplimiento real del contratista”. | La evaluación bidireccional está fuera del P0; no existe índice real ni verificado. |
| “Cero viajes en vano”. | Es una aspiración de impacto. No se promete cobertura ni eliminación total de viajes. |
| Continuidad durante la temporada. | Depende de más faenas y de un piloto; no está demostrado. |
| “Beneficio real” para el trabajador. | Debe medirse con usuarios y línea base; no atribuirse a la demo. |

La comparativa sirve para explicar el problema y preparar preguntas de validación. No debe presentarse como
resultado, como producto existente ni como prueba de que el trabajador prefiere ese flujo.

## Efecto en el MVP

El P0 incorpora un **prototipo para mostrar el producto a contratistas y trabajadores**, pero no una
plataforma laboral completa:

- Dos roles visuales: contratista que administra faenas y trabajador que busca y acepta cupos.
- La hipótesis vigente es que el contratista sea el cliente pagador y el trabajador acceda sin pago; no está
  validada. No se crea un tercer rol “empleador” en el P0 salvo que el equipo lo defina después.
- Confianza y verificación permanecen en la zona futura y no afirman antecedentes comprobados; no muestran
  sellos ni estados que parezcan verificación real.
- Boletas, liquidaciones, facturas y trámites aparecen solo como flujo futuro o maqueta, sin validez legal ni
  integración real con Croma.
- El descubrimiento tipo *swipe* y el alcance internacional quedan fuera del corte vertical.
- No se usan documentos, visas, antecedentes ni datos reales de trabajadores.

## Riesgos de producto, legales y de confianza

1. **Intermediación laboral:** no convertirse en empleador, agencia de colocación ni responsable de
   contratación sin marco legal.
2. **Verificación engañosa:** un sello sin fuente verificable crea falsa confianza y puede perjudicar a
   trabajadores.
3. **Discriminación:** documentos, nacionalidad, edad, salud o situación migratoria no pueden filtrar
   oportunidades sin justificación legal.
4. **Privacidad y retención:** documentos de identidad, visas, datos de pago y antecedentes son datos
   sensibles o de alto impacto.
5. **Obligaciones tributarias y laborales:** boletas, facturas, liquidaciones y contratos requieren revisión
   experta y proveedores autorizados.
6. **Modelo de negocio:** cobrar al trabajador puede excluir a quienes más necesitan el servicio y afectar
   la narrativa de acceso.
7. **Alcance internacional:** no prometer integración con gobiernos, visas o sistemas extranjeros.
8. **Prototipo confundido con producto:** toda pantalla ficticia debe llevar marca visible y una explicación
   de lo que no hace.

## Preguntas abiertas para validación y producto

1. ¿La confianza y la verificación son un dolor principal del contratista o una hipótesis del mentor?
2. ¿Qué significa “verificado” de forma observable, corregible y no discriminatoria?
3. ¿La verificación debe ser un producto posterior, una alianza o solo información declarada?
4. ¿Qué pantallas del prototipo necesitan contratista y trabajador para comprender el flujo de cupos?
5. ¿Cómo se muestran boletas, liquidaciones y Croma sin sugerir que ya funcionan?
6. ¿Qué parte del discurso de formalización se puede usar sin prometer empleo, visa ni aprobación estatal?
7. ¿Qué evidencia haría avanzar la verificación desde prototipo a experimento?
8. ¿Qué se descarta explícitamente para proteger el P0?

## Referencias

- [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- [`MVP`](../plans/2026-12-05-mvp-cuadrillas.md)
- [`Plan de implementación`](../archive/mvp-cuadrillas/PLAN.md)
- [`Estrategia comercial`](estrategia-comercial.md)
- [`Validación de usuarios`](../guides/validacion-usuarios.md)
- [`Competencia`](competencia.md)
- [`Coordinación de cuadrillas`](coordinacion-cuadrillas.md)
