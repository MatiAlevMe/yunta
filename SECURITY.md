# SECURITY — seguridad y privacidad

## Alcance actual

Yunta es una base documental. No contiene aplicación, backend, base de datos ni dependencias
ejecutables. La superficie principal hoy es la filtración accidental de información en documentos,
issues, pull requests o historial de Git.

## Reportar un problema

Si encuentras una credencial, dato personal, enlace privado o vulnerabilidad:

1. **No abras un issue público ni copies el dato en un chat.**
2. Usa **GitHub Security Advisories** del repositorio: pestaña *Security* → *Report a vulnerability*.
3. Incluye ubicación, impacto y pasos mínimos para reproducir, sin pegar secretos completos.
4. Si el reporte privado no está habilitado, contacta al equipo por su canal privado y pide
   habilitarlo.

No se promete un plazo de respuesta que el equipo no haya acordado.

## Reglas de datos

- Solo datos públicos, sintéticos o autorizados.
- Nunca RUT, nombres de trabajadores, teléfonos, direcciones, audios, imágenes identificables ni
  información de clientes.
- Las entrevistas se guardan fuera de Git y se publican solo conclusiones agregadas.
- Las credenciales viven en un gestor de secretos o variables de entorno, nunca en el repositorio.
- Un archivo borrado sigue en el historial: ante una filtración, se rota la credencial y se evalúa la
  reescritura con backup y autorización.

## Límites del proyecto

- Los datos satelitales y meteorológicos son contexto, no confirmación de un incendio, plaga o daño.
- Una estimación de IA no reemplaza una inspección, una FAS oficial ni una decisión de autoridad.
- Los canales SMS, llamada y WhatsApp no garantizan entrega ni cobertura universal.
- No se declara afiliación o integración institucional sin convenio o documento verificable.

## Dependencias y despliegue

Cuando exista código, este documento deberá incorporar:

- versiones soportadas;
- análisis de dependencias;
- manejo de secretos en servidor;
- retención y borrado de datos;
- amenazas del canal de voz, archivos y enlaces;
- procedimiento de respuesta a incidentes.
