# Procesamiento documental con revisión humana

> Alternativas de diseño para cualquier candidato que reciba planillas, formularios, fotos, PDFs o
> expedientes. No describe una implementación existente, no elige stack y no convierte a Yunta en un
> producto de digitalización. La decisión depende del flujo que se elija en `candidatos.md`.

## Cuándo aplica

Este patrón es relevante cuando la entrada es desordenada y la salida debe ser un expediente, una
orden, una ficha o una solicitud revisable:

- **AgroRecovery:** fotos, audio y antecedentes dispersos que deben terminar en un expediente de daño.
- **Mantención:** foto de una falla, manual, número de serie y cotización de repuesto.
- **Abastecimiento:** necesidad dictada o escrita que debe transformarse en una solicitud comparable.
- **Comercialización:** producción declarada por varios productores que debe normalizarse antes de
  ofrecer un lote.
- **Empleo estacional:** condiciones de una oferta u hojas de asistencia que deben revisarse sin
  exponer documentos personales.
- **Prevención y HarvestGuard:** evidencia de una acción, una orden o un plan que debe conservar
  fuente, fecha y estado.

No aplica como excusa para construir un backoffice genérico. Si el usuario de terreno no puede
completar la captura por su canal, el procesamiento posterior no rescata el flujo.

## Principios

1. **El original no se reescribe.** Conservar el archivo, texto, audio o foto original y separar los
   datos normalizados, los valores propuestos y los valores aprobados.
2. **La IA propone; una persona decide.** Ningún valor inferido se persiste como definitivo sin una
   regla explícita o una confirmación humana.
3. **Determinista primero.** Leer, normalizar, validar y agrupar con reglas antes de llamar a un
   modelo. La IA se reserva para ambigüedad semántica, nunca para inventar un dato faltante.
4. **Procedencia visible por campo.** Cada valor relevante debe poder explicar de dónde salió, con qué
   confianza y por qué se propuso.
5. **El bloqueo debe ser accionable.** Un motivo informativo no puede impedir el cierre; un motivo
   bloqueante debe indicar qué campo o decisión lo resuelve.
6. **No hay cascada silenciosa.** Un dato padre sin resolver no debe producir entidades hijas
   inventadas. El sistema debe detenerse y explicar la dependencia.
7. **La entrega también es parte del flujo.** Un expediente que no se puede descargar, enviar o revisar
   fuera del sistema no completa la acción.

## Recorrido mínimo

```text
Captura
  → lectura y normalización
  → propuesta por campo
  → validación de reglas
  → revisión humana
  → confirmación y persistencia
  → artefacto exportable
  → entrega, acuse o publicación versionada
```

### 1. Captura y original

- Guardar el original con identificador, fecha, canal y contexto mínimo.
- No transcribir audio o foto a un único campo sin conservar el original.
- Si el insumo contiene datos personales, aplicar consentimiento, acceso restringido y retención
  antes de procesarlo.

### 2. Normalización

- Detectar estructura, encabezados, unidades, fechas y catálogos.
- Marcar hojas, secciones o páginas de contexto que no corresponden a datos operativos.
- Permitir corregir una detección antes de procesar; registrar que la corrección fue humana.
- No aplanar un documento multinivel sin conservar la relación entre sus partes.

### 3. Propuesta por campo

Un contrato conceptual mínimo, independiente de la tecnología:

```text
campo:
  valor_original
  valor_normalizado
  valor_propuesto
  fuente
  confianza
  justificación
estado_de_revision
motivos
```

La confianza numérica es una señal, no una prueba. Un valor con confianza alta sigue necesitando
procedencia y una regla de aceptación. Si no hay fuente, el campo debe quedar vacío o pendiente; no se
completa por parecido.

### 4. Estados y motivos

Separar al menos:

| Estado | Significado |
|---|---|
| Capturado | Existe un original, todavía sin interpretar |
| Normalizado | Se reconocieron estructura y campos |
| Propuesto | Hay valores sugeridos y procedencia |
| Bloqueado | Falta un dato o una decisión indispensable |
| Revisado | Una persona confirmó el valor o dejó una omisión justificada |
| Persistido | Se creó o actualizó el registro destino |
| Entregado | Existe un artefacto o acuse verificable |

Los motivos deben dividirse en:

- **Bloqueantes:** impiden persistir hasta que se resuelva un campo concreto.
- **Informativos:** advierten baja confianza, dato faltante no esencial o diferencia de formato.
- **Técnicos:** describen un fallo reintentable y no se confunden con una decisión del usuario.

Un estado “confirmado” no puede convivir con un motivo bloqueante.

## Revisión guiada

Una tabla con cientos de filas no es una experiencia de revisión. La interfaz debe organizar el trabajo
por la siguiente decisión, no por el orden accidental del archivo.

### Orden sugerido

1. Contexto mínimo: cliente, proyecto, predio, activo o caso.
2. Entidad padre: expediente, permiso, orden o lote.
3. Valores que dependen del padre.
4. Valores independientes.
5. Resumen de omisiones y bloqueos.

### Acciones que deben distinguirse

| Acción | Efecto | Lo que no hace |
|---|---|---|
| Vincular candidato | Guarda una relación con un registro existente | No crea ni edita la entidad |
| Crear en la pantalla principal del registro | Abre el formulario con contexto y regreso al paso | No crea desde la pantalla de revisión |
| Corregir campo | Cambia solo el valor propuesto y revalida | No sobrescribe el original |
| Aceptar | Confirma que la fila fue revisada | No resuelve por sí sola una dependencia |
| Omitir un paso | Deja constancia con motivo | No borra evidencia |
| Rechazar | Excluye el dato del resultado | No elimina el original |

Reglas de interacción:

- Mostrar progreso por valores accionables, no solo por filas.
- Ofrecer “siguiente pendiente” con una razón visible.
- Mantener un enlace de regreso al paso después de crear una entidad.
- Exigir motivo al omitir.
- No permitir aceptación masiva cuando quedan bloqueos o valores ambiguos.
- Mostrar el efecto de cada acción: “esto vincula”, “esto crea”, “esto solo marca revisado”.

## Persistencia y reintentos

- Persistir en una transacción por unidad verificable.
- Hacer idempotente la reejecución: un reintento no debe duplicar expedientes, órdenes o vínculos.
- Un fallo parcial no debe presentarse como éxito; dejar la operación abierta y mostrar qué falta.
- Distinguir “no se pudo guardar” de “el dato no es válido”.
- Permitir deshacer solo lo que el sistema creó y mientras no exista una entrega externa irreversible.
- Registrar quién confirmó, cuándo y sobre qué versión del insumo.

## Artefacto y entrega

El resultado debe ser utilizable fuera de la pantalla:

- expediente o resumen en PDF;
- planilla con datos aprobados y control de lo omitido;
- orden, solicitud o cotización con identificador;
- mensaje preparado para un canal disponible.

Reglas:

1. Exportar solo valores revisados y una versión identificable.
2. Excluir del artefacto compartido trazas internas, confianza, notas privadas y datos no necesarios.
3. Mostrar fuente y fecha de cualquier dato externo.
4. Si se publica una vista para otra parte, guardar versión y huella del alcance.
5. Si el alcance cambia, ocultar o marcar obsoleta la versión anterior y exigir una nueva publicación.
6. Revocar acceso no elimina una copia ya descargada; decirlo con claridad.
7. Registrar la entrega o el acuse sin afirmar que un canal confirmó lectura cuando solo aceptó el
   envío.

## Pruebas mínimas

- [ ] Un documento típico se procesa sin IA y sin intervención manual para los campos inequívocos.
- [ ] Una corrección humana elimina el bloqueo correspondiente y no borra la evidencia original.
- [ ] Un valor sin fuente queda pendiente; no se rellena por inferencia.
- [ ] Un reintento no duplica entidades ni vínculos.
- [ ] Un cierre parcial explica exactamente qué falta.
- [ ] Una omisión sin motivo es rechazada.
- [ ] El export no contiene datos internos ni campos no aprobados.
- [ ] Un cambio posterior invalida la publicación anterior.
- [ ] Un usuario no puede ver ni descargar un expediente de otro ámbito.
- [ ] Todo el recorrido se ejecuta con datos sintéticos y sin datos personales.

## Antipatrones

- Llamar “adaptativo” a una heurística sin probar documentos distintos.
- Usar la confianza del modelo como aprobación automática.
- Ocultar valores por defecto cuando falta un dato.
- Mezclar errores técnicos con decisiones del negocio.
- Ofrecer “deshacer” después de una entrega externa como si fuera equivalente a borrar.
- Construir primero la mesa de revisión y dejar para después el canal de captura.
- Prometer que el artefacto reemplaza una validación oficial, una inspección o una firma.

## Relación con otros documentos

- [`candidatos.md`](candidatos.md): flujos y límites de las ocho direcciones.
- [`ejecucion-rural.md`](ejecucion-rural.md): niveles de ejecución y cierre con evidencia.
- [`offline-internacional.md`](offline-internacional.md): captura local, canales y procedencia.
- [`../guides/demo.md`](../guides/demo.md): cómo demostrar el recorrido sin simular éxito.
