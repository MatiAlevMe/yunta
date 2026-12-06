# PLAN — mvp-cuadrillas

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-05`
**Repositorio:** `yunta` · **Rama/base:** `develop`; implementación en `feat/mvp-cuadrillas` al iniciar código

## Objetivo

Construir el corte vertical de coordinación de cupos aprobado en el ADR 0002: dos faenas, trabajadores
sintéticos, canal real de texto, aceptación explícita, recuperación de una cancelación y captura local de
llegada. Entregar además un prototipo para contratista y trabajador, demo de 90 segundos, pitch de 1:30 y
despliegue reproducible.

La validación con usuarios continúa en `seleccion-proyecto`; este slug puede avanzar con datos sintéticos
sin declarar validado el mercado ni el canal.

## Resultado esperado

Una persona externa puede abrir la demo, activar dos faenas, ver una confirmación por canal real, provocar
una cancelación, observar el reemplazo y comprobar el estado final. El pitch explica el problema y el flujo
sin atribuir resultados de piloto. El despliegue usa solo datos sintéticos y muestra sus límites.

## Alcance

**Dentro:**

- ADR de arquitectura, stack, base de datos, canal y despliegue.
- Fixtures sintéticos y escenario reproducible de dos faenas.
- Oferta, aceptación, expiración, lista de espera, aviso de no viaje y recuperación.
- Reglas deterministas de compatibilidad y bloqueo de doble compromiso.
- Adaptador de canal real de texto seleccionado y probado.
- Panel operacional mínimo.
- Captura local de llegada y sincronización idempotente.
- Pruebas de concurrencia, duplicados, sobrecupo y fallo de canal.
- Prototipo visual o navegable con vistas de contratista y trabajador.
- Pantallas futuras de confianza, boletas, liquidaciones, facturas y trámites, marcadas como ficticias.
- Comparación escenificada del método tradicional frente a Yunta, marcada como simulación.
- Demo de 90 segundos, pitch de 1:30 y material de respaldo.
- Despliegue de demo con datos sintéticos, variables de entorno y procedimiento de reinicio.

**Fuera:**

- Piloto con trabajadores, contratistas o pagos reales.
- Contratos, nómina, liquidaciones, ERP, Mi DT, MiEst, Agrak o Agroprime.
- Emisión real de boletas, facturas, liquidaciones o documentos con efectos legales.
- Verificación real de identidad, antecedentes, visas, experiencia o documentos.
- Matching tipo *swipe* y alcance internacional.
- Evaluación bidireccional, ranking, scoring o listas negras.
- Audio, transcripción o voz sintética en el P0.
- *What-If*, optimización de flota y app móvil nativa.
- Certificación de contratistas o validación legal automática con Croma.
- Campaña, cuentas o contenidos de redes sociales.
- Publicación en `main`, lanzamiento público o promesa de empleo.

## Relación con selección

- `seleccion-proyecto` sigue activo hasta completar formularios, entrevistas, canal y ADR de continuidad.
- Las respuestas pendientes pueden ajustar mensajes y prioridades, pero no bloquean el núcleo sintético.
- Este slug no reabre la elección de proyecto. Un cambio de dirección requiere ADR, no una decisión implícita
  en el código.
- Los hallazgos de validación se incorporan a `docs/knowledge/` y desde allí al `HANDOFF.md`.

## Roles por confirmar en reunión

No hay roles definitivos. La siguiente es una propuesta de cobertura para discutir, no una asignación.

| Función | Propuesta inicial | Responsabilidad | Estado |
|---|---|---|---|
| Product Owner | Tomás | Prioridades, relación con contratistas, aceptación de historias y límites del pitch | Candidato propuesto; confirmar |
| Líder técnico y entrega | Matías | ADR de stack, coordinación de implementación, demo y QA | Por confirmar |
| Canal, offline y despliegue | Miguel | Proveedor, adaptador, prueba entre teléfonos, entorno y operación | Por confirmar |
| Growth, pitch y métricas | Álvaro | Narrativa, comparación tradicional, métricas y enlace con lanzamiento | Por confirmar |
| Datos, privacidad y calidad | Gabriel | Fixtures, pruebas, fuentes, privacidad y revisión de afirmaciones | Por confirmar |

Tomás es candidato a Product Owner por su acceso a contactos y contexto de contratistas; no se le asigna
hasta la reunión. La exploración de redes sociales de Álvaro es insumo para un trabajo posterior, no una
aprobación de campaña.

## Prototipo de producto

El prototipo explica y prueba comprensión; no simula una plataforma operativa.

- **Contratista:** faenas, cupos, confirmados, espera, ofertas, cancelaciones y reemplazos. Las tarjetas de
  boletas, liquidaciones, facturas y apoyo legal con Croma son flujo futuro no implementado.
- **Trabajador:** oportunidad, pago, horario, lugar, transporte, aceptación, estado y “no viajes”. La
  verificación es futura y no afirma que alguien esté verificado.
- **Reglas:** datos sintéticos, etiqueta “prototipo, sin validez real”, sin documentos ni Croma; boletas y
  trámites no emitidos; sin tercer rol “empleador”; sin swipe ni sellos reales; uso en entrevistas y demo,
  nunca como evidencia de adopción.

## Decisiones cerradas

1. Abrir este slug ahora y mantener `seleccion-proyecto` activo hasta cerrar su evidencia.
2. Incluir MVP, demo, pitch y despliegue; redes sociales quedan en un slug posterior.
3. Usar datos sintéticos y no presentar la demo como piloto.
4. No depender de Croma en el P0. Croma se evalúa como fuente de evidencia legal, con fuente y fecha.
5. Confirmar roles, Product Owner y liderazgo técnico en la reunión de arranque.
6. No prometer pagos, contratos, nómina, compatibilidad externa ni verificación de contratistas.
7. El canal será texto; WhatsApp, SMS u otro proveedor se eligen tras prueba real.
8. La demo de 90 segundos y el pitch de 1:30 son entregables distintos.
9. El P0 incluye prototipo de contratista y trabajador; boletas, legal y verificación son pantallas futuras
   con estados ficticios rotulados, sin afirmar identidad, antecedentes, visas ni cumplimiento.

## Decisiones abiertas

- Roles definitivos, dedicación y Product Owner.
- Lenguaje, framework, base de datos, proveedor de canal y hospedaje.
- Alcance exacto de Croma y si su uso legal requiere revisión externa.
- Fecha, audiencia y formato de la demo y el pitch.
- Responsable, herramienta y fidelidad del prototipo.
- Métricas de la comparación tradicional y límites de su guion.
- Nombre comercial, cuenta pública y disponibilidad de marca.
- Contenido y oportunidad del futuro trabajo de lanzamiento y redes.

## Hitos y tareas

### M0 · Arranque y decisiones técnicas

**T0 · Reunión de arranque**

- **Qué:** confirmar objetivo, roles, PO, disponibilidad y primer hito.
- **Cómo:** revisar este plan, el ADR 0002, la especificación del MVP y la lista de roles.
- **Criterio:** cada rol tiene responsable confirmado o vacío explícito; el equipo acepta el alcance.
- **Verificación:** acta breve en `HANDOFF.md`, sin datos personales innecesarios.

**T1 · ADR de arquitectura y stack**

- **Qué:** elegir componentes mínimos, persistencia, canal y despliegue.
- **Cómo:** comparar al menos dos opciones para canal y persistencia; considerar pruebas, costo y operación.
- **Criterio:** decisiones, alternativas, consecuencias y pruebas de concurrencia quedan justificadas.
- **Verificación:** ADR en `docs/decisions/`; ninguna dependencia se agrega antes de aprobarlo.

**T2 · Prueba de canal real**

- **Qué:** validar oferta, aceptación y cancelación entre dos teléfonos.
- **Cómo:** proveedor candidato; registrar preparado, aceptado por proveedor, entregado y respondido.
- **Criterio:** el equipo sabe qué canal funciona, cuánto cuesta y qué fallback existe.
- **Verificación:** evidencia técnica fechada; SMS o llamada clasificados sin afirmar entrega no observada.

### M1 · Núcleo de cupos

**T3 · Fixtures y escenario**

- **Qué:** crear un contratista ficticio, dos faenas y 8–10 trabajadores sintéticos.
- **Cómo:** datos reproducibles, restricciones explícitas y una incompatibilidad de transporte.
- **Criterio:** el escenario se reinicia sin estado oculto y está marcado como sintético.
- **Verificación:** fixture versionado sin datos personales.

**T4 · Estado y transacciones**

- **Qué:** implementar oferta, aceptación, espera, expiración, cancelación y reemplazo.
- **Cómo:** reglas deterministas y transacciones en la capa de datos; el LLM no asigna cupos.
- **Criterio:** no hay sobrecupo, doble compromiso ni confirmación sin aceptación.
- **Verificación:** pruebas T-02 a T-06 de la especificación del MVP.

**T5 · Adaptador de canal**

- **Qué:** normalizar mensajes de entrada y salida.
- **Cómo:** distinguir mensaje preparado, aceptado, entregado, respondido y aceptación en el sistema.
- **Criterio:** un fallo del proveedor no crea confirmación; un duplicado no crea otra reserva.
- **Verificación:** T-03 y T-08 con eventos repetidos y error simulado.

**T6 · Panel operacional**

- **Qué:** mostrar por faena cupos, confirmados, disponibles, espera, ofertas, cancelaciones y reemplazos.
- **Cómo:** leer el estado persistido; no mantener totales paralelos en la interfaz.
- **Criterio:** el panel coincide con la base después de aceptar, cancelar y recuperar.
- **Verificación:** recorrido manual repetido desde un estado limpio.

### M2 · Recuperación y offline

**T7 · Cancelación y reemplazo**

- **Qué:** liberar un cupo y ofrecerlo al siguiente compatible.
- **Cómo:** una sola oferta activa y confirmación solo con aceptación explícita.
- **Criterio:** se recupera una vacante sin duplicarla; la persona en espera recibe un estado claro.
- **Verificación:** T-05 y evidencia del historial de eventos.

**T8 · Captura local de llegada**

- **Qué:** registrar llegada en modo avión y sincronizar al reconectar.
- **Cómo:** identificador local, cola idempotente y resolución visible de conflictos.
- **Criterio:** sobrevive al cierre, sincroniza una vez y conserva conflictos sin sobrescribir.
- **Verificación:** T-07 en el dispositivo de demo; fallback sin NFC si se usa NFC.

### M3 · Demo, pitch y despliegue

**T9 · Suite de aceptación**

- **Qué:** ejecutar las pruebas obligatorias del MVP.
- **Cómo:** T-01 a T-10, más build limpio y reinicio de fixtures.
- **Criterio:** los resultados se registran con fecha, entorno y límites.
- **Verificación:** salida reproducible en el repo o enlace técnico sin secretos.

**T10 · Comparación tradicional vs Yunta**

- **Qué:** escenificar el método actual (llamadas, mensajes, planilla) frente al flujo de Yunta.
- **Cómo:** mismo escenario y mismas restricciones; mostrar decisiones y estado, no actores reales.
- **Criterio:** se etiqueta como **simulación**, no como piloto ni medición de impacto.
- **Verificación:** no se inventan tiempos, ahorros ni viajes evitados.

**T11 · Demo de 90 segundos**

- **Qué:** guion corto con problema, dos faenas, aceptación, cancelación, reemplazo y offline.
- **Cómo:** partir de un estado limpio; incluir plan B y video de respaldo.
- **Criterio:** la acción final es observable y el estado coincide con el panel.
- **Verificación:** dos ejecuciones cronometradas y una grabación de respaldo.

**T12 · Pitch de 1:30**

- **Qué:** narrativa breve para jurado o aliado.
- **Cómo:** 0–15 problema y usuario; 15–35 método tradicional vs Yunta; 35–55 flujo demostrado y
  diferencial; 55–75 evidencia, límites y estado de validación; 75–90 siguiente paso.
- **Criterio:** no afirma tracción, piloto, precios ni ventajas de competidores sin evidencia.
- **Verificación:** revisión contra `competencia.md`, `estrategia-comercial.md` y `publicacion-segura.md`.

**T13 · Despliegue de demo**

- **Qué:** publicar un entorno reproducible con datos sintéticos e instrucciones.
- **Cómo:** variables de entorno, migración o semilla, logs sin secretos, reinicio y rollback.
- **Criterio:** una persona externa puede ejecutar el recorrido; no hay datos reales ni credenciales en Git.
- **Verificación:** README, prueba desde entorno limpio, revisión de permisos y autorización de publicación.

### Línea paralela · Croma y evidencia legal

**T14 · Evaluación acotada de Croma**

- **Qué:** identificar si Croma aporta evidencia legal citable para el producto.
- **Cómo:** casos de uso concretos, cobertura, términos, costo, fuentes, fecha, privacidad y límites.
- **Criterio:** existe un memo go/no-go; no se presenta como certificación ni se integra al núcleo sin ADR.
- **Verificación:** fuentes primarias y revisión legal; cualquier uso muestra enlace, fecha y alcance.

Croma no bloquea M0–M3 ni se usa para decidir cupos, contratación o verificación de contratistas.

### M4 · Prototipo y comprensión

Puede iniciarse después de T0 y usarse en las conversaciones de validación; no necesita esperar al núcleo.

**T15 · Prototipo contratista y trabajador**

- **Qué:** maqueta visual o navegable con los dos roles y el recorrido de cupos.
- **Cómo:** faena, oferta, aceptación, “no viajes”, reemplazo, estado y módulos futuros rotulados.
- **Criterio y verificación:** comprensión de hoy vs. futuro, sin documentos reales, Croma ni datos personales.

**T16 · Prueba de comprensión con contratista y trabajador**

- **Qué:** mostrar el prototipo al menos a un contratista y un trabajador disponibles.
- **Cómo:** guion breve de tareas y preguntas; registrar conclusiones agregadas fuera de Git.
- **Criterio y verificación:** confusiones y límites registrados sin afirmar representatividad; consentimiento
  y datos agregados fuera de Git.

## Criterios de cierre

- [ ] Roles y Product Owner confirmados; nadie tiene dos responsabilidades incompatibles.
- [ ] ADR de stack y canal aprobado.
- [ ] Canal real probado con dos teléfonos y fallback declarado.
- [ ] Flujo de dos faenas, aceptación, cancelación y reemplazo funciona desde estado limpio.
- [ ] T-01 a T-10 ejecutadas o limitación explícita registrada.
- [ ] Panel y estado persistido coinciden.
- [ ] Captura offline y sincronización demostradas.
- [ ] Comparación tradicional etiquetada como simulación.
- [ ] Prototipo de contratista y trabajador con módulos futuros claramente marcados.
- [ ] Prototipo mostrado a un contratista y un trabajador, con hallazgos agregados.
- [ ] Demo de 90 segundos y pitch de 1:30 ensayados.
- [ ] Despliegue reproducible, sin datos personales ni secretos.
- [ ] Documentación, índice y handoff actualizados.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Se intenta construir todo el blueprint | Nada termina de punta a punta | P0 cerrado; evaluación, audio, Croma y redes fuera |
| Roles sin dueño o PO simbólico | Decisiones lentas y retrabajo | Reunión T0 con responsables y suplencias explícitas |
| Elegir stack por entusiasmo | Deuda y demo frágil | ADR con alternativas, pruebas y operación |
| Canal no disponible | Flujo simulado | Prueba T2 antes de prometer; fallback declarado |
| La comparación se presenta como impacto | Sobrepromesa | Etiqueta de simulación y métricas separadas |
| Redes sociales distraen el MVP | Demo incompleta | Trabajo posterior con slug propio |
| El prototipo se confunde con producto real | Expectativas y promesas falsas | Etiqueta visible, datos sintéticos y guion de límites |
| La verificación visual simula un sello real | Falsa confianza y daño a trabajadores | Estados ficticios rotulados; verificación real solo con ADR y proveedor |
| Boletas o liquidaciones simuladas parecen válidas | Riesgo legal y tributario | Pantallas futuras sin emisión ni validez; revisión externa antes de implementar |
| Croma se presenta como certificación | Riesgo legal y de confianza | T14, fuentes, revisión legal y ningún uso automático |
| Datos reales entran a la demo | Privacidad | Fixtures sintéticos, revisión y `.gitignore` |
| Despliegue público sin autorización | Incidente y falsa validación | Puerta de publicación y datos sintéticos |

## Referencias

- Reglas: [`AGENTS.md`](../../../AGENTS.md)
- Mapa: [`docs/README.md`](../../README.md)
- Selección activa: [`../seleccion-proyecto/HANDOFF.md`](../seleccion-proyecto/HANDOFF.md)
- Decisión: [`../../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- MVP: [`../../plans/2026-12-05-mvp-cuadrillas.md`](../../plans/2026-12-05-mvp-cuadrillas.md)
- Coordinación: [`../../knowledge/coordinacion-cuadrillas.md`](../../knowledge/coordinacion-cuadrillas.md)
- Competencia: [`../../knowledge/competencia.md`](../../knowledge/competencia.md)
- Estrategia comercial: [`../../knowledge/estrategia-comercial.md`](../../knowledge/estrategia-comercial.md)
- Mentoría y confianza: [`../../knowledge/mentoria-joaquin-lavin-2026-12-05.md`](../../knowledge/mentoria-joaquin-lavin-2026-12-05.md)
- Offline: [`../../knowledge/offline-internacional.md`](../../knowledge/offline-internacional.md)
- Demo: [`../../guides/demo.md`](../../guides/demo.md)
- Publicación segura: [`../../guides/publicacion-segura.md`](../../guides/publicacion-segura.md)
- Validación: [`../../guides/validacion-usuarios.md`](../../guides/validacion-usuarios.md)
