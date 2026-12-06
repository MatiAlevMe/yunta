# ROLES — mvp-cuadrillas

> Detalle de roles del equipo y del producto para T0. No reemplaza `PLAN.md` ni `HANDOFF.md`.
> Es una propuesta de cobertura: ningún rol está asignado hasta que T0 lo confirme.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05`

## 0. Cómo usar este documento

- Se lee antes de T0 y sirve para repartir responsabilidades.
- El estado real sigue en `HANDOFF.md`; el alcance y las tareas, en `PLAN.md`.
- Si este documento y `HANDOFF.md` discrepan, manda `HANDOFF.md`.
- “Candidato propuesto” significa que la persona tiene contexto o acceso útil, no que el rol esté
  asignado.
- La dedicación de cada rol se confirma en T0; este documento no la supone.
- Los roles del equipo no son los roles del producto: los primeros construyen; los segundos usan el MVP.

## 1. Resumen de asignaciones

| Rol | Responsable propuesto | Estado | Dedicación |
|---|---|---|---|
| Product Owner | Tomás | Candidato propuesto; confirmar en T0 | Por confirmar |
| Líder técnico y entrega | Matías | Por confirmar | Por confirmar |
| Canal, offline y despliegue | Miguel | Por confirmar | Por confirmar |
| Growth, pitch y métricas | Álvaro | Por confirmar | Por confirmar |
| Datos, privacidad y calidad | Gabriel | Por confirmar | Por confirmar |

No hay roles definitivos. El criterio de T0 es que cada rol tenga responsable confirmado o vacío
explícito (`PLAN.md:142`).

## 2. Roles del equipo

### 2.1 Product Owner — Tomás (candidato propuesto)

**Mandato:** ser el dueño del “qué” y del “para quién”, no del “cómo”. El plan le asigna cuatro cosas
concretas: prioridades, relación con contratistas, aceptación de historias y límites del pitch
(`PLAN.md:67`).

**Responsabilidades**

- **Priorizar el P0 congelado.** Decidir qué se hace primero cuando hay conflicto entre tareas, sin
  reabrir el alcance del ADR 0002. El P0 ya está cerrado (`HANDOFF.md:62-64`); el PO administra su
  ejecución, no lo negocia de nuevo.
- **Aceptar o rechazar historias y criterios de aceptación.** Es quien declara que una funcionalidad
  cumple lo que el usuario necesita, más allá de que “compile”. Esto cubre FR-01 a FR-13 de la
  especificación.
- **Custodiar la relación con contratistas.** Es el canal humano para validar el problema y el flujo
  con el cliente propuesto. En `seleccion-proyecto` ya aparece coordinando la aplicación de formularios
  con contactos (`docs/work/seleccion-proyecto/HANDOFF.md:18-19,41-42`). Por eso es candidato: tiene
  acceso y contexto, no porque el rol esté asignado.
- **Fijar los límites de lo que puede decir el pitch.** No redacta necesariamente el pitch (eso es
  Growth), pero debe impedir que se prometa tracción, piloto, precios, impacto o verificación no
  demostrada (`PLAN.md:235`, `docs/knowledge/estrategia-comercial.md:171-184`).
- **Resolver el “no” de producto.** Si una función no está probada, el PO decide si se retira del
  discurso actual o se traslada al roadmap (`PLAN.md:130-132`).

**Entregables y evidencia**

- Acta de T0 con prioridades, alcance aceptado y vacíos explícitos (`PLAN.md:142-143`).
- Aceptación registrada de historias y del recorrido de demo.
- Decisiones de alcance documentadas en `HANDOFF.md` o en un ADR cuando corresponda.

**Tareas donde es responsable principal**

- **T0 · Reunión de arranque:** confirma objetivo, roles, PO, disponibilidad y primer hito.
- **T12 · Pitch:** aporta los límites y la validación de que el discurso no sobrepromete.
- **T16 · Prueba de comprensión:** por su acceso a contratistas, es el facilitador natural, aunque el
  plan no le asigna formalmente esta tarea; hoy figura sin responsable.

**Qué no puede hacer**

- No puede convertir una hipótesis comercial en promesa. El canvas es explícitamente “hipótesis no
  validada” (`docs/knowledge/estrategia-comercial.md:3-16`).
- No puede asignar cupos ni cambiar reglas del motor: eso es determinista y vive en la capa de datos
  (`PLAN.md:174`, `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md:50-51`).
- No puede aprobar solo el despliegue público: eso requiere autorización explícita y revisión de
  publicación segura.

**Riesgo si el rol queda vacío o es simbólico:** decisiones lentas, retrabajo y un pitch sin dueño
(`PLAN.md:287`).

### 2.2 Líder técnico y entrega — Matías (por confirmar)

**Mandato:** decidir y sostener la arquitectura, coordinar la implementación, la demo y el QA
(`PLAN.md:68`). Es el rol que convierte el P0 documental en algo construible sin romper las reglas del
proyecto.

**Responsabilidades**

- **Producir el ADR de arquitectura y stack (T1).** Debe comparar al menos dos opciones de canal y
  persistencia, considerando concurrencia, pruebas, costo, privacidad y operación (`PLAN.md:145-151`).
  El ADR debe justificar decisiones, alternativas, consecuencias y pruebas.
- **Bloquear el código hasta que exista ADR.** Es una regla dura: “ninguna dependencia se agrega antes
  de aprobarlo” (`PLAN.md:151`) y “no se debe iniciar código sin él” (`HANDOFF.md:110`).
- **Coordinar la implementación del núcleo.** Es el dueño natural de T4 (estado y transacciones), T6
  (panel), T7 (cancelación y reemplazo) y de la integración entre módulos.
- **Coordinar el QA.** No significa que él ejecute todas las pruebas: significa que la suite T-01 a
  T-11 se ejecute, se registre y no se declare “verde” sin evidencia (`PLAN.md:210-215`). En T9
  comparte trabajo con Gabriel: Matías aporta build y QA; Gabriel es dueño del registro de evidencia.
- **Coordinar la demo (T11).** El guion técnico de 90 segundos, el reinicio determinista, el plan B y
  la grabación de respaldo.
- **Cuidar la coherencia técnica del conjunto.** Que el panel lea el estado persistido y no totales
  paralelos (`PLAN.md:188`), que las operaciones sean atómicas
  (`docs/plans/2026-12-05-mvp-cuadrillas.md:111-115`), que la idempotencia esté en la capa de datos.

**Entregables y evidencia**

- ADR aprobado en `docs/decisions/`.
- Arquitectura implementada con pruebas T-01 a T-11 ejecutadas o limitación registrada.
- Demo reproducible desde estado limpio, con dos ejecuciones cronometradas y video de respaldo
  (`PLAN.md:229`).
- Registro de QA con entorno, fecha y resultado.

**Tareas donde es responsable principal**

- **T1** (ADR), **T4** (estado y transacciones), **T6** (panel), **T7** (cancelación/reemplazo),
  **T9** (suite de aceptación, junto a Gabriel), **T11** (demo).
- Apoyo técnico en **T3** (fixtures), **T5** (adaptador), **T8** (offline) y **T13** (despliegue).

**Qué no puede hacer**

- No puede elegir stack “por entusiasmo” ni ampliar el blueprint v5–v8. El riesgo está nombrado en
  `PLAN.md:286`.
- No puede reemplazar la validación de usuarios con una demo técnica: “que una función se ejecute en
  vivo demuestra funcionamiento, no impacto” (`PLAN.md:131-132`).
- No puede asumir que el canal funciona: eso lo prueba Miguel con dos teléfonos (T2).

**Dependencias**

- Con **Miguel**: el ADR necesita la decisión de proveedor, persistencia y mecanismo offline.
- Con **Gabriel**: las pruebas, fixtures y límites de privacidad condicionan la arquitectura.
- Con **PO**: prioridades y aceptación de historias.

**Riesgo si falta:** nada termina o la demo queda frágil si se amplía el alcance sin arquitectura
(`PLAN.md:286`).

### 2.3 Canal, offline y despliegue — Miguel (por confirmar)

**Mandato:** todo lo que conecta el producto con el mundo real y con la operación: proveedor de canal,
adaptador, prueba entre teléfonos, entorno y despliegue (`PLAN.md:69`).

**Responsabilidades**

- **Elegir y probar el canal real (T2).** Validar oferta, aceptación y cancelación entre dos teléfonos.
  Debe definir un timebox y un criterio de fallo antes de probar, y registrar por separado: preparado,
  aceptado por el proveedor, entregado y respondido (`PLAN.md:153-160`).
- **Construir el adaptador de canal (T5).** Normalizar mensajes de entrada y salida y distinguir
  entrega de aceptación. Un fallo del proveedor no puede crear una confirmación; un duplicado no puede
  crear otra reserva (`PLAN.md:178-183`).
- **Implementar la captura local y la sincronización (T8).** Registro de llegada en modo avión,
  identificador local, cola idempotente, cierre y reapertura, sincronización única y conflicto visible
  sin sobrescritura silenciosa (`PLAN.md:201-206`).
- **Preparar el despliegue de demo (T13).** Variables de entorno, semilla, logs sin secretos, reinicio
  protegido, rollback e instrucciones para que una persona externa complete el recorrido
  (`PLAN.md:238-243`).
- **Declarar el fallback con honestidad.** Si se promete SMS o llamada, debe existir prueba real de ida
  y vuelta. Telegram no cumple el escenario sin datos móviles (`PLAN.md:159-160`,
  `docs/plans/2026-12-05-mvp-cuadrillas.md:168-174`). Si el fallback no se implementa, se declara no
  disponible.

**Entregables y evidencia**

- Evidencia técnica fechada de la prueba de canal entre dos teléfonos.
- Adaptador con pruebas de duplicado y error simulado (T-03 y T-08).
- Demo de offline: modo avión, estado pendiente, cierre, reapertura, reconexión y acuse único (T-07).
- Entorno reproducible con README, semilla, permisos y procedimiento de reinicio/rollback.
- Registro de límites: qué canal funciona, cuánto cuesta y qué fallback existe.

**Tareas donde es responsable principal**

- **T2** (prueba de canal), **T5** (adaptador), **T8** (offline), **T13** (despliegue).
- Apoyo en **T1** (ADR), **T11** (demo) y **T9** (pruebas de canal).

**Qué no puede hacer**

- No puede afirmar “enviado” como “entregado” ni “confirmado”
  (`docs/plans/2026-12-05-mvp-cuadrillas.md:90-99`).
- No puede decir “funciona offline” si la acción final requiere internet (`docs/guides/demo.md:91-100`).
- No puede publicar el entorno sin autorización explícita: el despliegue público está listado como
  pendiente de autorización (`HANDOFF.md:27`).
- No puede exponer un reinicio destructivo en un entorno real (`PLAN.md:290`).

**Dependencias**

- Con **Matías**: el ADR define persistencia y arquitectura.
- Con **Gabriel**: secretos, datos sintéticos, `.gitignore` y revisión de privacidad.
- Con **PO**: autorización para publicar y límites del mensaje al usuario.

**Riesgo si falta:** el canal no está disponible y el flujo termina simulado (`PLAN.md:288`).

### 2.4 Growth, pitch y métricas — Álvaro (por confirmar)

**Mandato:** construir la narrativa y la evidencia comunicable: comparación tradicional vs Yunta, pitch,
métricas y enlace con el futuro lanzamiento (`PLAN.md:70`).

**Responsabilidades**

- **Escenificar la comparación tradicional vs Yunta (T10).** Mostrar llamadas, mensajes y planilla
  frente al flujo de Yunta, con el mismo escenario y restricciones. Debe etiquetarse como
  **simulación**, nunca como piloto ni medición de impacto (`PLAN.md:217-222`).
- **Escribir el pitch de 1:30 (T12).** Problema, método tradicional, flujo demostrado, evidencia y
  límites. No puede afirmar tracción, piloto, precios, impacto ni ventajas no auditadas
  (`PLAN.md:231-236`).
- **Definir las métricas de demostración.** Solo hechos operacionales: cupos confirmados, sobrecupos,
  dobles compromisos, confirmaciones sin aceptación, vacantes recuperadas, tiempo de reemplazo, errores
  de canal y llegadas sincronizadas (`docs/plans/2026-12-05-mvp-cuadrillas.md:277-291`).
- **Revisar el pitch contra la competencia y la estrategia.** La verificación de T12 exige revisión
  contra competencia, estrategia, demo y matriz de evidencia (`PLAN.md:236`).
- **Explorar redes como insumo, no como campaña.** El plan es explícito: “La exploración de redes de
  Álvaro es insumo posterior, no aprobación de campaña” (`PLAN.md:73-74`; también
  `docs/knowledge/estrategia-comercial.md:153-160`). Redes sociales queda para un slug posterior.

**Entregables y evidencia**

- Guion de comparación marcado como simulación.
- Pitch de 1:30 revisado contra evidencia.
- Tabla de métricas de demo con fuente y fecha.
- Lista de afirmaciones retiradas o trasladadas al roadmap cuando no tienen prueba.

**Tareas donde es responsable principal**

- **T10** (comparación), **T12** (pitch). Apoyo en **T11** (demo) y en la matriz de evidencia.

**Qué no puede hacer**

- No puede usar cifras de mercado, ahorro, viajes evitados, jornadas adicionales ni adopción sin
  medición propia (`PLAN.md:222`, `docs/guides/demo.md:91-100`).
- No puede presentar la comparación como piloto. Es una escenificación.
- No puede afirmar afiliación con INDAP, CONAF, municipios, BNE ni convenios inexistentes
  (`AGENTS.md`, sección 6; `docs/knowledge/estrategia-comercial.md:74-75`).
- No puede publicar cuentas o contenidos sin autorización.

**Dependencias**

- Con **PO**: límites del discurso y prioridades.
- Con **Gabriel**: revisión de afirmaciones y fuentes.
- Con **Matías y Miguel**: qué se puede mostrar realmente en vivo.

**Riesgo si falta:** la comparación o una función viva se presenta como impacto (`PLAN.md:289`).

### 2.5 Datos, privacidad y calidad — Gabriel (por confirmar)

**Mandato:** garantizar que los datos sean sintéticos, las pruebas sean reales, las fuentes tengan fecha
y las afirmaciones no excedan la evidencia (`PLAN.md:71`).

**Responsabilidades**

- **Construir los fixtures y el reinicio (T3).** Un contratista ficticio, dos faenas y 8–10
  trabajadores sintéticos, con una incompatibilidad de transporte y un reinicio protegido. Desde dos
  estados sucios distintos debe obtenerse el mismo fixture, sin datos residuales (`PLAN.md:164-169`).
- **Ejecutar y registrar la suite de aceptación (T9).** T-01 a T-11, build limpio, reinicio de
  fixtures y registro de límites. Cada afirmación conservada debe tener prueba, resultado, entorno y
  fecha (`PLAN.md:210-215`). En T9, Gabriel es dueño del registro de evidencia; Matías aporta build y
  QA.
- **Custodiar privacidad y datos personales.** Sin nombres, RUT, teléfonos, direcciones, audios,
  contratos ni datos de clientes. Los datos de demo deben ser sintéticos o públicos y estar
  identificados (`AGENTS.md`, sección 6; `docs/guides/publicacion-segura.md:41-52`).
- **Revisar fuentes y afirmaciones.** Cada dato externo debe tener fuente primaria y fecha. No se
  presentan simulaciones como resultados ni se afirma compatibilidad con ERP, certificación o
  verificación real (`PLAN.md:169`, `docs/knowledge/coordinacion-cuadrillas.md:162-178`).
- **Vigilar la calidad del reinicio y de la evidencia.** Que T-11 realmente deje el mismo estado
  inicial y que la matriz afirmación–evidencia esté completa antes de la demo (`PLAN.md:130-132`).
- **Apoyar la revisión de privacidad de formularios.** En `seleccion-proyecto` figura junto a Tomás en
  la revisión de privacidad y sesgo antes de difundir
  (`docs/work/seleccion-proyecto/HANDOFF.md:41`).

**Entregables y evidencia**

- Fixtures versionados, identificados como sintéticos y sin datos personales.
- Resultados de T-01 a T-11 con entorno y fecha.
- Informe de límites: qué no se probó y por qué.
- Revisión de secretos y datos personales (`gitleaks`, revisión de capturas y metadatos).
- Matriz afirmación–evidencia completa.

**Tareas donde es responsable principal**

- **T3** (fixtures y reinicio), **T9** (suite y trazabilidad). Apoyo en **T1**, **T4**, **T13** y
  **T16**.

**Qué no puede hacer**

- No puede aceptar datos reales “solo para probar”. El repositorio es público y el historial conserva
  lo publicado (`AGENTS.md`, sección 6).
- No puede declarar una prueba como pasada sin salida reproducible o evidencia registrada.
- No puede permitir que una pantalla futura parezca verificación o documento legal (`PLAN.md:291`).
- No puede usar cifras internas del documento de mentoría como evidencia
  (`docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md:8-20`).

**Dependencias**

- Con **Matías**: pruebas, build y QA.
- Con **Miguel**: secretos, entorno y datos de demo.
- Con **Álvaro y PO**: revisión de afirmaciones antes del pitch.

**Riesgo si falta:** datos reales o despliegue público sin control, con privacidad y falsa validación en
riesgo (`PLAN.md:292`).

## 3. Mapa de tareas por rol

“Principal” es quien responde; “apoyo” colabora. Donde el plan no asigna, se marca como vacío.

| Tarea | Principal propuesto | Apoyo | Estado |
|---|---|---|---|
| T0 · Reunión de arranque | PO / equipo | Todos | Puerta inicial |
| T1 · ADR de arquitectura y stack | Matías | Miguel, Gabriel | Pendiente |
| T2 · Prueba de canal real | Miguel | PO, Gabriel | Pendiente |
| T3 · Fixtures y reinicio | Gabriel | Matías, Miguel | Pendiente |
| T4 · Estado y transacciones | Matías | Gabriel (QA) | Pendiente |
| T5 · Adaptador de canal | Miguel | Matías | Pendiente |
| T6 · Panel operacional | Matías | PO (criterios) | Pendiente |
| T7 · Cancelación y reemplazo | Matías | Gabriel (QA) | Pendiente |
| T8 · Captura local de llegada | Miguel | Matías | Pendiente |
| T9 · Suite de aceptación | Gabriel (evidencia); Matías (build/QA) | Miguel (canal) | Pendiente |
| T10 · Comparación tradicional | Álvaro | PO, Gabriel | Pendiente |
| T11 · Demo de 90 s | Matías | Álvaro, Miguel | Pendiente |
| T12 · Pitch de 1:30 | Álvaro | PO, Gabriel | Pendiente |
| T13 · Despliegue de demo | Miguel | Gabriel, Matías | Pendiente; autorización requerida |
| T14 · Evaluación de Croma | Sin responsable | — | Línea paralela, no bloquea |
| T15 · Prototipo | Sin responsable | — | Decisión abierta |
| T16 · Prueba de comprensión | Sin responsable formal | PO (contactos) | Pendiente |

**Vacío importante:** el plan reconoce como decisión abierta “Responsable, herramienta y fidelidad del
prototipo” (`PLAN.md:110`) y “Alcance exacto de Croma” (`PLAN.md:108`). Por eso T14 y T15 no tienen
dueño todavía. Tampoco hay responsable explícito de redes sociales: se menciona un slug posterior
(`PLAN.md:113`, `HANDOFF.md:115`).

## 4. Roles del producto

Estos no son roles del equipo, sino perfiles que el MVP debe modelar y probar (`PLAN.md:76-82`;
`docs/plans/2026-12-05-mvp-cuadrillas.md:21-30`).

### 4.1 Contratista o encargado

- **Necesidad:** cubrir dos faenas sin sobrecupos ni dobles compromisos.
- **Qué hace en el MVP:** crea faenas, revisa estados y autoriza la convocatoria.
- **Qué ve en el prototipo:** faenas, cupos, confirmados, espera, ofertas, cancelaciones y reemplazos.
- **Qué debe entender:** el panel refleja el estado persistido, no un total inventado.
- **Límite:** no es un “empleador” adicional; el P0 mantiene dos roles visuales, salvo que el equipo
  decida lo contrario después (`docs/knowledge/mentoria-joaquin-lavin-2026-12-05.md:101-106`).

### 4.2 Trabajador de temporada

- **Necesidad:** saber si tiene cupo antes de viajar.
- **Qué hace en el MVP:** recibe, acepta, rechaza o cancela por un canal real.
- **Qué ve en el prototipo:** oportunidad, pago declarado, horario, lugar, transporte, aceptación,
  estado y aviso de “no viajes”.
- **Qué debe entender:** la aceptación es operacional, no un contrato ni un consentimiento legal
  (`PLAN.md:99`).
- **Límite:** no se usan atributos protegidos, documentos, nacionalidad ni historial para ordenar o
  filtrar (`docs/plans/2026-12-05-mvp-cuadrillas.md:101-107`).

### 4.3 Sistema

- **Necesidad:** mantener un estado consistente.
- **Qué hace:** aplica reglas deterministas, expira ofertas, bloquea dobles compromisos, recupera
  vacantes e idempotencia eventos.
- **Límite:** el LLM no asigna cupos (`PLAN.md:174`). El estado persistido es la fuente de verdad, no
  el historial de mensajes (`docs/knowledge/coordinacion-cuadrillas.md:63-72`).

### 4.4 Actores secundarios no P0

`docs/knowledge/coordinacion-cuadrillas.md:23-30` menciona también al **encargado de operación** y a la
**organización de apoyo**. No son roles del MVP: aparecen como usuarios potenciales del problema, no
como perfiles que la demo deba implementar.

## 5. Qué debe cerrar T0 sobre los roles

La reunión de arranque no es un trámite: su criterio de cierre es que cada rol tenga responsable
confirmado o vacío explícito (`PLAN.md:142`). Para que eso sea verificable, T0 debe dejar registrado,
como mínimo:

- [ ] PO confirmado y su margen de decisión frente a Matías.
- [ ] Dedicación y disponibilidad de cada persona; hoy es una decisión abierta (`PLAN.md:105`).
- [ ] Suplencias: quién reemplaza a cada rol si falta.
- [ ] Dueño del ADR y fecha de aprobación.
- [ ] Dueño del prototipo (T15) y nivel de fidelidad.
- [ ] Dueño de T16 (prueba de comprensión) y cómo se consiguen los dos perfiles.
- [ ] Alcance y responsable de Croma (T14), aclarando que no bloquea el P0.
- [ ] Quién autoriza el despliegue público y con qué revisión.
- [ ] Quién revisa las afirmaciones legales y de privacidad antes del pitch.
- [ ] Qué pasa con redes sociales: confirmar que es un slug posterior y no una tarea encubierta de este.
- [ ] Modelo de trabajo y propiedad de archivos/slugs, según `ARRANQUE.md`.

## 6. Vacíos y decisiones abiertas

- Roles definitivos, dedicación y Product Owner.
- Responsable, herramienta y fidelidad del prototipo (T15).
- Dueño formal de la prueba de comprensión (T16).
- Responsable y alcance de la evaluación de Croma (T14).
- Responsable del futuro trabajo de lanzamiento y redes.
- Quién autoriza el despliegue público y qué revisión exige.

Estos vacíos no impiden redactar el plan maestro, pero sí impiden declarar T0 cerrado o iniciar código
sin ADR.

## 7. Referencias

- Plan y tareas: `PLAN.md`
- Estado real: `HANDOFF.md`
- Arranque y modelo de trabajo: `ARRANQUE.md`
- Recursos de hackathon: `RECURSOS.md`
- Decisión de producto: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- Especificación y pruebas: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Reglas del repositorio: `AGENTS.md`
- Mapa documental: `docs/README.md`
