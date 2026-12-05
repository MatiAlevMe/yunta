# Offline e internacionalización por diseño

> Requisitos transversales para cualquier candidato. No describen una implementación existente.

## Los dos escenarios de “offline”

“Sin internet” no es una sola condición. Yunta debe declarar cuál resuelve y probar cada una.

| Nivel | Condición | Respuesta esperada |
|---|---|---|
| L0 | Sin ninguna señal | Captura local en dispositivo, almacenamiento persistente, outbox visible |
| L1 | Sin datos móviles, con cobertura telefónica | SMS con menú o llamada; confirmación y código de operación |
| L2 | Datos intermitentes o caros | Operación mínima, compresión, reintentos y caché |
| L3 | Conectado | Voz, foto, WhatsApp, sincronización y datos en vivo |

WhatsApp es útil, pero **no cumple L1** porque requiere datos. Una llamada o SMS puede funcionar sin
internet, aunque depende de cobertura y del proveedor.

## Contrato de captura local

- Generar un identificador local único por operación.
- Guardar audio, foto, texto, coordenadas, precisión, fecha y versión de la aplicación.
- Mostrar `pendiente`, `enviando`, `recibido` o `error`.
- No borrar el original hasta recibir acuse.
- Reintentar de forma idempotente.
- Resolver conflictos con reglas explícitas; no sobrescribir silenciosamente.
- Permitir exportar o transferir por canal alternativo si la red no vuelve.

## Canales

| Canal | Fortaleza | Límite |
|---|---|---|
| Voz en app | Natural, inclusivo | Requiere modelo y micrófono; puede fallar sin red |
| WhatsApp | Familiar, audio/foto | Requiere datos y aceptación de Meta |
| SMS | Sin datos móviles | Texto corto, costo, entrega no siempre confirmada |
| Llamada/IVR | Accesible para baja alfabetización | Costo, latencia y diseño de menús |
| Radio | Práctico en faena | Requiere gateway y no es privado por defecto |
| NFC | Convierte un objeto físico en una acción | No transmite a la nube ni reemplaza conectividad |
| Enlace web o QR | Abre una acción puntual sin instalar una app | Requiere red y un token bien acotado; no prueba identidad |
| Formulario mínimo | Respaldo y accesibilidad | No debe ser la única vía |

NFC puede abrir un reporte, una ficha de activo o un punto de encuentro. Su disponibilidad depende del
teléfono y navegador, y el tag no debe contener secretos. Ver [`nfc-campo.md`](nfc-campo.md).

### Enlaces o tokens de propósito acotado

Un enlace con token puede permitir que una persona externa confirme una reserva, reciba instrucciones
o entregue evidencia sin crear una cuenta. Reduce fricción, pero no reemplaza autenticación fuerte.

- Usar un token aleatorio, no un identificador predecible.
- Acotarlo a un recurso y una acción concretos.
- Definir expiración, revocación y un solo uso cuando corresponda.
- Validar permisos en el servidor en cada solicitud.
- No incluir nombres, RUT, ubicación exacta ni secretos en la URL.
- Aplicar límite de intentos y registrar accesos denegados.
- Permitir reenviar o recuperar el acceso por un canal alternativo.
- Explicar que el enlace no acredita identidad, presencia ni consentimiento.
- Si se pierde o se comparte, poder revocarlo y emitir uno nuevo.

Un token es una comodidad de acceso. No es una firma, una credencial oficial ni una prueba de que la
persona correcta realizó la acción.

## Accesibilidad e inclusión

- Instrucciones de una frase y una acción por pantalla.
- Números grandes, alto contraste y navegación por teclas.
- Confirmación explícita antes de una acción irreversible.
- Repetición y corrección de voz sin castigo.
- No usar jerga técnica ni pedir cuentas o contraseñas si no son necesarias.
- Diseñar para personas mayores, baja alfabetización digital y dispositivos modestos.
- Preservar privacidad: no grabar ni compartir audio sin consentimiento.

## Núcleo internacional

El dominio no debe depender de RUT, regiones de Chile, INDAP o formatos locales.

### `country-pack` mínimo

| Elemento | Ejemplo |
|---|---|
| Idioma y variante | `es-CL`, `es-419`, `en` |
| Moneda y formato | CLP, separadores, decimales |
| Zona horaria | `America/Santiago` |
| Identificador de persona/empresa | RUT u otro, validado por adaptador |
| Teléfonos y canales | Códigos, SMS, WhatsApp, IVR |
| Fuentes oficiales | Ayudas, normativa, clima, incendios |
| Glosario | Nombres locales de trámites y roles |
| Reglas de negocio | Requisitos y límites por jurisdicción |

### Reglas

1. El dominio usa tipos genéricos; el país se resuelve por configuración.
2. Las fuentes se declaran con jurisdicción y vigencia.
3. Las traducciones no cambian la lógica ni las obligaciones.
4. Un país no implementa una integración que no exista; se marca como no disponible.
5. La demo principal puede ser chilena, pero debe existir una prueba con un segundo `country-pack`
   ficticio o de laboratorio.

## Seguridad y datos

- Credenciales solo en servidor o gestor de secretos.
- Cifrado en tránsito y control de acceso a archivos.
- Consentimiento para audio, foto y ubicación.
- Retención y borrado definidos antes de capturar datos reales.
- Minimización: no pedir RUT, dirección o ingresos si no son necesarios.
- Registro de auditoría para accesos y cambios.

## Pruebas mínimas de aceptación

- [ ] Capturar en modo avión y ver el estado pendiente.
- [ ] Recuperar conexión y verificar acuse, orden y datos.
- [ ] Provocar un conflicto y comprobar la regla de resolución.
- [ ] Enviar un SMS o llamada real, no una simulación.
- [ ] Ejecutar el flujo con un segundo `country-pack`.
- [ ] Medir cuánto tarda una persona mayor en completar la tarea.
- [ ] Verificar que ningún dato real quedó en Git o en capturas.
