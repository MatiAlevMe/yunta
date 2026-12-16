# Candidatos — ocho direcciones para Track 4

> Documento de comparación. **Coordinación de empleo estacional fue elegida como dirección del MVP**,
> con AgroRecovery como fallback; la decisión y sus puertas viven en el
> [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md). Los puntajes siguen siendo una
> hipótesis de trabajo basada en la [rúbrica del track](track-4.md#rúbrica-de-evaluación), no una
> medición de impacto ni una validación de usuarios. Incorpora las propuestas del equipo recibidas el
> 2026-12-05, incluidas las variantes AgroReserve, HarvestGuard y AgroRecovery.

## Cómo leer la matriz

Pesos: impacto 35%, creatividad 25%, funcionalidad 25%, complejidad técnica 15%. La definición de cada
criterio y sus preguntas orientadoras están en [`track-4.md`](track-4.md#rúbrica-de-evaluación). Escala
1–5 convertida a 100 puntos.

| Candidato | Impacto /35 | Creatividad /25 | Funcionalidad /25 | Técnica /15 | Total |
|---|---:|---:|---:|---:|---:|
| Recuperación agrícola / AgroRecovery | 33 | 23 | 22 | 13 | **91** |
| Empleo estacional — **dirección elegida** | 35 | 20 | 23 | 13 | **91** |
| Prevención con ejecución | 35 | 21 | 18 | 14 | **88** |
| HarvestGuard | 32 | 22 | 17 | 14 | **85** |
| AgroReserve | 31 | 19 | 19 | 13 | **82** |
| Mantención y repuestos | 27 | 19 | 22 | 13 | **81** |
| Comercialización colectiva | 31 | 17 | 16 | 12 | **76** |
| Abastecimiento en ruta | 26 | 14 | 21 | 11 | **72** |

La matriz ordena conversaciones, no reemplaza entrevistas. Un candidato con dolor no validado debe
bajar, aunque tenga buen puntaje teórico. La observación de Las Cabras/Rapel elevó empleo estacional;
el corpus de propuestas elevó la capa de ejecución, pero también aumentó su riesgo de sobrepromesa.

## Resultado de selección

Se elige **empleo estacional**, reducido a coordinación de cupos para un contratista con base propia:

> Confirmar quién tiene cupo antes de viajar, impedir dobles compromisos entre faenas y recuperar una
> vacante cuando alguien cancela.

Razones de la elección:

- el problema tiene una secuencia operativa y una acción final observables;
- un solo contratista evita el problema de arranque de un marketplace de dos lados;
- el flujo permite demostrar concurrencia, idempotencia y recuperación en un corte pequeño;
- la observación territorial existe, aunque no sea una muestra representativa;
- el alcance puede recortarse sin depender de una integración oficial.

**AgroRecovery** queda como fallback por su impacto, captura offline y acción documental, pero se activa
solo si falla el acceso al contratista o al canal y su propio usuario confirma el proceso.

La selección **no está validada con usuarios**. El alcance, los descartes y las condiciones están en el
[`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md); el corte ejecutable, en la
[`especificación del MVP`](../plans/2026-12-05-mvp-cuadrillas.md).

## 1. Recuperación agrícola postdesastre

**Usuario:** pequeño productor, agricultura familiar, técnico PRODESAL/INDAP, municipio rural.

**Dolor:** después de incendio, temporal, helada o inundación hay que documentar daños, reunir
antecedentes y entender ayudas con plazos cambiantes, a menudo sin conectividad ni alfabetización
digital.

**Flujo E2E:**

1. Captura offline de audio, fotos, ubicación y daños declarados.
2. Cola local con estado pendiente y reintentos.
3. Al sincronizar, contexto meteorológico o satelital con fuente y fecha.
4. Búsqueda de ayudas y requisitos vigentes para la comuna y el tipo de productor.
5. Generación de un borrador pre-FAS, inventario de evidencia y checklist.
6. Envío al canal humano y registro de acuse o estado.

**Acción final:** expediente preparado y entregado a la persona u oficina competente. No es una FAS
oficial.

**Variante AgroRecovery:** además del expediente, el agente ayuda a decidir qué activo reparar primero,
qué recurso solicitar y en qué orden reanudar la producción con el presupuesto disponible. Esa
priorización debe ser explicable y revisable por un técnico; no es una tasación ni una promesa de
recuperación.

**Por qué puede ganar:** conecta impacto directo, offline real, voz, evidencia y una acción completa;
evita competir como otro mapa de incendios. La variante de recuperación agrega una decisión operativa
cuantificable, no solo un registro de daño.

**Competencia/sustitutos:** catastro presencial, formularios, llamadas, municipio, INDAP, aplicaciones
generales de emergencia. Ver [`competencia.md`](competencia.md).

**Límites:** no validar daños automáticamente; no prometer ayuda; no reemplazar al funcionario; no
usar imágenes o datos reales en la demo pública.

**Riesgo principal:** que la demo se perciba como un formulario bonito. Debe demostrar que el
expediente reduce trabajo real y que el funcionario lo recibe.

**Validar:** ¿qué antecede una FAS?, ¿qué evidencia falta o se pierde?, ¿cómo se enteran del estado?,
¿qué pasa cuando no hay señal?

## 2. Empleo estacional inclusivo por voz

**Usuario:** trabajador de temporada, persona mayor, migrante, empleador pequeño, contratista, OMIL.

**Dolor:** la oferta está dispersa; condiciones como sueldo, transporte, horario y requisitos no son
claras; la confirmación y la asistencia se coordinan por llamadas y WhatsApp. En la observación local
de Las Cabras / Lago Rapel, el equipo reportó alrededor de 100 personas para unos 50 cupos: quienes no
alcanzaban cupo igual viajaban y perdían el día. Es una observación cualitativa, no una muestra
nacional.

**Señales de contexto:** la desocupación en O'Higgins fue 10,8% en junio–agosto de 2026 según INE. La
informalidad agrícola y las proyecciones de demanda de temporada provienen de fuentes secundarias y
deben verificarse antes del pitch. El problema no es solo “faltan trabajadores”; también es
coordinación, aviso y formalización.

**Flujo E2E:**

1. Empleador dicta una necesidad: cantidad, faena, lugar, horario, pago y transporte.
2. Agente estructura la oferta y pide confirmación antes de convocar.
3. Se avisa solo a personas compatibles y habilitadas según reglas explícitas.
4. El trabajador recibe la propuesta por WhatsApp, SMS o llamada; escucha condiciones y confirma con
   voz o teclas.
5. Se asignan cupos con regla transparente; el resto recibe “cupos llenos, no viajes” y entra a lista
   de espera.
6. Una cancelación libera el cupo y avisa al siguiente.
7. Recordatorio, registro offline de llegada/salida y sincronización posterior.

**Acción final:** cupo confirmado, no-viaje evitado y asistencia registrada. No incluye contrato
automático, pago ni certificación de identidad.

**Variante de coordinación de cuadrillas:** extiende esta dirección con reservas, lista de espera,
matching multifaena, recuperación de vacantes y una salida operativa explicable. Es la variante elegida
para el MVP; el nombre comercial sigue pendiente. Ver
[`coordinacion-cuadrillas.md`](coordinacion-cuadrillas.md).

**Por qué puede ganar:** impacto en inclusión, acceso al trabajo y reducción de viajes perdidos; el
flujo supera al típico portal de empleo si resuelve confirmación, cupos, lista de espera y operación de
terreno.

**Habilitación para trabajar:** si el producto la aborda, debe aplicar la misma regla a todas las
personas, no preguntar ni filtrar por nacionalidad y explicar que es una prevalidación, no una
certificación. No se guardan fotos de documentos en esta base. Cualquier tratamiento de RUT,
documentos o condición migratoria exige revisión legal y de privacidad antes de implementarse.

**Competencia/sustitutos:** BNE/Empleo Agro, AgroJob, TempChile, Ganaz, Seso, OMIL, grupos de WhatsApp.

**Límites:** evitar scoring discriminatorio; no publicar perfiles reales; no prometer empleo ni pago;
no reemplazar obligaciones laborales; no usar NFC como prueba única de presencia.

**Riesgo principal:** marketplace de dos lados con poca oferta real y riesgo de discriminación o
exposición de documentos. Sin un empleador y trabajadores participantes, la parte central queda
simulada.

**Validar:** ¿cómo consiguen la última pega?, ¿qué datos tienen?, ¿qué les da desconfianza?, ¿qué
canal usan sin datos?, ¿qué hace que no lleguen o renuncien?, ¿cómo evitan viajar sin cupo?

## 3. Prevención con capa de ejecución

**Nombres de trabajo aportados:** Vigía Rural, Cortafuego AI, CampoAlerta. Ninguno está validado como
marca ni elegido.

**Usuario:** parcelero, agricultor pequeño, contratista eléctrico, guardaparque, técnico municipal,
cuadrilla rural.

**Dolor:** el riesgo está repartido entre AGROMET, Riesgos Agrícolas, SENAPRED, el Visor Comunal de
CONAF, radio y WhatsApp. El usuario no necesita un sexto visor: necesita saber qué hacer ahora, quién
recibe el aviso y cómo demostrar que se actuó.

**Flujo E2E:**

1. Entrada por voz, foto o NFC, con GPS y funcionamiento offline.
2. Al sincronizar, se consultan clima, focos satelitales y fuentes oficiales disponibles.
3. El agente separa hechos, inferencias y recomendaciones, con fuente y fecha.
4. Se genera una orden de mitigación o un mensaje para un contacto preautorizado.
5. El usuario confirma; la acción queda registrada y se envía por el canal disponible.
6. La cuadrilla o el usuario adjunta evidencia y cierra la orden.

**Acción final:** orden de mitigación creada, asignada, confirmada y cerrada con evidencia. No es un
despacho oficial ni una llamada autónoma a servicios de emergencia.

**Por qué puede ganar:** convierte información fragmentada en ejecución verificable y se diferencia de
mapas, visores y alertas pasivas. La tesis completa vive en
[`ejecucion-rural.md`](ejecucion-rural.md).

**Competencia/sustitutos:** visores y sistemas públicos, FireGuard, AiDash, Grid Vision, radio,
municipio y WhatsApp.

**Límites:** no confirmar incendios por satélite; no presentar 30-30-30 como norma oficial; no dar
instrucciones de evacuación que reemplacen a la autoridad; no llamar a vecinos sin consentimiento; no
despachar autoridades sin integración.

**Riesgo principal:** sobreprometer “acción autónoma”. El flujo debe demostrar una orden real y un
aviso consentido, no una llamada de emergencia simulada. La integración con instituciones no existe
hasta que se verifique.

**Validar:** ¿quién recibe un reporte hoy?, ¿qué se pierde?, ¿quién cierra el riesgo?, ¿qué evidencia
se exige?, ¿a quién autorizaría para recibir un aviso?

## 4. Mantención y repuestos sin teclado

**Usuario:** técnico de campo, mecánico de taller pequeño, contratista agrícola o industrial.

**Dolor:** una falla detiene la faena; buscar manual, identificar repuesto y cotizar por teléfono
consume tiempo y depende de experiencia informal.

**Flujo E2E:**

1. Foto y audio de una máquina o falla concreta.
2. Recuperación del manual y protocolo de seguridad disponible, incluso offline.
3. Hipótesis acotada con nivel de confianza y pasos de contención.
4. Búsqueda de proveedores y solicitud de cotización.
5. Respuesta del proveedor, comparación y orden de trabajo.

**Acción final:** orden de reparación o compra registrada con evidencia.

**Por qué puede ganar:** demo visual, multimodal y técnica; puede resolverse con una máquina y un
proveedor reales.

**Competencia/sustitutos:** MaintainX, Fracttal, Plantix para cultivos, catálogos, teléfono y
WhatsApp.

**Límites:** no diagnosticar cualquier máquina; no afirmar que una pieza es la correcta sin
verificación; no confundir stock web con disponibilidad.

**Riesgo principal:** exactitud y seguridad. Requiere un activo, manual y experto concretos.

**Validar:** ¿qué falla ocurre más?, ¿qué manual tienen?, ¿cómo cotizan?, ¿qué error es caro?, ¿qué
harían sin señal?

## 5. Comercialización colectiva campesina

**Usuario:** pequeño productor, cooperativa, comprador local, transportista.

**Dolor:** producción pequeña y dispersa, precios poco transparentes, pérdida de cosecha y bajo poder
de negociación.

**Flujo E2E:**

1. Productor dicta producción disponible, calidad y fecha.
2. Agente normaliza y agrupa lotes compatibles.
3. Consulta precios de referencia con fuente y fecha.
4. Envía una oferta agregada a un comprador.
5. Registra aceptación, retiro y despacho.

**Acción final:** lote aceptado y despacho coordinado.

**Por qué puede ganar:** impacto económico directo y lógica colectiva; el audio baja la barrera de
entrada.

**Competencia/sustitutos:** PortalAgro, Mundo Rural, cooperativas, ferias y WhatsApp.

**Límites:** no inventar precios ni compradores; no prometer venta; no manipular calidad sin
verificación.

**Riesgo principal:** marketplace de varios lados. Sin comprador y cooperativa, la demo no prueba el
valor principal.

**Validar:** ¿dónde pierden producción?, ¿quién fija el precio?, ¿cómo venden hoy?, ¿qué volumen mínimo
hace viable un retiro?

## 6. Abastecimiento para transporte y obra

**Usuario:** chofer, dueño de flota pequeña, contratista, ferretería o proveedor.

**Dolor:** cotizar repuestos o materiales por teléfono consume tiempo y las respuestas no son
comparables.

**Flujo E2E:**

1. Usuario dicta una necesidad.
2. Agente normaliza producto, cantidad, ubicación y urgencia.
3. Genera solicitud de cotización y contacta proveedores.
4. Proveedor confirma precio y disponibilidad.
5. Comparación, selección y orden registrada.

**Acción final:** orden de compra enviada y confirmada por proveedor.

**Por qué puede ganar:** flujo operativo claro y útil para pequeños negocios.

**Competencia/sustitutos:** teléfono, WhatsApp, PortalAgro, marketplaces y catálogos.

**Límites:** no usar Croma para declarar solvencia; no asumir stock desde una página; no ordenar sin
confirmación humana.

**Riesgo principal:** menor creatividad y datos de proveedores. Puede parecer una automatización de
cotizaciones existente.

**Validar:** ¿cuánto demora cotizar?, ¿qué proveedor responde?, ¿qué error de compra es frecuente?,
¿pagarían por una orden centralizada?

## 7. AgroReserve — recursos compartidos

**Usuario:** agricultores pequeños y medianos, cooperativas, contratistas, proveedores de maquinaria.

**Dolor:** ante una amenaza o un peak de trabajo, cada productor necesita generadores, bombas, tractores,
transporte, almacenamiento o maquinaria que no tiene; al mismo tiempo, otro productor cercano tiene
capacidad ociosa.

**Flujo E2E:**

1. Un productor registra por voz o NFC un recurso disponible o una necesidad.
2. El agente estructura tipo de recurso, ubicación, ventana, capacidad y urgencia.
3. Un motor de asignación propone una combinación explicable por cercanía, disponibilidad, urgencia y
   capacidad; el propietario confirma.
4. Se registra reserva, condiciones, entrega y devolución.
5. Si el recurso no está disponible, se ofrece alternativa o se cierra con un “no disponible” honesto.

**Acción final:** reserva confirmada entre dos partes y bitácora de entrega/devolución.

**Por qué puede ganar:** resiliencia colectiva sin obligar a cada productor a comprar equipamiento
redundante; el NFC puede identificar el activo y abrir su ficha.

**Competencia/sustitutos:** arriendo informal, vecinos, cooperativas, ferias de maquinaria y
plataformas de arriendo.

**Límites:** no inventar inventario; no fijar precios sin acuerdo; no garantizar disponibilidad; no
usar el recurso sin condiciones de seguridad y mantención.

**Riesgo principal:** inventario y confianza. Sin oferta real, es un catálogo vacío. La logística de
entrega y el seguro del activo pueden ser más difíciles que el matching.

**Validar:** ¿qué recurso falta en el peak?, ¿a quién se lo piden hoy?, ¿cuánto cuesta no tenerlo?,
¿qué condiciones exigen para prestarlo?

## 8. HarvestGuard — cosecha anticipada

**Usuario:** productor frutícola, cooperativa, packing, contratista de cosecha y transporte.

**Dolor:** cuando hay una amenaza con anticipación —calor extremo, helada, humo, viento, lluvia— el
productor no sabe qué lotes conviene cosechar primero ni si tendrá trabajadores, máquinas, transporte o
almacenamiento para hacerlo.

**Flujo E2E:**

1. Se recibe una señal de amenaza con ventana temporal y fuente.
2. El agente cruza madurez o aptitud del cultivo, capacidad de cosecha, personal, maquinaria, frío y
   transporte.
3. Propone un orden de lotes y una ventana, explicando supuestos y lo que falta verificar.
4. El usuario o agrónomo confirma.
5. Se reservan trabajadores, transporte y almacenamiento.
6. Se registra el plan ejecutado y las desviaciones.

**Acción final:** plan de cosecha priorizado y recursos confirmados para una ventana concreta.

**Por qué puede ganar:** transforma una alerta en una decisión productiva cuantificable. Es más
defendible que un visor porque termina en una reprogramación operativa.

**Competencia/sustitutos:** asesor agronómico, pronóstico, decisiones manuales, software de packing y
planificación de cosecha.

**Límites:** no determinar madurez solo con una foto o satélite; no ordenar cosechar en zona de peligro
activo; no garantizar precio, comprador ni capacidad; no reemplazar al agrónomo.

**Riesgo principal:** requiere datos de cultivo, capacidad logística y un socio real. Sin ellos, el
“plan” es una recomendación genérica.

**Validar:** ¿qué amenaza obliga a cosechar antes?, ¿quién decide?, ¿cuánto se pierde por no decidir?,
¿qué recursos son el cuello de botella?

## Direcciones no priorizadas

- **Riego autónomo:** alto impacto, pero competidores consolidados y dependencia de hardware.
- **Clínicas pequeñas:** dominio regulado y sin contacto de usuario priorizado para esta sesión.
- **Puertos/aduanas:** alto valor, pero integraciones y conocimiento experto no disponibles en 24–48 h.
- **Scoring de empresas:** datos insuficientes y riesgo reputacional/legal.

## Requisitos comunes a cualquier ganador

1. Un flujo principal de tres a cinco pasos con acción final real.
2. Demostración en modo avión y reconexión.
3. Un fallback sin datos móviles (SMS o llamada).
4. Datos de demo sintéticos y fuentes reales marcadas con fecha.
5. Un humano responsable de la validación o decisión.
6. Núcleo internacional y un `country-pack` chileno.
7. Privacidad, consentimiento y borrado.
8. Prueba de que el canal funciona con baja alfabetización digital.
9. Si se usa NFC, un fallback completo y una prueba con el teléfono real.
10. Nivel de ejecución declarado (informar, recomendar, preparar, ejecutar o autonomía restringida).
11. Toda prevalidación sensible, como habilitación laboral, revisada por legal y Privacidad antes de
    implementarse; sin filtrar por nacionalidad y sin almacenar fotos de documentos en la base.

## Puertas de decisión

Para sostener la dirección elegida y cerrar la validación:

- [ ] Dolor confirmado con al menos un usuario del segmento.
- [ ] Acción final demostrable sin integración oficial inventada.
- [ ] Datos y canal disponibles para una prueba real.
- [ ] Offline y fallback probados.
- [ ] Competencia directa identificada y diferenciación explicada.
- [ ] Un fallback elegido por si la fuente principal falla.
- [ ] La observación de terreno está separada de una muestra representativa.
- [ ] Las cifras de prensa o gremio fueron contrastadas con una fuente primaria.
- [ ] Si hay contacto con personas o documentos, existe revisión legal y de privacidad.

Después de elegir:

- [x] Escribir un ADR de selección con razón y descartes.
- [x] Especificar el MVP en `docs/plans/`.
- [x] Definir stack mediante un ADR de arquitectura (ADR 0003 aceptado).
- [ ] Actualizar el handoff y el roadmap cuando cierre la validación.
