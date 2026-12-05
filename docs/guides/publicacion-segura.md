# Publicación segura de un repositorio o artefacto

> Puerta final antes de publicar un repositorio, una demo, un documento descargable o un release.
> No reemplaza [`CONTRIBUTING.md`](../../CONTRIBUTING.md) ni [`SECURITY.md`](../../SECURITY.md):
> estos explican cómo colaborar y cómo responder a un incidente; esta guía verifica qué se va a hacer
> público.

## Alcance

Aplicar cuando el cambio:

- crea o hace público un repositorio;
- agrega una demo o un artefacto descargable;
- incorpora código, datos, imágenes o documentación de terceros;
- cambia la visibilidad de un proyecto;
- publica una versión que otras personas usarán fuera del equipo.

No aplica a cada commit cotidiano. Aplica antes de una publicación y cuando cambia el alcance de lo
publicado.

## 1. Licencia y atribución

- [ ] La licencia del proyecto está presente y es la acordada.
- [ ] Cada componente de terceros tiene licencia compatible o una decisión registrada.
- [ ] Los avisos y atribuciones requeridos están incluidos.
- [ ] Los assets, fuentes, imágenes y datos tienen permiso de publicación.
- [ ] No se incorporó código con licencia incompatible sin revisión.
- [ ] La licencia del proyecto no se presenta como si cubriera material de terceros.

Si una licencia no está clara, no publicar ese componente. “Estaba en GitHub” no es una licencia.

## 2. Secretos y credenciales

- [ ] No hay `.env`, tokens, claves, contraseñas, certificados ni cadenas de conexión.
- [ ] Los ejemplos de configuración contienen solo nombres de variables.
- [ ] El árbol actual y el historial fueron revisados con un escáner de secretos.
- [ ] Los logs, capturas y artefactos de demo no exponen credenciales.
- [ ] Una credencial detectada se rota; borrar el archivo no la invalida.
- [ ] Los permisos de CI y servicios externos usan el mínimo necesario.

## 3. Datos personales y material privado

- [ ] No hay nombres completos, RUT, teléfonos, correos personales, direcciones ni contactos.
- [ ] No hay audios, fotos o videos de personas identificables sin consentimiento.
- [ ] No hay contratos, liquidaciones, formularios, datos bancarios ni información de clientes.
- [ ] No hay extractos crudos de entrevistas ni notas internas.
- [ ] Las capturas no muestran rutas locales, usuarios, correos, historiales ni bases de datos.
- [ ] Los metadatos de imágenes y documentos fueron revisados.
- [ ] Los datos de demo son sintéticos o públicos y están identificados.
- [ ] Las identidades de autoría que quedarán públicas fueron acordadas.

Ante una duda razonable, quitar el dato. Un repositorio público conserva el historial.

## 4. Afirmaciones y promesas

- [ ] El README distingue lo implementado de lo planificado.
- [ ] Las integraciones mencionadas existen y fueron probadas, o están marcadas como no disponibles.
- [ ] Las métricas tienen fuente y fecha; no se usan cifras de marketing como resultado propio.
- [ ] Las simulaciones y datos de demostración están etiquetados.
- [ ] No se afirma afiliación institucional sin convenio verificable.
- [ ] No se promete validación oficial, pago, empleo, diagnóstico, emergencia ni despacho.
- [ ] Los límites y el trabajo no realizado son visibles.

## 5. Dependencias y superficie técnica

- [ ] Las dependencias necesarias están declaradas y sus versiones son reproducibles.
- [ ] Se revisaron vulnerabilidades conocidas y avisos de licencia.
- [ ] No se publican archivos de almacenamiento local, dumps, bases de datos ni adjuntos privados.
- [ ] Los archivos subidos no quedan en un directorio público sin control de acceso.
- [ ] Las URLs públicas no permiten listar, adivinar o descargar evidencia ajena.
- [ ] Los servicios externos tienen límites, timeout y manejo de error.
- [ ] La configuración de producción no viaja en el repositorio.

## 6. Reproducibilidad

- [ ] Una persona externa entiende qué hace el proyecto y para quién.
- [ ] Las instrucciones de instalación y ejecución funcionan en una carpeta limpia.
- [ ] Los datos de demo necesarios están disponibles o se explican.
- [ ] Las variables de entorno requeridas están documentadas sin valores.
- [ ] El comando de prueba o verificación está indicado.
- [ ] Los resultados ejecutados se distinguen de los supuestos.
- [ ] Los enlaces relativos y las rutas públicas resuelven.

## 7. Revisión independiente

- [ ] Una persona distinta del autor revisó el diff y el alcance.
- [ ] La revisión incluyó licencia, privacidad, secretos y promesas públicas.
- [ ] Los bloqueos tienen responsable y no se publican como pendientes menores.
- [ ] La aprobación para publicar se registró en el momento, no se asumió por una conversación previa.
- [ ] Existe un canal privado para reportar un problema después de publicar.

## Registro de verificación

| Verificación | Resultado | Evidencia | Responsable |
|---|---|---|---|
| Licencia y avisos | Pendiente / OK / Bloqueado |  |  |
| Secretos e historial | Pendiente / OK / Bloqueado |  |  |
| Datos personales | Pendiente / OK / Bloqueado |  |  |
| Afirmaciones públicas | Pendiente / OK / Bloqueado |  |  |
| Dependencias y archivos | Pendiente / OK / Bloqueado |  |  |
| Reproducibilidad | Pendiente / OK / Bloqueado |  |  |
| Revisión independiente | Pendiente / OK / Bloqueado |  |  |

La publicación se detiene si algún control queda bloqueado. Un “OK” sin evidencia es un supuesto.
