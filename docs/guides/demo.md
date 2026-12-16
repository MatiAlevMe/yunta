# Guía de demo verificable

> Criterios para una demo de hackathon que no confunda una promesa, un mock o un dato cacheado con una
> acción real. Se completa cuando exista un flujo elegido.

## Regla principal

**Una acción de punta a punta vale más que cinco pantallas conectadas.** La demo debe mostrar:

1. una persona con un problema concreto;
2. un canal que ya usa;
3. una acción final con efecto verificable;
4. lo que ocurre al perder conectividad;
5. una fuente de datos con fecha y límites.

## Trazabilidad y congelamiento

Cada afirmación del pitch debe apuntar a una acción ejecutada, una prueba registrada y una evidencia
observable. Una función que solo aparece en una lámina no se presenta como producto actual.

- Mantener una matriz `afirmación → prueba → evidencia → responsable → límite`.
- Si una prueba no se ejecutó, retirar la afirmación o trasladarla al roadmap.
- Distinguir “funciona en vivo” de “demuestra impacto”: lo primero prueba el flujo; lo segundo exige medición.
- Reiniciar el escenario de demo de forma determinista y proteger cualquier operación destructiva.
- No usar un contador, una simulación o una base sintética para afirmar ahorro, viajes evitados o adopción.
- Separar visualmente funciones futuras, ficticias o no implementadas; no mostrar sellos, documentos ni
  verificaciones con apariencia válida.
- Ensayar al menos dos veces desde estados distintos y conservar una grabación de respaldo.

## Antes de implementar

- [ ] El flujo cabe en 3–5 pasos y se explica en una frase.
- [ ] Existe un usuario real o un caso claramente sintético.
- [ ] La acción final no depende de una integración oficial inexistente.
- [ ] El canal principal tiene un fallback sin datos móviles.
- [ ] Los datos sensibles están fuera de la demo pública.
- [ ] Hay un plan B si falla internet, una API o un proveedor.

## Ejemplos prácticos con NFC

Un tag físico puede bajar la carga cognitiva y hacer visible el flujo:

1. **Parcela:** tocar el tag abre un reporte con el predio ya seleccionado.
2. **Bomba o generador:** abre manual, bitácora y solicitud de repuesto.
3. **Bus o punto de encuentro:** confirma llegada/salida o presencia.
4. **Punto de riesgo:** abre una orden de mitigación con ubicación y foto.

El tag **no envía datos por sí solo**. Si se usa en la demo, mostrar que la app conserva la captura
offline y sincroniza después; además, mantener un botón de respaldo para quien no tenga NFC.

## Estructura del guion

| Minuto | Qué se muestra | Evidencia |
|---:|---|---|
| 0:00 | Persona, problema y costo | Cita o caso autorizado |
| 0:20 | Acción por voz/audio/foto | Entrada real, no video pregrabado |
| 0:50 | Agente procesa y muestra fuentes | Traza, fecha y estado |
| 1:20 | Acción final | Confirmación, orden, expediente o mensaje |
| 1:50 | Offline y reconexión | Modo avión y estado pendiente |
| 2:20 | Límites y siguiente paso | Qué no hace y qué falta |

## Comandos de la demo actual (backend H4)

El escenario sintético vive en `app/backend/yunta/demo/`. Solo opera con `DEMO_MODE=true`, una base
llamada `demo.sqlite` y confirmación explícita; no existe ruta HTTP de reinicio.

```bash
cd app/backend
python -m yunta.demo --db data/demo.sqlite reset --yes
python -m yunta.demo --db data/demo.sqlite inspect
python -m yunta.demo --db data/demo.sqlite smoke
```

`reset` reemplaza los datos por 9 trabajadores (W01–W09) y dos faenas (A/B) con una época nueva.
`smoke` sale con código 0 si las invariantes se cumplen y con 1 si detecta sobrecupo, doble compromiso,
confirmación sin recibo, transporte excedido o llegada duplicada.

## Login demo y roles (ADR 0006)

La web ya no pide códigos de acceso. Se entra con usuario y contraseña; la sesión vive en una cookie
`HttpOnly` y se puede revocar desde el backend.

| Usuario | Rol | Actor | Uso recomendado |
|---|---|---|---|
| `contratista` | `CONTRACTOR` | `C01` | Panel, convocatoria, cancelación y recuperación |
| `trabajador` | `WORKER` | `W03` | Aceptar, rechazar o cancelar en Faena A (PODA) |
| `trabajador2` | `WORKER` | `W01` | Reemplazo y recuperación en Faena A |
| `trabajador3` | `WORKER` | `W02` | Completar el tercer cupo de Faena A antes de la recuperación |
| `trabajador4` | `WORKER` | `W04` | Entrar en lista de espera y aceptar la vacante recuperada |
| `revisor` | `REVIEWER` | `R01` | Lectura del panel y auditoría, sin mutaciones |

Las contraseñas se cargan en `DEMO_PASSWORD_CONTRATISTA`, `DEMO_PASSWORD_TRABAJADOR`,
`DEMO_PASSWORD_TRABAJADOR2`, `DEMO_PASSWORD_TRABAJADOR3`, `DEMO_PASSWORD_TRABAJADOR4` y
`DEMO_PASSWORD_REVISOR`. Nunca se commitean ni se muestran en logs HTTP.
En local, `reset` genera las que falten y las imprime una vez.

**Límite de intentos (B-127):** tras 5 fallos para el mismo usuario desde la misma IP (300 s por
defecto), `POST /api/auth/login` responde `429 RATE_LIMITED` con `Retry-After` y la web muestra el
mensaje. Es una mitigación en memoria por proceso; no es un control distribuido. Detrás de Railway,
`TRUST_PROXY_HEADERS=true` hace que el límite use la IP real del encabezado `X-Forwarded-For`.

**Recorrido con dos roles:** una cookie por origen se comparte entre pestañas. Usa la ventana normal para
`contratista` y una ventana incógnita para `trabajador`/`trabajador2`/`trabajador3`/`trabajador4`. Así cada
perfil conserva su propia sesión y el contratista puede refrescar el panel mientras el trabajador acepta.
`revisor` puede abrirse en una tercera ventana o después de cerrar sesión.

**Recuperación demostrable:** con Faena A (3 cupos), confirma W03, W01 y W02; ofrece a W04 y acepta con
lista de espera (`EN_ESPERA`). Cancela W02 desde contratista, pulsa «Reintentar recuperación» y W04 recibe
la oferta. W04 inicia sesión y acepta la vacante. La vista del trabajador tiene «Actualizar estado» para
ver una oferta nueva sin recargar el navegador.

**Automatización:** `cd app/web && npm run e2e:demo` recorre todos esos pasos con Playwright; requiere
la base recién reiniciada, la build HTTP servida y los `DEMO_PASSWORD_*` en el entorno. Ver
[`app/web/README.md`](../../app/web/README.md#e2e-por-la-ui-npm-run-e2edemo).

La sesión no es autenticación de producción: no hay registro, recuperación de contraseña, MFA ni
verificación de identidad. Si la URL y las credenciales se publican, rótalas antes del pitch.

## Demo desplegada

La demo pública vive en `https://yunta-production.up.railway.app/` y despliega la rama `develop`.

Verificado el 2026-12-13: `/`, `/api/salud` y `/api/ready` responden `200`; la base aplica 13 migraciones;
`auth_demo` informa `OK`; el optimizador y What-If están activos en modo lectura; WhatsApp y voz se
informan como `LIVE_UNVERIFIED`.

Límites que hay que declarar al usarla:

- `auth_demo: OK` solo confirma que hay al menos una contraseña demo cargada; no prueba que estén las seis.
- Los datos son sintéticos; WhatsApp y voz no están verificados en ese entorno.
- El reinicio de la base es solo por CLI (`PYTHONPATH=app/backend python -m yunta.demo --db /data/demo.sqlite reset --yes`)
  y exige autorización; no existe ruta HTTP de reset.
- `/api/salud` no expone el directorio de la base: el montaje de `/data` se revisa en el panel de Railway.

## Pruebas obligatorias

### Flujo principal

- [ ] Ejecutar desde una sesión limpia.
- [ ] Verificar que la acción final ocurrió, no solo que se mostró un mensaje.
- [ ] Repetir al menos dos veces para detectar dependencia de estado oculto.
- [ ] Medir duración total.

### Offline

- [ ] Activar modo avión antes de capturar.
- [ ] Guardar audio, foto, texto y ubicación.
- [ ] Mostrar el estado pendiente.
- [ ] Cerrar y reabrir la aplicación sin perder la captura.
- [ ] Recuperar conexión y confirmar acuse.
- [ ] Provocar un error de red y comprobar reintento.
- [ ] Probar SMS o llamada real si se promete ese canal.
- [ ] Si se usa NFC, probar el teléfono exacto, modo avión, tag desconocido y fallback manual.
- [ ] Si se avisa a vecinos o contactos, comprobar consentimiento previo y registro de entrega.

### Datos

- [ ] Cada dato externo muestra fuente y fecha.
- [ ] Un fallback no se etiqueta como “en vivo”.
- [ ] Los datos sintéticos se identifican como tales.
- [ ] Ninguna captura muestra RUT, teléfonos, nombres ni direcciones reales.
- [ ] La demo funciona con la caché preparada y sin ella.

## Frases que no se deben usar

- “En tiempo real” si solo se consultó al cargar.
- “Integrado con INDAP/CONAF/BNE” si no existe convenio o acceso.
- “La IA detecta” cuando solo se muestra una probabilidad o una heurística.
- “Funciona offline” si la acción final requiere internet y no se dice.
- “Despacho automático” si solo se prepara un mensaje o una orden interna.
- “NFC funciona sin batería” o “NFC envía solo”: el teléfono y la app hacen el trabajo.
- “Ahorra X horas” sin una medición propia.
- “Enviamos el SMS” si solo se simuló el envío.

## Rúbrica del track

La definición completa y las preguntas orientadoras viven en
[`../knowledge/track-4.md`](../knowledge/track-4.md#rúbrica-de-evaluación).
Esta tabla traduce esa rúbrica a evidencia observable en la demo.

| Criterio | Peso | Qué debe verse |
|---|---:|---|
| Impacto | 35% | Usuario, dolor y consecuencia real |
| Creatividad | 25% | Solución distinta de un portal, chat o dashboard |
| Funcionalidad | 25% | Flujo completo y repetible |
| Complejidad técnica | 15% | Offline, voz, sincronización o integración reales |

## Evidencia para entregar

- README reproducible.
- URL o instrucciones de ejecución.
- Video corto de respaldo.
- Datos de demo sintéticos.
- Registro de pruebas ejecutadas.
- Capturas sin información personal.
- Lista de límites y trabajo no realizado.

## Plan de contingencia

| Falla | Respuesta |
|---|---|
| Internet | Cambiar a datos cacheados y captura offline |
| API externa | Mostrar error honesto y usar fixture marcado |
| Voz | Usar texto o audio pregrabado identificado como respaldo |
| SMS/llamada | Mostrar el mensaje preparado, sin afirmar entrega |
| Base de datos | Mantener una semilla local reproducible |
| Proyector | Llevar capturas y video de la corrida verificada |

La demo debe seguir siendo comprensible cuando algo falla. La honestidad también puntúa.
