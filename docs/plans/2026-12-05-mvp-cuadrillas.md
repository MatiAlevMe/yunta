# MVP — coordinación de cupos y recuperación de cuadrillas

- **Fecha:** 2026-12-05
- **Estado:** Aprobada como corte de hackathon; P0 congelado el 2026-12-05; validación de usuarios y canal pendiente
- **Dirección:** [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- **Producto de trabajo:** Yunta — coordinación de cuadrillas

## Objetivo

Demostrar un ciclo cerrado en el que dos faenas de un mismo contratista compiten por trabajadores
compatibles: una persona confirma un cupo, no puede quedar en dos faenas superpuestas y, cuando alguien
cancela, la vacante se ofrece al siguiente trabajador compatible.

La demo debe probar el estado operacional, no solo mostrar mensajes. La acción final es una confirmación
trazable y una vacante recuperada, sin contrato, pago ni certificación oficial.

La aceptación registrada es un **hecho operacional**: indica que la persona respondió afirmativamente a
una oferta. No es un contrato, un consentimiento informado legal ni una verificación de identidad,
documentos, competencias o condiciones.

## Usuarios y alcance

| Actor | Necesidad | Uso en el MVP |
|---|---|---|
| Contratista o encargado | Cubrir dos faenas sin sobrecupos ni dobles compromisos | Crea faenas, revisa estados y autoriza la convocatoria |
| Trabajador de temporada | Saber si tiene cupo antes de viajar | Recibe, acepta, rechaza o cancela por un canal real |
| Sistema | Mantener un estado consistente | Aplica reglas deterministas, expira ofertas y recupera vacantes |

**Datos de demo:** un contratista ficticio, dos faenas, 8–10 trabajadores sintéticos y un solo día
operativo. No se usan nombres, teléfonos, documentos ni ubicaciones de personas reales.

### Dentro del P0

- Dos faenas con cupos, horario, lugar, pago declarado y condiciones de transporte.
- Una base sintética de trabajadores con disponibilidad y restricciones explícitas.
- Oferta y respuesta por un canal real de texto.
- Compatibilidad determinista y explicable.
- Reserva o confirmación con aceptación explícita y vencimiento.
- Lista de espera, aviso de no viaje y recuperación de una cancelación.
- Panel mínimo con estados operacionales.
- Registro local de llegada sin señal y sincronización posterior.
- Prueba real de SMS o llamada si se promete funcionar sin datos móviles.

### Fuera del MVP

- Marketplace abierto, ofertas públicas o postulaciones.
- Voz multilingüe y audio como requisito del flujo.
- *What-If* de transporte y simulación B0/B1/B2.
- Croma, consulta de RUT o validación de contratistas.
- OCR, fotos de documentos y alertas de vencimiento.
- Contratos, firma electrónica, pagos, liquidaciones o nómina oficial.
- Exportación declarada compatible con Mi DT, MiEst, Agrak u otro ERP.
- Scoring de trabajadores, listas negras o predicción de inasistencia.
- App móvil nativa y optimización de flota.
- Integración institucional no verificada.

## Flujo principal

```text
Contratista crea Faena A y Faena B con cupos superpuestos
  → sistema selecciona trabajadores compatibles
  → oferta enviada por el canal real
  → trabajador acepta una faena
  → cupo confirmado y bloqueo de la faena incompatible
  → trabajador cancelado o cupo liberado
  → siguiente compatible recibe la vacante
  → aceptación y estado actualizado
```

## Requisitos funcionales

### FR-01 · Crear faenas

El contratista debe poder crear dos faenas con identificador, fecha, hora de inicio y término, lugar,
cupos, pago declarado, punto de encuentro y requisitos operacionales.

**Aceptación:** ambas faenas persisten y el panel muestra cupos publicados, confirmados y disponibles.
No se permite publicar cupos negativos ni cambiar la capacidad por debajo de los confirmados.

### FR-02 · Mantener una base sintética

La base de demo debe contener trabajadores con identificador, disponibilidad, medio de transporte y
restricciones declaradas. El idioma se usa solo para comunicar; no se usa para ordenar ni filtrar.

**Aceptación:** los fixtures identifican datos sintéticos y no incluyen atributos protegidos ni
documentos. Al menos un trabajador es incompatible con una faena por una restricción explícita.

### FR-03 · Enviar ofertas por un canal real

Una oferta debe enviarse a un teléfono de prueba y registrar por separado:

- mensaje preparado;
- mensaje aceptado por el proveedor;
- entrega o acuse, si el proveedor lo entrega;
- respuesta del trabajador;
- aceptación explícita en el sistema.

**Aceptación:** “enviado” no equivale a “entregado” ni a “confirmado”. Un fallo del proveedor se muestra
como error y no crea una confirmación.

### FR-04 · Calcular compatibilidad explicable

La elegibilidad debe depender de reglas duras y auditables: faena, fecha, horario, disponibilidad,
transporte y requisitos declarados. El orden de la lista de espera debe ser explícito.

**Aceptación:** cada propuesta puede explicar por qué la persona es compatible y por qué fue priorizada.
No se usan nacionalidad, idioma, edad, género, origen social, sindicación ni otros atributos protegidos.

### FR-05 · Confirmar sin sobrecupo

La aceptación debe ejecutarse como una operación atómica. Una persona no puede tener dos
confirmaciones superpuestas y una faena no puede superar sus cupos.

**Aceptación:** con dos cupos y tres aceptaciones simultáneas, solo se confirman dos. La tercera recibe
lista de espera o un rechazo explícito, nunca una confirmación silenciosa.

### FR-06 · Distinguir estados

El sistema debe conservar, como mínimo:

| Estado | Significado |
|---|---|
| `EN_ESPERA` | Persona compatible sin cupo asignado |
| `OFERTA_ENVIADA` | Mensaje preparado o enviado; todavía no hay aceptación |
| `CONFIRMADA` | La persona aceptó explícitamente y ocupa un cupo |
| `RECHAZADA` | La persona declinó la oferta |
| `EXPIRADA` | Venció el plazo sin aceptación |
| `CANCELADA` | Una confirmación dejó de estar vigente |
| `ASISTIO` | Llegada registrada y sincronizada |
| `NO_ASISTIO` | Cierre operacional revisado por una persona, sin llegada registrada |

**Aceptación:** falta de respuesta no se transforma en rechazo, asistencia ni confirmación. El cierre de
`NO_ASISTIO` requiere revisión humana; no se infiere por silencio, falta de conexión ni un único evento.
El estado operacional no se convierte en evaluación, puntaje ni historial público.

### FR-07 · Recuperar una vacante

Una cancelación debe liberar el cupo según una regla explícita y ofrecerlo al siguiente trabajador
compatible. El reemplazo no se confirma hasta que esa persona acepte.

**Aceptación:** una cancelación genera como máximo una nueva oferta activa y un reemplazo confirmado. Un
webhook o mensaje duplicado no crea una segunda reserva ni duplica la vacante.

### FR-08 · Avisar “no viajes”

Quien está en espera o no alcanzó cupo debe recibir un estado inequívoco: no debe viajar hasta recibir
una confirmación. El mensaje no puede sugerir que la postulación o el interés equivalen a cupo.

**Aceptación:** el texto y el panel usan el mismo estado. Una persona confirmada no recibe un aviso de no
viaje por error.

### FR-09 · Panel operacional mínimo

El panel debe mostrar, por faena: cupos publicados, confirmados, disponibles, personas en espera,
ofertas activas, cancelaciones y vacantes recuperadas.

**Aceptación:** el estado mostrado coincide con el estado persistido y se actualiza tras aceptar,
cancelar o recuperar una vacante.

### FR-10 · Captura local de llegada

El registro de llegada debe poder capturarse en modo avión, guardar un identificador local, sobrevivir
al cierre de la aplicación y sincronizarse una sola vez al recuperar conexión.

**Aceptación:** se muestra `pendiente`, luego `recibido`, sin duplicados. Un conflicto se conserva y se
explica; no se sobrescribe en silencio.

### FR-11 · Fallback sin datos móviles

Si se promete SMS o llamada, debe existir una prueba real de ida y vuelta. Telegram no cumple el
escenario sin datos móviles. Si el fallback no se implementa, se declara como no disponible.

**Aceptación:** el equipo puede mostrar la solicitud, la respuesta y el estado resultante, sin afirmar
que un mensaje fue entregado cuando solo se preparó.

### FR-12 · Exportación acotada, solo si se implementa

La salida opcional es un CSV genérico de personas confirmadas con faena, horario y estado de aceptación.
No se etiqueta como nómina, contrato ni archivo compatible con un sistema externo.

**Aceptación:** el CSV no contiene campos inventados de remuneración, documentos ni seguridad social.

### FR-13 · Reinicio determinista del escenario

La demo debe poder volver a un estado inicial conocido y reproducible sin conservar ofertas,
confirmaciones, llegadas ni conflictos de una corrida anterior.

**Aceptación:** dos reinicios desde estados sucios distintos producen los mismos identificadores, cupos,
personas y condiciones iniciales. La operación está restringida al entorno de demo, exige autorización y
no puede eliminar datos de un entorno real. Su implementación concreta se decide en el ADR técnico.

## Requisitos no funcionales

1. **Idempotencia:** el mismo evento externo no duplica ofertas, confirmaciones ni llegadas.
2. **Concurrencia:** las invariantes se aplican en la capa de datos, no solo en la interfaz.
3. **Privacidad:** datos sintéticos en la demo, mínimo privilegio y retención definida antes de usar
   datos reales.
4. **Accesibilidad:** mensajes breves, una acción por paso, confirmación explícita y números grandes en
   el panel.
5. **Procedencia:** cada dato externo o simulado se etiqueta como en vivo, cacheado o sintético.
6. **Degradación:** errores de canal, fuente o base de datos se muestran con estado y siguiente acción.
7. **Núcleo internacional:** fechas, horas, moneda, identificadores y textos no se hardcodean a Chile;
   la demo usa un `country-pack` chileno y un fixture de segundo país.
8. **Trazabilidad:** aceptación, cancelación y recuperación dejan eventos con fecha, actor y motivo.
9. **Honestidad de confianza:** ningún sello, índice, documento o estado ficticio puede presentarse como
   verificación real; las pantallas futuras se separan del flujo actual y declaran que no tienen validez.
10. **Reproducibilidad:** el escenario de demo se reinicia de forma determinista y no depende de estado
    oculto, servicios externos ni datos de corridas anteriores.

## Arquitectura candidata, sin stack elegido

| Componente | Responsabilidad |
|---|---|
| Adaptador de canal | Normalizar eventos de entrada y salida, distinguir entrega de aceptación |
| Servicio de cupos | Crear faenas, gestionar ofertas, aplicar máquina de estados y transacciones |
| Reglas de compatibilidad | Filtrar y ordenar candidatos con criterios explicables |
| Registro de eventos | Auditar aceptación, cancelación, reemplazo y llegada |
| Cliente de terreno | Capturar llegada offline y sincronizar de forma idempotente |
| Panel operacional | Mostrar el estado persistido y las acciones autorizadas |
| Fixtures de demo | Cargar escenario reproducible y datos sintéticos |

El lenguaje, framework, base de datos, proveedor de canal y mecanismo de sincronización requieren un ADR
de arquitectura y stack. Esta especificación no los elige.

## Límites de confianza y validez

- La confianza del P0 es **consistencia operacional**, no certificación de personas ni empresas.
- No se implementan badge, sello “verificado”, índice de cumplimiento, ranking, score ni prioridad por
  historial.
- Identidad, antecedentes, visas, competencias, boletas, liquidaciones, facturas y trámites quedan fuera.
- Las pantallas futuras se agrupan en una sección separada con rótulo visible
  “Futuro / no implementado / sin validez”, sin valores que parezcan documentos o verificaciones reales.
- `ASISTIO` y `NO_ASISTIO` son estados operacionales corregibles; no alimentan reputación ni acceso futuro.
- Las métricas de cupos, cancelaciones y recuperación describen la demo. No demuestran viajes evitados,
  ahorro, formalización, continuidad laboral ni impacto.

## Escenario de aceptación

- **Faena A:** 2 cupos, cosecha, mismo horario que B, paradero norte.
- **Faena B:** 3 cupos, mismo horario que A, paradero sur.
- **Trabajadores:** 8–10 identificadores sintéticos, con al menos una incompatibilidad de transporte y
  una persona adicional en espera.
- **Contingencia:** una persona confirmada en A cancela; se ofrece el cupo a la siguiente compatible y
  el reemplazo acepta.
- **Evidencia:** panel final, historial de eventos y CSV genérico o captura de pantalla si el CSV queda
  fuera del P0.

## Pruebas obligatorias

| ID | Prueba | Resultado esperado |
|---|---|---|
| T-01 | Camino feliz | Dos faenas, ofertas y confirmaciones visibles |
| T-02 | Sobrecupo concurrente | Solo se confirman los cupos disponibles |
| T-03 | Evento duplicado | Una sola confirmación, reserva u oferta |
| T-04 | Doble compromiso | La segunda faena superpuesta se rechaza |
| T-05 | Cancelación y reemplazo | Una vacante se recupera con aceptación explícita |
| T-06 | Falta de respuesta | La oferta expira; no hay confirmación automática |
| T-07 | Modo avión y reconexión | La llegada queda pendiente y se sincroniza una vez |
| T-08 | Falla de canal | Se muestra error honesto; no se inventa entrega |
| T-09 | CSV o exportación | No incluye campos legales o de pago no verificados |
| T-10 | Segundo país de laboratorio | Fechas, moneda y textos no dependen de Chile |
| T-11 | Reinicio determinista | Dos reinicios desde estados distintos recuperan el mismo fixture, sin datos residuales |

## Demo de 90 segundos

Cada corrida parte de un reinicio determinista. Las funciones no ejecutadas en el recorrido no se nombran
como parte del producto actual.

1. **0–15 s:** problema: personas viajan sin cupo mientras otra faena queda incompleta.
2. **15–30 s:** el contratista crea o activa las dos faenas.
3. **30–50 s:** un trabajador acepta una oferta por el canal real; un segundo intento superpuesto se
   bloquea.
4. **50–70 s:** una persona cancela; el siguiente compatible recibe la vacante y acepta.
5. **70–85 s:** el panel muestra la recuperación y el estado de no viaje.
6. **85–90 s:** captura offline o fallback probado y límites explícitos.

## Métricas de demostración

Durante la demo se registran hechos operacionales, no resultados de impacto:

- cupos confirmados;
- sobrecupos: 0;
- dobles compromisos: 0;
- confirmaciones sin aceptación: 0;
- vacantes recuperadas;
- tiempo entre cancelación y reemplazo;
- errores de canal y reintentos;
- llegadas sincronizadas sin duplicados.

Las métricas de viajes evitados, inasistencia reducida o ahorro de tiempo pertenecen a un piloto con
medición propia y no se atribuyen a esta demo.

## Puertas y fallback

Antes de cerrar la implementación:

1. Un empleador o contratista confirma el problema y el flujo.
2. Un trabajador confirma el canal y la comprensión de “no viajes”.
3. El canal real funciona entre dos teléfonos.
4. Las pruebas T-02, T-03, T-04, T-05 y T-11 pasan.
5. Se distingue captura local de coordinación en vivo.
6. Cada afirmación del pitch tiene una prueba viva y evidencia registrada; si no la tiene, se retira del
   discurso actual o se traslada al roadmap.

Si fallan el acceso al contratista o el canal, se evalúa AgroRecovery como fallback según la ADR 0002.
No se presenta el MVP como piloto, integración oficial ni producto validado.

## Decisiones abiertas

- Arquitectura, stack y proveedor de canal.
- Implementación concreta de captura local y resolución de conflictos.
- Viabilidad y costo de SMS o llamada.
- Retención de datos y consentimiento para una prueba con usuarios reales.
- Contenido mínimo del segundo `country-pack`.
- Nombre comercial y disponibilidad de marca.

## Referencias

- [`../decisions/0002-seleccion-coordinacion-cuadrillas.md`](../decisions/0002-seleccion-coordinacion-cuadrillas.md)
- [`../knowledge/coordinacion-cuadrillas.md`](../knowledge/coordinacion-cuadrillas.md)
- [`../knowledge/offline-internacional.md`](../knowledge/offline-internacional.md)
- [`../guides/demo.md`](../guides/demo.md)
- [`../guides/pruebas-agentes.md`](../guides/pruebas-agentes.md)
