# PLAN — mvp-cuadrillas

> Máximo ~300 líneas. El estado y la siguiente acción viven en `HANDOFF.md`.

**Slug:** `mvp-cuadrillas` · **Actualizado:** `2026-12-06`
**Repositorio:** `yunta` · **Rama/base:** `develop`; el núcleo se ejecuta en `feat/backend-core`

## Objetivo

Construir el corte vertical de coordinación de cupos aprobado en el ADR 0002: dos faenas, trabajadores
sintéticos, canal real de texto, aceptación explícita, recuperación de una cancelación y captura local de
llegada. Entregar además un prototipo para contratista y trabajador, demo de 90 segundos, pitch de 1:30 y
despliegue reproducible.

La validación con usuarios quedó como deuda abierta (B-002 y B-010) tras el cierre de `seleccion-proyecto`
(ADR 0005); este slug avanza con datos sintéticos sin declarar validado el mercado, el canal, la
disposición de pago ni el impacto.

## Resultado esperado

Una persona externa repite la demo desde un reinicio conocido: dos faenas, confirmación real, cancelación,
reemplazo y estado final coherente. El pitch no atribuye resultados de piloto.

## Alcance

**Dentro:**

- ADR de arquitectura, stack, persistencia, canal y despliegue.
- Fixtures sintéticos, escenario reiniciable y escenario reproducible de dos faenas.
- Oferta, aceptación, expiración, lista de espera, aviso de no viaje y recuperación.
- Reglas deterministas de compatibilidad y bloqueo de doble compromiso.
- Adaptador de canal real de texto seleccionado y probado entre dos teléfonos.
- Distinción entre preparado, aceptado por proveedor, entregado, respondido y aceptación en el sistema.
- Panel operacional mínimo e historial de eventos.
- Captura local de llegada y sincronización idempotente.
- Pruebas de concurrencia, duplicados, sobrecupo, fallo de canal y reinicio.
- Prototipo con vistas de contratista y trabajador; futuras, separadas y rotuladas.
- Comparación escenificada del método tradicional frente a Yunta, marcada como simulación.
- Demo de 90 segundos, pitch de 1:30 y material de respaldo.
- Despliegue de demo con datos sintéticos, variables de entorno y procedimiento seguro de reinicio.

**Fuera:**

- Piloto con trabajadores, contratistas o pagos reales.
- Contratos, nómina, liquidaciones, ERP, Mi DT, MiEst, Agrak o Agroprime.
- Emisión real o simulada de boletas, facturas, liquidaciones o documentos con apariencia legal.
- Verificación real de identidad, antecedentes, visas, experiencia o documentos.
- Sellos de “cuadrilla verificada”, evaluación bidireccional, ranking, scoring o listas negras.
- *Matching* tipo *swipe* y alcance internacional operativo.
- Audio, transcripción o voz sintética en el P0.
- *What-If*, optimización de flota y app móvil nativa.
- Certificación de contratistas, asesoría legal automática o Croma como dependencia.
- Campaña, cuentas o contenidos de redes sociales.
- Publicación en `main`, lanzamiento público o promesa de empleo.

## Relación con selección

`seleccion-proyecto` se cerró y archivó el 2026-12-06 sin evidencia consolidada (ADR 0005); B-002 y
B-010 siguen abiertos en `BACKLOG.md`. Las respuestas pendientes ajustan mensajes, no bloquean el núcleo
sintético. Este slug no reabre la elección: un cambio de dirección requiere ADR, no código.

## Roles por confirmar en reunión

No hay roles definitivos. Esta es una propuesta de cobertura, no una asignación.

| Función | Propuesta inicial | Responsabilidad | Estado |
|---|---|---|---|
| Product Owner | Tomás | Prioridades, relación con contratistas, aceptación de historias y límites del pitch | Candidato propuesto; confirmar |
| Líder técnico y entrega | Matías | ADR de stack, coordinación de implementación, demo y QA | Por confirmar |
| Canal, offline y despliegue | Miguel | Proveedor, adaptador, prueba entre teléfonos, entorno y operación | Por confirmar |
| Growth, pitch y métricas | Álvaro | Narrativa, comparación tradicional, métricas y enlace con lanzamiento | Por confirmar |
| Datos, privacidad y calidad | Gabriel | Fixtures, pruebas, fuentes, privacidad y revisión de afirmaciones | Por confirmar |

Tomás es candidato a Product Owner por su acceso a contactos y contexto de contratistas; no se le asigna
hasta la reunión. La exploración de redes de Álvaro es insumo posterior, no aprobación de campaña.

## Prototipo de producto

- **Contratista:** faenas, cupos, confirmados, espera, ofertas, cancelaciones y reemplazos.
- **Trabajador:** oportunidad, pago declarado, horario, lugar, transporte, aceptación, estado y “no viajes”.
- **Zona futura separada:** confianza, verificación, boletas, liquidaciones, facturas y trámites, bajo el
  rótulo “Futuro / no implementado / sin validez”; sin sellos, índices, RUT, montos ni documentos aparentes.
- Datos sintéticos y etiqueta “prototipo, sin validez real”; nunca evidencia de adopción.

Los pilares Agent/Trust/Optimizer/Recovery/Compliance son un mapa de visión para el producto; su
detalle y límites viven en [`coordinacion-cuadrillas.md`](../../knowledge/coordinacion-cuadrillas.md).
El motor matemático experimental del Optimizer existe en `optimization/`, pero su integración
operacional requiere autorización de etapa.

## Decisiones cerradas

1. Abrir este slug; `seleccion-proyecto` se cerró sin evidencia consolidada (ADR 0005) y su deuda sigue en `BACKLOG.md`.
2. Incluir MVP, demo, pitch y despliegue; redes sociales quedan en un slug posterior.
3. Usar datos sintéticos y no presentar la demo como piloto.
4. No depender de Croma. Se evalúa como fuente de evidencia legal, con fuente y fecha.
5. Confirmar roles, Product Owner y liderazgo técnico en la reunión de arranque.
6. No prometer pagos, contratos, nómina, compatibilidad externa ni verificación.
7. El canal será texto; WhatsApp, SMS u otro proveedor se eligen tras prueba real.
8. Demo de 90 segundos y pitch de 1:30 son entregables distintos.
9. El prototipo muestra ambos roles; boletas, legal y verificación son pantallas futuras sin validez.
10. Los blueprints v5–v8 son propuestas no vigentes; sus funciones no amplían este alcance.
11. La aceptación es operacional, no contrato ni consentimiento legal.
12. El reinicio de demo es determinista y seguro; no se expone como borrado público.
13. Una función no probada en el recorrido no se presenta como producto actual.
14. El ADR 0003 cierra T1. T3–T5 se ejecutan en el slug `backend-core` con `backend/INTEGRACION_BACKEND.md`.

## Decisiones abiertas

- Roles definitivos, dedicación y Product Owner.
- Alcance exacto de Croma y revisión externa antes de cualquier uso.
- Fecha, audiencia y formato de la demo y el pitch.
- Responsable, herramienta y fidelidad del prototipo.
- Métricas de comparación tradicional y límites de su guion.
- Nombre comercial, cuenta pública y disponibilidad de marca.
- Contenido y oportunidad del futuro trabajo de lanzamiento y redes.

## Construcción verificable

### Matriz de afirmación y evidencia

| Afirmación permitida | Evidencia obligatoria | Tarea |
|---|---|---|
| “La oferta y la respuesta usan un canal real” | Dos teléfonos completan el ciclo; entrega y aceptación se registran por separado | T2, T5, T9 |
| “No hay sobrecupo” | T-02: dos cupos, tres aceptaciones concurrentes, dos confirmaciones | T4, T9 |
| “No hay doble compromiso” | T-04: la segunda faena superpuesta se rechaza | T4, T9 |
| “Una vacante se recupera” | Cancelación, oferta al siguiente compatible y aceptación explícita | T7, T9 |
| “La persona sabe si no tiene cupo” | Mensaje y panel muestran el mismo estado de no viaje | T6, T8 |
| “La llegada se captura sin señal” | Modo avión, cierre, reapertura y sincronización única | T8, T9 |
| “La demo es repetible” | T-11 desde dos estados sucios distintos | T3, T13 |
| “Los datos son sintéticos” | Fixtures identificados y reinicio sin datos residuales | T3, T13 |

**Congelamiento:** antes de la demo, toda afirmación del pitch debe apuntar a una prueba ejecutada y a una
evidencia registrada. Si no existe, se retira del discurso actual o se traslada explícitamente al roadmap.
Que una función se ejecute en vivo demuestra funcionamiento, no impacto.

## Hitos y tareas

### M0 · Arranque y decisiones técnicas

**T0 · Reunión de arranque** — **Cerrada el 2026-12-06** con vacíos explícitos; acta en `HANDOFF.md`.

- **Qué:** confirmar objetivo, roles, PO, disponibilidad, fuentes y primer hito.
- **Cómo:** revisar este plan, ADR 0002, MVP, handoff y matriz de evidencia.
- **Criterio:** cada rol tiene responsable confirmado o vacío explícito; el equipo acepta el P0.

**T1 · ADR de arquitectura y stack**

- **Qué:** elegir componentes mínimos, persistencia, canal, reinicio y despliegue.
- **Cómo:** comparar al menos dos opciones para canal y persistencia; considerar concurrencia, pruebas,
  costo, privacidad y operación.
- **Criterio:** decisiones, alternativas, consecuencias y pruebas quedan justificadas.
- **Verificación:** ADR en `docs/decisions/`; ninguna dependencia se agrega antes de aprobarlo.

**T2 · Prueba de canal real**

- **Qué:** validar oferta, aceptación y cancelación entre dos teléfonos.
- **Cómo:** definir timebox y criterio de fallo antes de probar; registrar preparado, aceptado por proveedor,
  entregado y respondido.
- **Criterio:** el equipo sabe qué canal funciona, cuánto cuesta y qué fallback existe.
- **Verificación:** evidencia técnica fechada; SMS o llamada sin afirmar entrega no observada. Telegram no
  cumple el escenario sin datos móviles.

### M1 · Núcleo de cupos

**T3 · Fixtures y reinicio**

- **Qué:** crear contratista ficticio, dos faenas y 8–10 trabajadores sintéticos.
- **Cómo:** datos reproducibles, una incompatibilidad de transporte y un reinicio protegido de demo.
- **Criterio:** desde dos estados sucios distintos se obtiene el mismo fixture, sin datos residuales.
- **Verificación:** T-11 y fixture versionado sin datos personales.

**T4 · Estado y transacciones**

- **Qué:** implementar oferta, aceptación, espera, expiración, cancelación y reemplazo.
- **Cómo:** reglas deterministas y transacciones en la capa de datos; el LLM no asigna cupos.
- **Criterio:** no hay sobrecupo, doble compromiso ni confirmación sin aceptación.
- **Verificación:** pruebas T-02 a T-06 de la especificación.

**T5 · Adaptador de canal**

- **Qué:** normalizar mensajes de entrada y salida.
- **Cómo:** distinguir preparado, aceptado, entregado, respondido y aceptación en el sistema.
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
- **Verificación:** T-05 e historial de eventos.

**T8 · Captura local de llegada**

- **Qué:** registrar llegada en modo avión y sincronizar al reconectar.
- **Cómo:** identificador local, cola idempotente y resolución visible de conflictos.
- **Criterio:** sobrevive al cierre, sincroniza una vez y conserva conflictos sin sobrescribir.
- **Verificación:** T-07 en el dispositivo de demo; fallback sin NFC si se usa NFC.

### M3 · Demo, pitch y despliegue

**T9 · Suite de aceptación y trazabilidad**

- **Qué:** ejecutar las pruebas obligatorias y completar la matriz de evidencia.
- **Cómo:** T-01 a T-11, build limpio, reinicio de fixtures y registro de límites.
- **Criterio:** cada afirmación conservada tiene prueba, resultado, entorno y fecha.
- **Verificación:** salida reproducible en el repo o enlace técnico sin secretos.

**T10 · Comparación tradicional vs Yunta**

- **Qué:** escenificar llamadas, mensajes y planilla frente al flujo de Yunta.
- **Cómo:** mismo escenario y restricciones; mostrar decisiones y estado, no actores reales.
- **Criterio:** se etiqueta como simulación, no como piloto ni medición de impacto.
- **Verificación:** no se inventan tiempos, ahorros, viajes evitados ni jornadas adicionales.

**T11 · Demo de 90 segundos**

- **Qué:** guion con problema, dos faenas, aceptación, cancelación, reemplazo y offline.
- **Cómo:** reinicio determinista; incluir plan B y video de respaldo.
- **Criterio:** la acción final es observable y el estado coincide con el panel.
- **Verificación:** dos ejecuciones cronometradas y una grabación de respaldo. Borrador: [`DEMO-90S.md`](DEMO-90S.md).

**T12 · Pitch de 1:30**

- **Qué:** narrativa breve para jurado o aliado.
- **Cómo:** problema, método tradicional vs Yunta, flujo demostrado, evidencia y límites.
- **Criterio:** no afirma tracción, piloto, precios, impacto ni ventajas no auditadas.
- **Verificación:** revisión contra competencia, estrategia, demo y matriz de evidencia. Borrador: [`DEMO-90S.md`](DEMO-90S.md).

**T13 · Despliegue de demo**

- **Qué:** publicar un entorno reproducible con datos sintéticos e instrucciones.
- **Cómo:** variables de entorno, semilla, logs sin secretos, reinicio y rollback.
- **Criterio:** una persona externa completa el recorrido; el reinicio está protegido y no hay datos reales.
- **Verificación:** README, prueba desde entorno limpio, permisos y autorización de publicación.

### Línea paralela · Croma y evidencia legal

**T14 · Evaluación acotada de Croma** — Identificar si aporta evidencia legal citable. Criterio: memo con
casos de uso, cobertura, términos, costo, fuentes, fecha, privacidad y revisión legal; no certifica ni se
integra sin ADR. No bloquea M0–M3 ni decide cupos, contratación o verificación.

### M4 · Prototipo y comprensión

Puede iniciarse después de T0 y usarse en validación; no necesita esperar el núcleo.

**T15 · Prototipo contratista y trabajador**

- **Qué:** maqueta visual o navegable con los dos roles y el recorrido de cupos.
- **Cómo:** faena, oferta, aceptación, “no viajes”, reemplazo, estado y zona futura rotulada.
- **Criterio:** comprensión de hoy vs. futuro, sin documentos reales ni datos personales.
- **Verificación:** recorrido revisado contra el guion y el handoff.

**T16 · Prueba de comprensión**

- **Qué:** mostrar el prototipo al menos a un contratista y un trabajador disponibles.
- **Cómo:** guion breve de tareas y preguntas; registrar conclusiones agregadas fuera de Git.
- **Criterio:** confusiones y límites registrados sin afirmar representatividad.
- **Verificación:** consentimiento y datos agregados fuera de Git.

## Criterios de cierre

- [x] T0 cerrada con roles confirmados o vacío explícito (2026-12-06).
- [x] ADR de stack, canal, reinicio y despliegue aprobado (ADR 0003) y ADR 0007 aceptado con banderas en `false`.
- [x] Canal real probado con dos teléfonos: ida y vuelta OK (fecha/proveedor exactos no registrados).
- [x] Flujo de dos faenas, aceptación, cancelación y reemplazo funciona desde estado limpio (E2E local/Docker).
- [ ] T-01 a T-11 ejecutadas y matriz completa; deuda aceptada B-150.
- [x] Panel, offline y reinicio determinista coinciden con el estado persistido (local/Docker); Railway B-135.
- [ ] Comparación tradicional vs Yunta etiquetada como simulación; deuda B-151.
- [ ] Prototipo mostrado a ambos perfiles con hallazgos agregados; deuda B-152.
- [x] Demo de 90 segundos y pitch de 1:30 ensayados con grabación de respaldo.
- [x] Despliegue reproducible y documentación actualizada, sin datos personales ni secretos; persistencia
  entre redespliegues en B-135/B-136.

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Ampliar el blueprint o elegir stack por entusiasmo | Nada termina; demo frágil | P0 cerrado, pilares como visión y ADR con alternativas |
| Roles sin dueño o PO simbólico | Decisiones lentas y retrabajo | T0 con responsables y suplencias explícitas |
| Canal no disponible | Flujo simulado | Timebox T2, evidencia real y fallback declarado |
| Comparación o función viva presentada como impacto | Sobrepromesa | Etiqueta de simulación y matriz de evidencia |
| Reinicio destructivo mal expuesto | Pérdida de datos o incidente | Entorno de demo, autorización y diseño en ADR |
| Prototipo con sellos, boletas o Croma parece válido | Falsa confianza, riesgo legal y tributario | Zona futura rotulada sin valores; revisión externa y sin integración |
| Datos reales o despliegue público sin control | Privacidad y falsa validación | Fixtures sintéticos, revisión, `.gitignore` y autorización |

## Referencias

- Reglas y mapa: [`AGENTS.md`](../../../AGENTS.md), [`docs/README.md`](../../README.md), [selección](../../archive/seleccion-proyecto/HANDOFF.md), [`ADR 0002`](../../decisions/0002-seleccion-coordinacion-cuadrillas.md), [MVP](../../plans/2026-12-05-mvp-cuadrillas.md).
- Conocimiento: [coordinación y pilares](../../knowledge/coordinacion-cuadrillas.md), [competencia](../../knowledge/competencia.md), [estrategia](../../knowledge/estrategia-comercial.md), [mentoría](../../knowledge/mentoria-joaquin-lavin-2026-12-05.md), [offline](../../knowledge/offline-internacional.md), [agentes](../../knowledge/agentes-confiables.md).
- Guías: [demo](../../guides/demo.md), [publicación segura](../../guides/publicacion-segura.md), [validación](../../guides/validacion-usuarios.md).
