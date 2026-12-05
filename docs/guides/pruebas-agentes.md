# Pruebas de agentes y flujos con IA

> Guía para verificar un agente después de elegir el flujo. No define stack ni exige implementar todo
> antes del MVP. Su objetivo es evitar que una demo feliz o una configuración declarada se confundan
> con una capacidad probada.

## Principios

1. **Probar el camino real desde una sesión limpia.** Una respuesta preparada o un estado oculto no
   demuestra el flujo.
2. **Separar ejecutado de asumido.** Registrar fecha, entorno, datos, resultado y límites.
3. **Probar el fallo, no solo el éxito.** Proveedor caído, presupuesto agotado, fuente vieja, red
   intermitente y permisos insuficientes son parte del producto.
4. **Usar datos sintéticos o públicos.** Ninguna prueba con datos personales reales en la suite.
5. **No afirmar integración ni entrega sin acuse.** Un mensaje preparado no es un SMS entregado.

## Niveles de prueba

| Nivel | Qué comprueba | Cuándo usarlo |
|---|---|---|
| Reglas y normalización | Casos deterministas, validaciones, catálogos | Antes de conectar IA |
| Servicio | Contratos de una operación y errores esperados | Al implementar lógica |
| Integración | API, base de datos, archivos y permisos | Al conectar componentes |
| Extremo a extremo | Persona, canal y acción final | Antes de demo o piloto |
| Seguridad | Aislamiento, acceso a archivos, consultas e inyección | Antes de publicar |
| Resiliencia | Caídas, reintentos, caché y presupuesto | Antes de prometer disponibilidad |
| Accesibilidad y canal | Baja alfabetización, teclado, voz, SMS o NFC | Antes de validar con usuarios |

## Matriz mínima por flujo

### Camino principal

- [ ] Un caso completo termina en la acción declarada.
- [ ] La acción tiene un identificador o evidencia verificable.
- [ ] Se ejecuta dos veces desde cero sin depender de estado previo.
- [ ] Se mide duración total.
- [ ] Los datos de demo están identificados.

### Sin IA y con IA

- [ ] El flujo indispensable funciona sin modelo o se detiene con una explicación.
- [ ] El modo real, mock, caché y sintético se distingue en pantalla.
- [ ] Una respuesta sin fuente suficiente se rechaza en lugar de inventarse.
- [ ] Un cambio de modelo no altera silenciosamente el resultado prometido.

### Permisos y aislamiento

- [ ] Cada rol ve solo los datos de su ámbito.
- [ ] Un identificador de otro ámbito no revela contenido ni existencia.
- [ ] Una consulta estructurada no puede leer tablas o columnas no permitidas.
- [ ] Una búsqueda documental no mezcla dos ámbitos privados.
- [ ] Un archivo descargado conserva la autorización de su registro dueño.
- [ ] Un acceso denegado queda registrado sin copiar el contenido sensible.

### Proveedor, costo y caché

- [ ] Proveedor caído: error visible, sin corrupción y con reintento seguro.
- [ ] Límite de uso excedido: mensaje claro y camino alternativo.
- [ ] Presupuesto agotado: se aplica el fallback definido.
- [ ] Caché: un acierto se identifica y no se presenta como dato nuevo.
- [ ] Reintento: no duplica operaciones ni cobros.
- [ ] Costo y latencia quedan registrados para la operación.

### Fuentes y alertas

- [ ] Una fuente nueva, modificada, sin cambios o no disponible se distingue.
- [ ] Un cambio de fuente requiere revisión antes de publicar.
- [ ] Una alerta no se duplica para el mismo usuario, evento y registro.
- [ ] Una alerta vencida se limpia o deja de mostrarse.
- [ ] La alerta enlaza a una acción cerrable.
- [ ] No se afirma entrega externa sin acuse del canal.

### Documentos y artefactos

- [ ] Un documento con datos faltantes queda pendiente; no se completa por inferencia.
- [ ] Una corrección humana elimina el bloqueo correspondiente.
- [ ] Una omisión exige motivo.
- [ ] El cierre parcial explica qué falta.
- [ ] El export contiene solo campos aprobados.
- [ ] Una nueva versión invalida la publicación anterior.
- [ ] Revocar una vista no se presenta como borrado de copias descargadas.

### Offline y canales

- [ ] Captura en modo avión, cierre y reapertura sin pérdida.
- [ ] Reconexión con acuse y estado visible.
- [ ] Conflicto resuelto por una regla explícita.
- [ ] SMS o llamada real probados si se prometen.
- [ ] NFC probado en el dispositivo y navegador exactos, con fallback.
- [ ] Un enlace o QR de acceso externo expira, se revoca y no acredita identidad.

### Operación programada

- [ ] La tarea periódica se encola realmente.
- [ ] El worker la ejecuta y deja evidencia.
- [ ] Un fallo se registra y no se marca como completado.
- [ ] Un reintento no repite efectos externos.
- [ ] La zona horaria y el intervalo son los esperados.

## Inyección y contenido hostil

Cualquier documento, formulario o mensaje externo puede contener instrucciones maliciosas.

- [ ] El contenido del usuario no cambia reglas del sistema, permisos ni herramientas disponibles.
- [ ] Un enlace o archivo no puede ampliar el ámbito de datos.
- [ ] Los campos visibles se escapan al renderizar.
- [ ] Las URLs externas se validan antes de abrirse o descargarse.
- [ ] Un archivo con formato inesperado se rechaza de forma segura.
- [ ] Las herramientas disponibles tienen lista permitida y parámetros acotados.

## Registro de evidencia

| Prueba | Fecha | Entorno | Datos | Resultado | Límite observado |
|---|---|---|---|---|---|
| Camino principal |  |  | Sintéticos |  |  |
| Sin IA |  |  | Sintéticos |  |  |
| Aislamiento |  |  | Sintéticos |  |  |
| Proveedor caído |  |  | Sintéticos |  |  |
| Offline |  |  | Sintéticos |  |  |
| Canal real |  |  | Autorizados |  |  |

No llenar una fila con “OK” sin evidencia. Si una prueba depende de un dispositivo, credencial o
tercero no disponible, queda como pendiente manual con su alcance.

## Cuándo ejecutar

- **En cada cambio del flujo:** reglas, normalización y camino principal.
- **Antes de integrar:** permisos, aislamiento y contratos afectados.
- **Antes de una demo:** extremo a extremo, offline, fallback y datos.
- **Antes de publicar:** seguridad, licencia, secretos y artefactos.
- **Antes de un piloto:** accesibilidad, consentimiento, retención y canal real.

## Relación con otros documentos

- [`demo.md`](demo.md): guion y límites de una demo honesta.
- [`publicacion-segura.md`](publicacion-segura.md): verificación previa a publicar.
- [`../knowledge/agentes-confiables.md`](../knowledge/agentes-confiables.md): requisitos de alcance,
  costo, fuentes y evaluación.
- [`../knowledge/procesamiento-documental.md`](../knowledge/procesamiento-documental.md): pruebas de
  revisión, persistencia y exportación.
