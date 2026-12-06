# PLAN — seleccion-proyecto

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `seleccion-proyecto` · **Actualizado:** `2026-12-05`
**Repositorio:** `yunta` (documentación) · **Rama/base:** `develop`

## Objetivo

Validar con usuarios la dirección elegida —coordinación de cupos y recuperación de cuadrillas—, decidir
su continuidad o fallback y transferir una especificación ejecutable al primer slug de implementación.
AgroRecovery queda como fallback si fallan las puertas de usuario o canal.

## Alcance

**Dentro:**

- Comparar ocho candidatos y su competencia.
- Validar dolor y canal con empleadores, trabajadores y agricultores/INDAP.
- Probar fuentes y canales críticos con pruebas de humo.
- Sostener la dirección elegida y su fallback mediante ADR.
- Especificar el MVP elegido y sus límites.
- Preparar el escenario y las pruebas del corte vertical.
- Documentar el canvas comercial como hipótesis separada del alcance aprobado.
- Aplicar formularios de trabajadores y contratistas, consolidar solo resultados agregados y registrar
  limitaciones de la muestra.
- Asignar roles de validación y preparar el cierre del slug y el traspaso a implementación.

**Fuera:**

- Implementar una aplicación antes de crear el ADR de stack.
- Implementar el MVP dentro de este slug; la ejecución pertenece al slug de implementación.
- Implementar el blueprint completo o varias direcciones en paralelo.
- Elegir stack por preferencia sin relación con el flujo.
- Prometer integraciones institucionales no verificadas.
- Publicar datos personales o material crudo de entrevistas.
- Presentar simulación como integración real.
- Implementar evaluación bidireccional, audio, Croma, nómina o exportaciones externas en el P0.
- Convertir prospectos del canvas en socios, pilotos o clientes sin evidencia.

## Contexto que hay que leer

- Reglas: `AGENTS.md`
- Contexto: `docs/PROJECT_CONTEXT.md`
- Fases: `docs/ROADMAP.md`
- Mapa: `docs/README.md`
- Track y rúbrica: `docs/knowledge/track-4.md`
- Decisión: `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md`
- MVP: `docs/plans/2026-12-05-mvp-cuadrillas.md`
- Coordinación de cuadrillas: `docs/knowledge/coordinacion-cuadrillas.md`
- Estrategia comercial: `docs/knowledge/estrategia-comercial.md`
- Evidencia: `docs/knowledge/investigacion-chile.md`
- Candidatos: `docs/knowledge/candidatos.md`
- Competencia: `docs/knowledge/competencia.md`
- FireGuard: `docs/knowledge/fireguard.md`
- Offline: `docs/knowledge/offline-internacional.md`
- Validación: `docs/guides/validacion-usuarios.md`
- Demo: `docs/guides/demo.md`
- Implementación paralela: `docs/work/mvp-cuadrillas/PLAN.md`

## Contexto técnico

| Hecho | Evidencia |
|---|---|
| La base es documental, sin aplicación | `AGENTS.md` §2 |
| La dirección elegida es coordinación de cuadrillas, con validación pendiente | `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` |
| El MVP tiene dos faenas y 8–10 trabajadores sintéticos | `docs/plans/2026-12-05-mvp-cuadrillas.md` |
| No hay stack aprobado | `docs/PROJECT_CONTEXT.md` |
| FireGuard es AGPL y no se incorpora | `docs/decisions/0001-base-publica.md` |
| La licencia de Yunta es MIT | `LICENSE` |
| Hay tres perfiles de validación disponibles | Respuesta del usuario, 2026-12-05 |
| Hay dos formularios activos para trabajadores y contratistas | `docs/guides/validacion-usuarios.md` |
| Offline cubre sin datos y sin señal | `docs/knowledge/offline-internacional.md` |

## Equipo y roles

Reparto inicial propuesto en esta sesión, sujeto a confirmación de carga y preferencia de cada persona.
Solo se publican nombres de pila; no se incorporan contactos, correos ni otros datos personales.

| Persona | Rol en este slug | Responsabilidad inmediata | Rol técnico tentativo para el MVP |
|---|---|---|---|
| **Matías** | Producto y coordinación | Cierre del slug, ADR de continuidad, relación con contratistas e INDAP | Frontend, demo y QA |
| **Tomás** | Investigación de campo | Revisar y aplicar los formularios; consolidar respuestas agregadas | Backend y núcleo transaccional |
| **Miguel** | Canal y operaciones | Prueba real de canal, fallback, accesibilidad y soporte de demo | Adaptador de canal y offline |
| **Álvaro** | Datos y métricas | Plan de análisis, línea base, fixtures y métricas de demo | Matching y optimización determinista |
| **Gabriel** | Evidencia, privacidad y calidad | Configuración y privacidad de formularios, fuentes y límites legales | Evidencia, agentes y seguridad |

Los roles técnicos son una propuesta de cobertura, no una aprobación de stack ni una asignación de código.
Se confirman después del ADR de arquitectura y de que cada persona acepte el alcance. El responsable de
este slug es Matías; Tomás responde por la aplicación de los instrumentos de campo.

El reparto definitivo del MVP se decide en la reunión de arranque de `mvp-cuadrillas`. Tomás es candidato
a Product Owner por su acceso a contactos y contexto de contratistas, pero no está confirmado. Esta tabla
solo cubre el trabajo necesario para cerrar la selección.

## Decisiones cerradas

1. Nombre Yunta y cuenta `MatiAlevMe`.
2. Licencia MIT, sin código FireGuard.
3. Base documental, sin scaffold de aplicación.
4. Atribución por roles; nombres solo con consentimiento.
5. Dirección elegida: coordinación de cupos para un contratista con base propia; no es un marketplace.
6. Fallback: AgroRecovery, sujeto a sus propias puertas de usuario y canal.
7. Cualquier MVP se limita a un corte vertical; no se implementa el blueprint completo.
8. Si se evalúa empleo por WhatsApp, se declara que requiere datos y no cubre L1 ni el escenario sin
   señal.
9. Croma se usa para evidencia citada; no certifica ni valida contratistas; queda fuera del P0.
10. No se usan como propios el *What-If*, la mensajería sin app ni la optimización como diferenciadores.
11. No se declara compatibilidad con Mi DT, MiEst, Agrak u otro ERP sin probar el formato.
12. La evaluación bidireccional queda fuera del P0; asistencia y cancelación se registran como hechos
    operacionales, no como reputación ni prioridad.
13. La demo mantiene dos faenas; un piloto futuro de una faena no sustituye la prueba multifaena.
14. Audio queda en P1; el P0 prueba primero un canal real de texto.
15. El canvas se conserva como hipótesis: OMIL y gremios son prospectos, la salida es una lista de
    confirmados y los proveedores mencionados son candidatos sin integración.
16. El equipo trabaja con nombres de pila y roles explícitos; los roles técnicos definitivos dependen del
    ADR de stack y de la aceptación de cada integrante.
17. `mvp-cuadrillas` se abre en paralelo para construir el corte sintético y la demo; este slug sigue
    activo hasta cerrar la evidencia y no se archiva por optimismo.

## Decisiones abiertas

- Validar dolor, comprensión del “no viajes” y disposición de canal con los tres perfiles.
- Confirmar los roles propuestos, la disponibilidad y el liderazgo técnico del siguiente slug.
- Stack, arquitectura, proveedor de canal y mecanismo de sincronización.
- Viabilidad real de SMS o llamada sin datos.
- Modelo de datos y estrategia de resolución de conflictos.
- Licencia de futuros componentes o assets de terceros.
- Nombre del producto y relación con Yunta; disponibilidad de marca.
- Validar las hipótesis comerciales, el pagador y la disposición de pago del canvas.
- Decidir si existe un experimento seguro de evaluación bidireccional después del MVP.

## Tareas

### T1 · Publicar la base documental

- **Qué:** repositorio público con investigación, workflow y límites.
- **Cómo:** README, reglas, conocimiento, guías, plantillas y ADR inicial.
- **Criterio de aceptación:** otra persona entiende el proyecto y cómo colaborar sin contexto de chat.
- **Verificación:** enlaces relativos, placeholders, datos personales, secretos y `git diff --check`.

### T2 · Validar con usuarios

- **Qué:** aplicar los formularios y conversar con los tres perfiles disponibles.
- **Cómo:** `docs/guides/validacion-usuarios.md`; Tomás coordina la aplicación con compañeros y contactos;
  respuestas crudas y enlaces de edición fuera de Git.
- **Criterio de aceptación:** al menos una respuesta elegible por formulario y una conversación por perfil
  —incluido agricultor/referente INDAP—, o limitación registrada. Una respuesta de un compañero solo
  cuenta si cumple el perfil.
- **Verificación:** existe una conclusión agregada por perfil, se conoce el denominador elegible y no hay
  datos personales en el repo.

### T3 · Pruebas de humo de fuentes y canales

- **Qué:** comprobar qué canales y fuentes necesita el corte elegido.
- **Cómo:** prueba de oferta, aceptación y cancelación por canal real; SMS o llamada si se promete; captura
  offline en navegador; una fuente pública solo si el flujo la usa.
- **Criterio de aceptación:** cada canal o fuente queda como disponible, limitado o descartado.
- **Verificación:** fecha, resultado, costo si aplica y fallback registrados.

### T4 · Evaluar la hipótesis de coordinación de cuadrillas

- **Qué:** convertir la propuesta de empleo estacional en una dirección acotada y contrastar su
  competencia y límites.
- **Cómo:** usar `docs/knowledge/coordinacion-cuadrillas.md`; actualizar competencia; validar el flujo de
  reservas con usuarios y probar el canal elegido.
- **Criterio de aceptación:** problema, usuario, flujo E2E, acción final, corte vertical, límite de
  WhatsApp y evidencia quedan explícitos; no se afirma verificación oficial ni piloto.
- **Verificación:** conclusión agregada por perfil, competencia con fuente y fecha, canal clasificado y
  revisión legal/privacidad identificada.

### T5 · Decidir dirección y fallback

- **Qué:** seleccionar una dirección y un fallback con evidencia y registrar los descartes.
- **Cómo:** actualizar matriz, escribir ADR y revisar las promesas del blueprint.
- **Criterio de aceptación:** usuario, problema, flujo E2E, acción final, datos y límites explícitos.
- **Verificación:** `docs/decisions/0002-seleccion-coordinacion-cuadrillas.md` explica por qué gana y por
  qué no las demás; no usa métricas inventadas. La validación de usuarios sigue siendo una puerta aparte.

### T6 · Especificar el MVP

- **Qué:** convertir la dirección elegida en una spec ejecutable.
- **Cómo:** `docs/plans/2026-12-05-mvp-cuadrillas.md` con alcance, arquitectura candidata, pruebas y demo.
- **Criterio de aceptación:** una persona puede implementar sin reabrir la selección; el alcance es un
  corte vertical y no el blueprint completo.
- **Verificación:** cada requisito tiene criterio de aceptación y plan de contingencia.

### T7 · Documentar el delta de la v6 y el canvas

- **Qué:** conservar el canvas como hipótesis comercial y registrar las decisiones de alcance que no
  cambian el MVP.
- **Cómo:** resumen Markdown junto al PNG original, evaluación bidireccional diferida, límites de pitch
  y backlog.
- **Criterio de aceptación:** no se reintroduce evaluación, audio, nómina ni compatibilidad externa en el
  P0; los prospectos y precios no se presentan como hechos.
- **Verificación:** imagen original por hash, enlaces, límites documentales, revisión de secretos y
  ausencia de afirmaciones no sustentadas en el material incorporado.

### T8 · Consolidar validación y cerrar la selección

- **Qué:** convertir respuestas y conversaciones en evidencia agregada y decidir continuidad o fallback.
- **Cómo:** separar elegibles, registrar limitaciones, actualizar
  `docs/knowledge/coordinacion-cuadrillas.md` y crear un ADR de resultado y continuidad.
- **Criterio de aceptación:** existe al menos una señal por perfil, el canal está clasificado y la decisión
  final explica qué evidencia la sostiene.
- **Verificación:** no se usan porcentajes sin denominador ni citas identificables; el ADR no reescribe el
  0002 y el handoff distingue lo observado de lo asumido.

### T9 · Transferir al slug de implementación

- **Qué:** abrir `mvp-cuadrillas` sin mezclar selección, stack y ejecución.
- **Cómo:** crear ahora `docs/work/mvp-cuadrillas/` con `PLAN.md` y `HANDOFF.md`; transferir ADR de stack,
  fixtures, pruebas y responsabilidades técnicas. Mantener este slug hasta completar T2 y T8.
- **Criterio de aceptación:** ambos slugs declaran alcance y responsable; el nuevo no reabre la selección
  salvo que un ADR lo justifique.
- **Verificación:** índice de trabajos activos y referencias actualizados. Al cerrar T8, archivar este slug,
  registrar el cierre y dejar `mvp-cuadrillas` como único trabajo de implementación.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Se elige por entusiasmo y no por evidencia | Producto sin usuario | Entrevistas y puertas de decisión |
| El flujo no cabe en el tiempo | Demo incompleta | Un solo recorrido de 3–5 pasos |
| Se intenta el blueprint completo en el MVP | Nada termina de punta a punta | Corte vertical: dos faenas, 8–10 personas y una contingencia |
| WhatsApp se presenta como offline | Promesa falsa | Declarar que requiere datos; no afirmar L1 ni operación sin señal |
| Canal real no funciona o no hay credenciales | El ciclo queda simulado | Prueba con dos teléfonos antes de implementar; fallback evaluado |
| Se atribuye una ventaja única al canal o al *What-If* | Pitch refutado por competencia existente | Diferenciar por el estado multifaena y la recuperación |
| Se promete “contratista verificado” | Riesgo legal y de confianza | Croma solo como evidencia citada; prevalidación fuera del MVP |
| El nombre base y el producto se confunden | Marca y comunicación inconsistentes | Mantener Yunta como nombre de trabajo hasta decidir marca |
| No hay ofertas reales | Demo simulada | Fixtures sintéticos marcados y un canal real; no presentar como piloto |
| Se promete una integración oficial | Pérdida de credibilidad | Handoff humano y límites visibles |
| Offline solo decorativo | Falla la rúbrica técnica | Prueba en modo avión y reconexión |
| Se copia código AGPL | Conflicto de licencia | Clean-room; revisar antes de incorporar |
| Marca Yunta no disponible | Riesgo legal | Consulta INAPI/Markip antes de publicar marca |
| Datos personales en Git | Privacidad | Datos sintéticos, revisión y `.gitignore` |
| La evaluación bidireccional afecta acceso al empleo o usa datos sin base suficiente | Riesgo legal, sesgo y represalias | Fuera del P0; ADR, revisión legal, privacidad y equidad antes de cualquier experimento |
| El canvas se presenta como piloto, alianza o modelo validado | Pérdida de credibilidad y promesa falsa | Hipótesis explícitas; OMIL y gremios solo como prospectos; precios vacíos |
| La v6 reintroduce afirmaciones no sustentadas sobre competidores, Croma o nómina | Pitch refutado y riesgo legal | Usar `competencia.md`; lista de confirmados y CSV genérico; no atribuir precios ni formatos |
| Las encuestas se confunden con una muestra representativa o con validación del canal | Decisión basada en evidencia débil | Separar elegibles, reportar denominadores, complementar con entrevistas y no prometer resultados |
| Los formularios recolectan datos o exponen respuestas sin control | Privacidad y confianza | Revisión previa de configuración, acceso restringido y exportaciones fuera de Git |
| Los roles se solapan o nadie asume un cierre | Trabajo detenido o duplicado | Responsable por rol, confirmación del equipo y traspaso explícito al nuevo slug |

## Registro

Los hallazgos relevantes se incorporan a `docs/knowledge/`; la historia de lo publicado vive en
`CHANGELOG.md`. Este plan no acumula una bitácora de sesiones.
