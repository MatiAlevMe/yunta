# Candidatos — seis direcciones para Track 4

> Documento de comparación. Ninguna dirección está elegida. Los puntajes son una hipótesis de trabajo
> basada en la rúbrica del track, no una medición de impacto ni una validación de usuarios.

## Cómo leer la matriz

Pesos: impacto 35%, creatividad 25%, funcionalidad 25%, complejidad técnica 15%. Escala 1–5 convertida a
100 puntos.

| Candidato | Impacto /35 | Creatividad /25 | Funcionalidad /25 | Técnica /15 | Total |
|---|---:|---:|---:|---:|---:|
| Recuperación agrícola | 33 | 23 | 22 | 13 | **91** |
| Empleo estacional | 34 | 19 | 22 | 13 | **88** |
| Prevención de incendios | 34 | 20 | 17 | 13 | **84** |
| Mantención y repuestos | 27 | 19 | 22 | 13 | **81** |
| Comercialización colectiva | 31 | 17 | 16 | 12 | **76** |
| Abastecimiento en ruta | 26 | 14 | 21 | 11 | **72** |

La matriz ordena conversaciones, no reemplaza entrevistas. Un candidato con dolor no validado debe
bajar, aunque tenga buen puntaje teórico.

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

**Por qué puede ganar:** conecta impacto directo, offline real, voz, evidencia y una acción completa;
evita competir como otro mapa de incendios.

**Competencia/sustitutos:** catastro presencial, formularios, llamadas, municipio, INDAP, aplicaciones
generales de emergencia. Ver [`competencia.md`](competencia.md).

**Límites:** no validar daños automáticamente; no prometer ayuda; no reemplazar al funcionario; no
usar imágenes o datos reales en la demo pública.

**Riesgo principal:** que la demo se perciba como un formulario bonito. Debe demostrar que el
expediente reduce trabajo real y que el funcionario lo recibe.

**Validar:** ¿qué antecede una FAS?, ¿qué evidencia falta o se pierde?, ¿cómo se enteran del estado?,
¿qué pasa cuando no hay señal?

## 2. Empleo estacional inclusivo por voz

**Usuario:** trabajador de temporada, persona mayor, migrante, empleador pequeño, OMIL.

**Dolor:** la oferta está dispersa; condiciones como sueldo, transporte, horario y requisitos no son
claras; la confirmación y la asistencia se coordinan por llamadas y WhatsApp.

**Flujo E2E:**

1. Empleador dicta una necesidad: cantidad, faena, lugar, horario, pago y transporte.
2. Agente estructura la oferta y selecciona trabajadores compatibles.
3. El trabajador recibe la propuesta por WhatsApp, SMS o llamada.
4. Escucha o lee condiciones y confirma con voz o teclas.
5. Recordatorio y lista confirmada para el empleador.
6. Registro offline de llegada/salida y sincronización posterior.

**Acción final:** cupo confirmado y asistencia registrada. No incluye contrato automático ni pago.

**Por qué puede ganar:** impacto en inclusión y acceso al trabajo; el flujo supera al típico portal de
empleo si resuelve confirmación, traslado y operación de terreno.

**Competencia/sustitutos:** BNE/Empleo Agro, AgroJob, TempChile, Ganaz, Seso, OMIL, grupos de WhatsApp.

**Límites:** evitar scoring discriminatorio; no publicar perfiles reales; no prometer empleo ni pago;
no reemplazar obligaciones laborales.

**Riesgo principal:** marketplace de dos lados con poca oferta real. Sin un empleador y trabajadores
participantes, la parte central queda simulada.

**Validar:** ¿cómo consiguen la última pega?, ¿qué datos tienen?, ¿qué les da desconfianza?, ¿qué
canal usan sin datos?, ¿qué hace que no lleguen o renuncien?

## 3. Prevención operativa de incendios rurales

**Usuario:** parcelero, contratista eléctrico, guardaparque, técnico municipal, cuadrilla rural.

**Dolor:** peligros como ramas sobre cables, basura seca o humo se reportan por radio/WhatsApp, pero
no existe una orden, responsable ni evidencia de mitigación.

**Flujo E2E:**

1. Foto, audio y GPS capturados incluso sin señal.
2. Al sincronizar, clima y focos satelitales como contexto.
3. Clasificación acotada del peligro y creación de orden.
4. Asignación a responsable/cuadrilla con instrucciones por voz.
5. Evidencia de mitigación y cierre de la orden.

**Acción final:** orden cerrada con evidencia. El mapa es secundario.

**Por qué puede ganar:** convierte un reporte pasivo en trabajo verificable y se diferencia de un mapa
de incendios.

**Competencia/sustitutos:** reportes a CONAF/municipio, FireGuard, aplicaciones de alerta, plataformas
de gestión de vegetación para utilities.

**Límites:** no confirmar incendios por satélite; no despachar autoridades sin integración; no dar
instrucciones de seguridad que reemplacen protocolos.

**Riesgo principal:** integración institucional inexistente. Se debe demostrar una orden interna real,
no un “despacho oficial” simulado.

**Validar:** ¿quién recibe un reporte hoy?, ¿qué se pierde?, ¿quién cierra el riesgo?, ¿qué evidencia
se exige?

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

## Puertas de decisión

Antes de elegir:

- [ ] Dolor confirmado con al menos un usuario del segmento.
- [ ] Acción final demostrable sin integración oficial inventada.
- [ ] Datos y canal disponibles para una prueba real.
- [ ] Offline y fallback probados.
- [ ] Competencia directa identificada y diferenciación explicada.
- [ ] Un fallback elegido por si la fuente principal falla.

Después de elegir:

- [ ] Escribir un ADR de selección con razón y descartes.
- [ ] Especificar el MVP en `docs/plans/`.
- [ ] Definir stack solo entonces.
- [ ] Actualizar el handoff y el roadmap.
