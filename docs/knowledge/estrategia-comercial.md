# Estrategia comercial — hipótesis inicial

> **Hipótesis comercial no validada.** Este documento resume un borrador de trabajo aportado por el
> equipo el 2026-12-05. No modifica el [`ADR 0002`](../decisions/0002-seleccion-coordinacion-cuadrillas.md)
> ni la [`especificación del MVP`](../plans/2026-12-05-mvp-cuadrillas.md). No confirma clientes, pagos,
> precios, alianzas, canal, piloto ni resultados de impacto.

## Origen y estado

- **Fuente visual:** [`assets/canvas-estrategia-comercial-2026-12-05.png`](assets/canvas-estrategia-comercial-2026-12-05.png),
  PNG original de 3200 × 2560, incorporado sin modificar.
- **SHA-256:** `cd395f2f5738f9b4f119a678275882e32c0803538099e5eb302aa24a5013690f`.
- **Naturaleza:** borrador de estrategia comercial; el propio canvas advierte que todo es hipótesis
  hasta conversar con temporeros y empleadores.
- **Uso:** conservar las hipótesis para validación y evitar que se conviertan en promesas del pitch o
  del producto antes de tener evidencia.

La imagen es la fuente original. Este Markdown es la interpretación vigente cuando ambos difieran.

## Síntesis del canvas

### Segmentos

| Segmento | Hipótesis |
|---|---|
| **Pagador inicial** | Contratista agrícola formal con cuadrillas propias en Las Cabras. |
| **Uso gratuito** | Temporeros y jefes de cuadrilla. |
| **Expansión posterior** | Productores medianos, exportadoras y packings. |

No hay un contratista, productor ni pagador comprometido. “Las Cabras” es el territorio propuesto para
explorar, no una cobertura ni un piloto confirmado.

### Propuesta de valor

Hipótesis central: **si alguien cancela, otra persona compatible confirma el cupo con reglas visibles y
sin una cadena previa de llamadas**.

- **Para el contratista:** cuadrilla más completa, menos coordinación manual y una lista ordenada de
  personas confirmadas.
- **Para el trabajador:** pago, lugar y hora antes de viajar; estado claro del cupo; posibilidad de
  responder por un canal simple; uso gratuito.
- **Límite:** “sin que nadie tenga que llamar” es una aspiración. Fallas de canal, dudas y excepciones
  requieren soporte y un procedimiento de degradación.

### Canales y relación

- Venta directa mediante los fundadores.
- WhatsApp como canal implementado, con verificación live parcial y sin presentarlo como ventaja exclusiva.
- Referidos entre contratistas.
- OMIL y gremios como vías de contacto por explorar, no como socios.

La relación propuesta es de alta asistencia y en persona durante la temporada, con soporte humano y
reglas visibles de reserva y cancelación. La capacidad real de soporte y su costo no están medidos.

### Actividades y recursos

Actividades: sumar contratistas, confirmar y reemplazar cancelaciones, acompañar el primer uso y cuidar
datos y consentimiento.

Recursos: experiencia o vínculo con el agro, acceso a un contratista o productor, motor de reservas y
reemplazo, y confianza de trabajadores. Los corchetes del canvas sobre experiencia y acceso siguen sin
completarse con evidencia.

### Prospectos y terceros

| Tercero | Interpretación vigente |
|---|---|
| OMIL de Las Cabras | **Prospecto por contactar.** No es socio, aliado, cliente ni canal confirmado. |
| Contratistas inscritos en la Inspección del Trabajo | **Segmento a prospectar.** La inscripción no implica vinculación ni verificación por Yunta. |
| Asociaciones de agricultores | **Prospecto.** No hay relación, convenio ni respaldo. |
| Sindicatos de temporeros | **Prospecto.** No hay relación, representación ni respaldo. |
| WhatsApp, ElevenLabs y Croma | **Integraciones implementadas en el MVP.** WhatsApp y voz mantienen verificación live parcial (B-124); Croma tiene costo y revisión legal pendientes (B-148, B-107). |

Ninguna mención en el canvas autoriza a afirmar afiliación institucional, alianza, acceso a bases de
datos o canal de adquisición disponible.

### Costos e ingresos

Costos por explorar:

- mensajes, transcripción, voz, modelo y consultas;
- servidor y desarrollo;
- visitas de terreno, alta y soporte, probablemente el mayor;
- costo por cupo confirmado, todavía sin medición.

Fuentes de ingreso **no elegidas**:

- suscripción por temporada;
- cobro por cupo confirmado y asistido;
- piloto gratuito o con precio reducido y fecha de término;
- trabajador sin pago.

Los precios están vacíos en el canvas. No existe disposición de pago validada, costo unitario medido ni
modelo comercial aprobado. “Gratis para el trabajador” es una hipótesis de acceso, no una obligación
comercial permanente.

### Estrategia de entrada

1. **Exploración inicial:** el canvas propone conversar con tres temporeros y dos empleadores y avanzar
   solo si reconocen el problema con un caso reciente.
2. **Piloto:** hipótesis de un contratista y una faena; avanzar si mejora la cobertura frente a su
   método actual.
3. **Cobro:** pedir pago o compromiso escrito solo después de que el piloto demuestre valor y repetición.
4. **Expansión:** sumar contratistas de la misma zona antes de cruzar faenas.

El mínimo de validación vigente sigue siendo el del
[`HANDOFF`](../archive/seleccion-proyecto/HANDOFF.md): al menos una conversación por cada perfil
—empleador/contratista, trabajador y agricultor/referente INDAP— o una limitación registrada. Las metas
del canvas no sustituyen esa puerta.

## Correspondencia con el MVP

| Tema | Resolución |
|---|---|
| **Faenas** | La demo P0 mantiene **dos faenas superpuestas** para probar doble compromiso, cupos y recuperación. Un **piloto futuro con una faena** puede validar adopción, canal y reemplazo, pero no la coordinación multifaena. |
| **Canal y audio** | El canal de texto se probó entre dos teléfonos. WhatsApp y voz siguen con verificación live parcial (B-124); audio, transcripción y síntesis mantienen pendientes de privacidad, retención y costo. |
| **Salida operativa** | “Nómina ordenada” se interpreta como **lista de confirmados**. La salida opcional es un CSV genérico con faena, horario y estado de aceptación; no es nómina, contrato, pago ni archivo compatible con un ERP. |
| **OMIL y gremios** | Prospectos para conversar. No son socios, no aportan trabajadores y no validan el producto. |
| **Promesa** | El valor a demostrar es consistencia de cupos y recuperación trazable, no eliminar toda llamada ni garantizar cobertura. |
| **Piloto y demo** | El piloto de una faena es posterior a la demo y no reemplaza las pruebas de dos faenas. No existe piloto agendado. |

## Métricas separadas

La demo solo puede registrar hechos del recorrido:

- cupos confirmados y disponibles;
- sobrecupos y dobles compromisos;
- confirmaciones sin aceptación;
- vacantes recuperadas y tiempo de reemplazo;
- errores de canal y reintentos;
- llegadas sincronizadas sin duplicados.

Un piloto futuro requiere línea base del método actual y medición propia de cupos pedidos, cubiertos y
asistidos, personas que no llegan, viajes sin cupo, tiempo administrativo, adopción, costo por cupo y
repetición del contratista. Ninguna de esas cifras se atribuye hoy al producto.

## Hipótesis por validar

| ID | Hipótesis | Evidencia necesaria |
|---|---|---|
| H-01 | El contratista reconoce cancelaciones y dobles compromisos como un problema operativo frecuente. | Caso reciente concreto y consecuencia medible. |
| H-02 | Un contratista con base propia pagaría por reducir coordinación manual. | Disposición de pago o compromiso explícito, no elogio a la idea. |
| H-03 | El trabajador adopta un canal de texto sin instalar una aplicación. | Prueba real de comprensión, respuesta y fallback. |
| H-04 | Una faena permite un primer piloto útil. | Cobertura y reemplazo comparados con el método actual. |
| H-05 | La venta directa y los referidos son suficientes para el primer acceso. | Contactos realizados y conversiones, sin contar prospectos como clientes. |
| H-06 | El trabajador puede usar el servicio sin pagar. | Modelo de costos y disposición del pagador. |
| H-07 | Audio mejora la adopción después de validar texto. | Diferencia de comprensión y finalización, costo y tratamiento de datos admisibles. |

El seguimiento vive en [`BACKLOG.md`](../../BACKLOG.md), ítems B-011 y B-105. La evaluación bidireccional
de confianza y sus riesgos se tratan aparte en
[`coordinacion-cuadrillas.md`](coordinacion-cuadrillas.md#evaluación-bidireccional-diferida).

## Lanzamiento y redes

Redes sociales, contenidos y campaña pertenecen a un trabajo posterior al MVP. La secuencia es producto,
demo, pitch y despliegue; recién después se define audiencia, canales, calendario y responsable de
lanzamiento.

Álvaro está explorando redes como insumo, no como aprobación de campaña. No se crean cuentas, no se publica
marca ni se promete empleo sin autorización, identidad visual y revisión de los límites del producto.

## Croma y evidencia legal

Croma es un candidato para buscar y citar evidencia legal; no es un certificador, no reemplaza asesoría
jurídica y no decide cupos, contratación ni habilitación. Antes de integrarlo hay que definir casos de uso,
cobertura, términos, costo, privacidad, fuente primaria y fecha.

La evaluación de Croma corre en paralelo y no bloquea el P0. Cualquier afirmación legal en demo o pitch
debe mostrar alcance y fecha, y pasar revisión humana.

## Límites para el pitch

No usar este canvas para afirmar:

- que existe un piloto, cliente, pago, alianza o cobertura territorial;
- precios, ahorro, viajes evitados o jornadas adicionales;
- funciones ausentes en competidores o superioridad no auditada;
- certificación o verificación de contratistas por Croma;
- compatibilidad con Mi DT, MiEst, Agrak, Agroprime, nómina o ERP;
- que audio, WhatsApp o cualquier proveedor estén plenamente verificados en producción.

Las afirmaciones sobre competencia se limitan a lo declarado por cada producto y registrado con fuente
y fecha en [`competencia.md`](competencia.md). Las cifras de mercado o territorio siguen sujetas a las
fuentes primarias pendientes.

La síntesis de confianza, verificación, formalización y la comparativa desde el temporero viven en
[`mentoria-joaquin-lavin-2026-12-05.md`](mentoria-joaquin-lavin-2026-12-05.md). Son hipótesis de producto,
no nuevas promesas comerciales.
