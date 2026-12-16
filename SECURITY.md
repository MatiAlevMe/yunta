# SECURITY — seguridad y privacidad

## Alcance actual

Yunta contiene una aplicación de demostración con API FastAPI, web React, SQLite, Docker y despliegue
en Railway. La superficie incluye, además del repositorio y su historial:

- sesiones demo por cookie `HttpOnly`, usuarios y contraseñas sintéticas;
- API HTTP, webhooks firmados de WhatsApp y llamadas a proveedores externos;
- base SQLite y volumen persistente, archivos y enlaces compartidos con expiración;
- captura offline y sincronización idempotente de llegadas;
- agentes LLM con salida estructurada y fallo cerrado.

La autenticación es de demostración, no de producción. El alcance completo y sus límites están en
`docs/PROJECT_CONTEXT.md` y los ADR de `docs/decisions/`.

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

- Versiones soportadas: Python 3.14 y Node.js 22 o superior, según `README.md`.
- Las dependencias se instalan desde `requirements.txt` y `app/backend/requirements.txt`; no se
  versionan entornos virtuales ni `node_modules`.
- Los secretos viven en variables de entorno o en el panel del proveedor, nunca en Git ni en logs.
- La base SQLite se monta en un volumen persistente; la retención y el borrado de datos todavía no
  tienen política formal (B-006).
- Los canales de voz, archivos y enlaces compartidos requieren revisión de amenazas antes de producir.
- Ante un incidente: revocar la credencial, rotarla, revisar logs sin exponer datos y registrar el
  alcance. Una reescritura de historial exige backup y autorización explícita.
