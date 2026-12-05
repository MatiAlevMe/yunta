# Agentes confiables: alcance, costo, fuentes y evaluación

> Requisitos candidatos para cualquier agente de Yunta. Son alternativas de diseño, no una arquitectura
> aprobada ni una lista de capacidades existentes. El stack y los componentes se deciden solo después
> de elegir el flujo y registrar un ADR.

## Qué hace confiable a un agente

Un agente no es confiable por usar un modelo grande ni por responder con fluidez. Es confiable cuando:

1. declara qué puede hacer y qué no;
2. solo accede a los datos de su ámbito;
3. distingue hecho, inferencia, recomendación y acción ejecutada;
4. falla de forma visible y recuperable;
5. deja evidencia de qué ocurrió;
6. tiene un costo y una latencia observables;
7. puede evaluarse con casos reproducibles.

La confianza no se demuestra con una demo feliz, sino con los caminos de error.

## 1. Nivel de ejecución declarado

Antes de implementar, declarar el nivel del flujo según [`ejecucion-rural.md`](ejecucion-rural.md):

- informar;
- recomendar;
- preparar un artefacto;
- ejecutar con confirmación;
- autonomía restringida y reversible.

Reglas:

- La interfaz debe mostrar el nivel con lenguaje simple.
- “Preparado” no es “enviado”; “enviado” no es “entregado”; “entregado” no es “aceptado”.
- Una acción irreversible exige confirmación explícita.
- Ningún agente del MVP llama por su cuenta a emergencias, autoridades o terceros no consentidos.

## 2. Identidad, permisos y alcance

El aislamiento debe aplicarse en la capa de datos, no solo en la interfaz.

### Datos estructurados

- Usar identidad autenticada y un ámbito explícito: organización, proyecto, predio, caso o usuario.
- Resolver consultas sobre listas permitidas; no construir acceso dinámico desde nombres recibidos.
- Limitar operaciones a lectura cuando el caso no requiere escritura.
- Aplicar límites de filas, tiempo y costo.
- Rechazar por defecto una tabla, columna o relación no declarada.
- Registrar accesos denegados sin guardar el contenido sensible en el log.

### Documentos y recuperación

- Separar contenido público o global del contenido privado de cada ámbito.
- Al recuperar, combinar solo lo global más el ámbito activo; nunca mezclar dos ámbitos privados.
- Conservar identificador, título, fecha y enlace de la fuente usada.
- Si un documento no está disponible o está obsoleto, decirlo; no completar con memoria del modelo.

### Pruebas de aislamiento

- Un usuario de un ámbito no puede leer, inferir, exportar ni citar datos de otro.
- Una consulta manipulada no amplía el ámbito.
- Un identificador ajeno responde como inexistente, sin revelar que existe.
- Un archivo descargado conserva la misma autorización que su ficha de origen.

## 3. Modo, procedencia y honestidad

Toda respuesta o acción debe poder indicar:

| Señal | Pregunta que responde |
|---|---|
| Modo | ¿Se usó IA, regla, caché o dato sintético? |
| Modelo o motor | ¿Qué generó la propuesta? |
| Fuente | ¿De dónde salió el dato? |
| Fecha | ¿Cuándo se obtuvo o publicó? |
| Vigencia | ¿Está en vivo, cacheado, vencido o no disponible? |
| Nivel de ejecución | ¿Informó, recomendó, preparó o ejecutó? |
| Error o degradación | ¿Qué parte no se pudo completar? |

Reglas:

- Un fallback no se etiqueta como dato en vivo.
- Un modo de demostración se identifica de forma inequívoca.
- Una respuesta sin fuente suficiente debe ser “no se puede determinar”, no una invención.
- Un resultado cacheado muestra su antigüedad.
- Un cambio de modelo o proveedor no cambia silenciosamente la promesa del producto.

## 4. Costo, latencia y observabilidad

Cada operación que pueda llamar a un modelo o servicio externo debe tener un identificador y un
registro mínimo:

```text
operación
tipo de tarea
modo y modelo
inicio y duración
tokens de entrada y salida, si aplica
costo estimado
estado: ok, cache, limitado, error o deshabilitado
reintentos
referencia a la fuente o artefacto
```

Recomendaciones:

- Medir costo por operación y por sesión, no solo por mes.
- Cachear por una clave estable de entrada y registrar si hubo acierto.
- Fijar un presupuesto acumulado para tareas repetitivas.
- Permitir ampliarlo solo con autorización y motivo; la ampliación queda auditada.
- Aplicar límites por usuario y por operación para evitar bucles.
- Distinguir error reintentable de error definitivo.
- No registrar por defecto prompts completos, audios, documentos ni datos personales. Si se necesita
  depuración, redactar, restringir acceso y definir retención.
- Medir latencia desde la perspectiva del usuario, incluida la espera de una cola.

La telemetría debe servir para explicar una decisión y controlar el gasto, no para acumular datos.

## 5. Degradación y recuperación

Un servicio externo puede fallar. La operación principal no debería quedar inutilizable si existe un
camino alternativo razonable.

- Deshabilitar la IA no debe impedir capturar, guardar o consultar datos ya registrados.
- Si el modelo falla, ofrecer reglas, búsqueda simple o reintento posterior.
- Si el índice documental falla, conservar el documento y marcar la indexación pendiente.
- Si el canal de salida falla, dejar la acción preparada y mostrar que no fue entregada.
- Si se pierde conectividad, mantener el estado local según [`offline-internacional.md`](offline-internacional.md).
- Los reintentos deben ser idempotentes.
- La interfaz debe explicar qué se perdió, qué sigue disponible y qué puede hacer la persona.

Un fallback de menor calidad no es equivalente al camino principal. Debe informarse.

## 6. Fuentes externas y cambios

Para ayudas, normativa, clima, precios, ofertas o documentos públicos:

1. Mantener un registro de fuente: responsable, URL o identificador, jurisdicción, términos de uso,
   frecuencia y fecha de última revisión.
2. Guardar fecha de consulta y estado de vigencia.
3. Detectar cambios por hash, versión o identificador estable cuando sea posible.
4. Distinguir “nuevo”, “sin cambios”, “modificado” y “no disponible”.
5. Revisar antes de publicar un resumen o activar una alerta.
6. No scrapear de forma masiva ni redistribuir contenido sin revisar términos.
7. No presentar una fuente pública como validación oficial.
8. Si una fuente deja de responder, mostrar el error y la fecha del último dato válido.

Un cambio detectado no es una conclusión. Es una señal para revisión.

## 7. Alertas y seguimiento

Una alerta solo se justifica si termina en una acción identificable.

- Deduplicar por usuario, evento y registro relacionado.
- Definir vencimiento y limpieza.
- Incluir severidad, motivo y enlace a la acción.
- No repetir la misma alerta no leída en cada ejecución.
- Respetar consentimiento y bajas.
- No exponer ubicación, salud, documentos ni datos personales en el texto del aviso.
- Diferenciar notificación interna de mensaje externo.
- No afirmar entrega sin acuse del canal.

## 8. Evaluación mínima

La evaluación debe ejecutarse con datos sintéticos, públicos o autorizados.

| Área | Caso mínimo |
|---|---|
| Camino principal | Un caso completo termina en la acción declarada |
| Sin IA | El flujo indispensable sigue funcionando o se detiene con explicación |
| Proveedor caído | Error visible, reintento seguro y datos no corruptos |
| Presupuesto | Al agotarse, se aplica el fallback definido |
| Caché | Un acierto se identifica y no se presenta como dato nuevo |
| Aislamiento | Un ámbito no accede a otro por consulta, enlace o archivo |
| Inyección | Un documento no cambia las reglas del agente ni amplía permisos |
| Fuente modificada | El cambio se detecta y requiere revisión |
| Alerta duplicada | No se crea dos veces para el mismo evento |
| Reejecución | No duplica expedientes, cotizaciones, reservas u órdenes |
| Offline | Captura, cierre, reapertura, reconexión y conflicto |
| Canal real | SMS, llamada, WhatsApp o NFC se prueban según lo prometido |
| Programación | Una tarea periódica se encola y ejecuta de verdad, no solo se configura |
| Exportación | Solo salen campos aprobados y la versión correcta |

La evaluación debe guardar fecha, entorno, datos usados, resultado y límites. Una prueba no ejecutada
se registra como pendiente, nunca como aprobada.

## 9. Puerta de aceptación

Antes de presentar un agente como funcional:

- [ ] Usuario, problema y acción final están definidos.
- [ ] El nivel de ejecución es explícito.
- [ ] El ámbito de datos está probado con un caso adversarial.
- [ ] El modo real, cacheado, sintético y simulado se distingue.
- [ ] Existe un camino sin IA o una explicación honesta de por qué no.
- [ ] Costo y latencia son medibles.
- [ ] Los errores de proveedor y de red son recuperables.
- [ ] Las fuentes muestran fecha y vigencia.
- [ ] Las alertas no se duplican y tienen una acción asociada.
- [ ] La exportación o publicación excluye datos internos.
- [ ] La demo no afirma una integración ni una entrega no verificada.

## Antipatrones

- Agregar un chat como interfaz principal sin resolver el flujo.
- Usar un modelo para decidir permisos o completar identificadores faltantes.
- Presentar una heurística como diagnóstico validado.
- Medir solo el costo mensual y no el de cada operación.
- Guardar prompts completos con datos personales “por si acaso”.
- Alertar sin dueño, acción ni cierre.
- Considerar que una tarea programada funciona porque está declarada en configuración.
- Evaluar con el mismo caso que se usó para desarrollar y llamarlo validación.

## Relación con otros documentos

- [`ejecucion-rural.md`](ejecucion-rural.md): niveles de acción y límites de automatización.
- [`offline-internacional.md`](offline-internacional.md): canales, captura local y seguridad.
- [`procesamiento-documental.md`](procesamiento-documental.md): revisión humana y procedencia por campo.
- [`fireguard.md`](fireguard.md): lecciones de integración, caché y simulación silenciosa.
- [`../guides/demo.md`](../guides/demo.md): cómo mostrar el resultado sin sobreprometer.
