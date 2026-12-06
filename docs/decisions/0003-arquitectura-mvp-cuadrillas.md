# ADR 0003 — Arquitectura, stack y despliegue del MVP de cuadrillas

- **Fecha:** 2026-12-06
- **Estado:** Aceptada el 2026-12-06 por el líder técnico propuesto (Matías)
- **Decisores:** Equipo Track 4; Product Owner propuesto (Tomás) y líder técnico propuesto (Matías)
- **Dirección de producto:** [`ADR 0002`](0002-seleccion-coordinacion-cuadrillas.md) y
  [especificación del MVP](../plans/2026-12-05-mvp-cuadrillas.md)

La aprobación habilita crear `app/`. Instalar dependencias y crear cuentas en proveedores sigue
requiriendo autorización en el momento (AGENTS.md §7). Las decisiones se identifican como D1–D23 para mantener
la trazabilidad con la sesión de planificación del 2026-12-05.

## Contexto

El ADR 0002 eligió la coordinación de cupos y la especificación congeló el P0: dos faenas, trabajadores
sintéticos, canal real de texto, aceptación explícita, recuperación de una cancelación, panel y captura
offline de llegada. Faltaba decidir lenguaje, persistencia, canal, sincronización, reinicio y despliegue
(B-004).

Hechos que condicionan la decisión:

- `develop` ya contiene un módulo de voz en Python/FastAPI (`voice/`, `tests/test_voice.py`,
  `requirements.txt`) integrado sin ADR. Expone `/api/voice/*` sin autenticación y, por defecto, guarda
  los audios sintetizados en `static/audio/` (ignorado por Git).
- En la máquina de desarrollo hay Python 3.14.6 con SQLite 3.50.4 y Node v24.19.0.
- El entregable final debe tener hosting gratuito.
- Quedan más de 8 horas de trabajo; la implementación la hacen agentes con verificación humana.

## Alternativas consideradas

| Tema | Opciones | Elegida |
|---|---|---|
| Lenguaje del backend | TypeScript sobre Node 24 con Fastify; Python con FastAPI | Python + FastAPI |
| Frontend | React + Vite + TS servido por el backend; Jinja + HTMX | React + Vite + TS |
| Persistencia | SQLite con `sqlite3` estándar y SQL explícito; SQLModel/SQLAlchemy; Postgres administrado | `sqlite3` + SQL |
| Canal | WhatsApp Cloud API; SMS (Twilio o Android como pasarela); Telegram | WhatsApp Cloud API |
| Offline | PWA con service worker e IndexedDB; app nativa | PWA |
| Hosting | Railway; Fly.io; Render; Google Cloud e2-micro; AWS; solo local + túnel | Railway con respaldo Fly.io |
| Voz | Fuera de la demo; extra opcional con interruptor; requisito del P0 | Extra opcional |

El equipo eligió Python sobre TypeScript para usar un solo lenguaje de backend con el módulo de voz
existente. TypeScript conserva una ventaja: el frontend y el backend comparten tipos. Con Python, el
contrato entre ambos se fija con esquemas Pydantic expuestos como OpenAPI.

## Decisión

### Reglas de cupos (sin cambios respecto de la sesión del 2026-12-05)

- **D1 · La oferta no reserva cupo.** La convocatoria se envía a todos los compatibles; el cupo lo gana
  quien acepta primero, en una transacción atómica. Quien acepta sin cupo pasa a `EN_ESPERA` y recibe
  “no viajes”. En la recuperación hay una sola oferta activa por vacante.
- **D2 · Lista de espera por orden de respuesta.** Primero quienes dijeron SÍ sin cupo, por hora de
  recepción en el servidor; luego los compatibles sin respuesta; los empates se resuelven por
  identificador. No se usan historial, idioma ni atributos protegidos.
- **D3 · Expiración con doble límite por faena.** La oferta vence al cumplirse el primero de dos plazos:
  `X` minutos desde el envío o `Y` minutos antes del inicio. Valores de demo: `X = 3` y `Y = 30`,
  rotulados como de demo; los valores operativos quedan pendientes de validación. Expirar no saca a la
  persona de la lista de espera.
- **D4 · La cancelación libera el cupo al confirmarse.** El trabajador responde `CANCELAR` y luego
  `SI CANCELO`; el contratista cancela desde el panel con motivo obligatorio. El reemplazo es automático,
  con una sola oferta.
- **D4b · Salvaguarda.** Pasado el límite `Y` se libera el cupo, pero no hay oferta automática; se
  avisa al contratista.
- **D5 · Llegada.** La registra el encargado en el punto de encuentro desde `/terreno`. NFC queda fuera.
- **D18 · Estado `BLOQUEADA`.** Se agrega con motivo `DOBLE_COMPROMISO`, permitido porque FR-06 fija
  estados “como mínimo”.

### Canal

- **D6 · WhatsApp Cloud API** es el primer canal y se prueba en T2 con el número de prueba de Meta.
  El trabajador escribe primero para abrir la ventana de atención de 24 horas.
- **D7 · Sin datos móviles:** SMS y llamada se declaran **no disponibles**. El adaptador admite agregar
  canales.
- **D17 · Trabajadores reales y simulados, rotulados.** Hasta 5 teléfonos del equipo (T01–T05) actúan
  como trabajadores reales; los demás usan el adaptador simulado con el rótulo visible “canal simulado”
  en el panel y el historial. El equipo prevé verificar los 5.
- **D19 · Respuestas con código de faena** (“SI A”, “SI B”) y botones de respuesta si T2 confirma que
  funcionan.

### Stack

- **D8 (modificada) · Backend en Python 3.14 + FastAPI**, servido con Uvicorn en un solo proceso.
  Reemplaza la elección previa de TypeScript sobre Node 24.
- **D9 (modificada) · Frontend React + Vite + TypeScript + Tailwind + shadcn/ui.** Se compila como
  archivos estáticos que FastAPI sirve en el mismo origen. Node se usa solo para compilar. El panel se
  actualiza por consulta periódica cada 2–3 s. El contrato se fija con esquemas Pydantic y OpenAPI.
- **D10 (modificada) · SQLite con el módulo `sqlite3` de la biblioteca estándar y SQL explícito**, sin
  ORM. Las transacciones se abren con `BEGIN IMMEDIATE` sobre una conexión con `isolation_level=None`,
  una conexión por petición y un tiempo de espera ante bloqueo (`busy_timeout`). Las invariantes se
  defienden dos veces, en el servicio y en la base:

| Invariante | Defensa en la base |
|---|---|
| I1 confirmados ≤ cupos | trigger que aborta |
| I2 sin doble compromiso | trigger que aborta ante una confirmación superpuesta |
| I3 confirmación solo con aceptación | trigger: `CONFIRMADA` exige una oferta `ACEPTADA` |
| I4 una oferta activa por vacante | índice único parcial |
| I5 cupos ≥ confirmados | trigger en faenas |
| I6 evento externo una sola vez | `UNIQUE(provider, provider_event_id)` |
| I7 llegada una sola vez | `UNIQUE(local_id)` |

- **D11 · Offline del encargado como PWA:** service worker, IndexedDB, identificador local,
  sincronización explícita y conflictos visibles. No se usa Background Sync.
- **D20 (modificada) · Estructura:** `app/backend/` (paquete Python) y `app/web/` (React). `voice/` y
  `tests/test_voice.py` permanecen donde están y no se modifican sin acuerdo de su autor. El backend
  declara sus propias dependencias fijadas en `app/backend/`.
- **D21 · Country-pack de laboratorio `lab`:** `en-US`, moneda ISO 4217 `XTS` (reservada para
  pruebas) y zona `Pacific/Auckland`, además del pack `cl`.

### Voz

- **D23 (nueva) · Voz como extra opcional detrás de un interruptor.** `VOICE_ENABLED` está apagado por
  defecto y la demo no depende de él. Solo se activa si, en el control de las 4:00 h, pasan T-01 a T-06
  y la prueba real del canal de texto (B-010). Condiciones:
  - Una nota de voz entrante se descarga desde Meta, se transcribe con `voice.service` y el texto pasa
    por el mismo parser determinista que un mensaje escrito.
  - Ninguna transcripción confirma ni cancela por sí sola: el sistema responde con un eco por texto
    (“Entendí: SI A. Responde 1 para confirmar”) y solo actúa con esa respuesta escrita.
  - El backend llama a las funciones del módulo desde el servidor; **no monta** el router `/api/voice`
    ni la carpeta `static/audio`, por lo que no queda expuesto el endpoint sin autenticación.
  - Retención mínima: el audio se procesa en memoria y no se guarda en disco ni en la base; solo se
    registra el texto interpretado. La política completa sigue en B-006.
  - Las voces del equipo no se graban para el pitch ni se publican sin autorización (AGENTS.md §7).

> **Actualización 2026-12-06:** el entorno de demo mantiene `VOICE_ENABLED=true` por
> [`ADR 0008`](0008-voz-habilitada-en-demo.md), que precisa esta decisión sin reescribirla.

Esto no reabre el P0: el ADR 0002 trata la voz como “mejora posterior, no un requisito”, y el extra
cumple esa condición. Si no está listo a tiempo, se retira del discurso.

### Seguridad, reinicio y despliegue

- **D12 · Webhook firmado.** Se valida `X-Hub-Signature-256` (HMAC-SHA256 del cuerpo crudo con el
  secreto de la app) y se responde `200` solo después de persistir. En desarrollo local el webhook se
  expone con un túnel rápido de Cloudflare; en el hosting se usa la URL HTTPS del proveedor.
- **D13 · Reinicio solo por comando de terminal protegido**, con época de escenario y hash del estado
  inicial. Exige `DEMO_MODE=true` y una base cuyo nombre termine en `demo.sqlite`.
- **D14 · El prototipo es la propia app,** con la zona futura rotulada “Futuro / no implementado / sin
  validez” y la franja “Datos sintéticos · demo”.
- **D16 · Código de acceso de demo** para `/panel` y `/terreno`. Los números reales viven solo en
  `.env` y en las variables del hosting, enmascarados en los logs.
- **D22 (nueva) · Hosting en Railway, con Fly.io como respaldo.**
  - Railway: plan Trial (30 días, sin dormir) y luego Free, sin tarjeta. Un volumen de 0,5 GB guarda
    `demo.sqlite`. Si se acaba el crédito, los servicios se detienen en vez de cobrar.
  - Despliegue con un Dockerfile: una etapa con Node compila `app/web` y la imagen final
    `python:3.14-slim` ejecuta Uvicorn. Así la versión de Python queda fijada.
  - **Puerta de 20 minutos** antes de construir sobre Railway: desplegar un FastAPI mínimo con
    volumen, comprobar que los datos sobreviven a un redespliegue y que una llamada saliente HTTPS
    funciona. Si falla, se pasa a Fly.io (plan Free con tarjeta, máquina sin apagado automático y
    volumen persistente).
  - Endpoint `/api/salud` y cierre ordenado ante la señal de término del proceso.

## Evidencia y fuentes

| Dato | Fuente primaria, leída el 2026-12-06 |
|---|---|
| Ventana de atención de 24 h; fuera de ella, solo plantillas aprobadas | [Meta: send messages](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages) |
| Firma `X-Hub-Signature-256`, HMAC-SHA256 con el secreto de la app; verificación GET con `hub.challenge` | [Meta: create webhook endpoint](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/create-webhook-endpoint) |
| Estados `sent`, `delivered`, `read`, `failed`, `played`; `delivered` puede omitirse | [Meta: status webhook](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages/status) |
| Reintentos de webhooks hasta 7 días (de ahí la deduplicación) | [Meta: create webhook endpoint](https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/create-webhook-endpoint) |
| URL de un archivo multimedia expira a los 5 min; la descarga exige el token | [Meta: media](https://developers.facebook.com/docs/whatsapp/cloud-api/reference/media) |
| Hasta 3 botones de respuesta dentro de la ventana | [Meta: send messages](https://developers.facebook.com/documentation/business-messaging/whatsapp/messages/send-messages) |
| Túnel rápido: sin cuenta, URL cambia en cada ejecución, solo pruebas, hasta 200 peticiones en curso | [Cloudflare: quick tunnels](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/) |
| `isolation_level=None` desactiva las transacciones implícitas; `check_same_thread` | [Python: sqlite3](https://docs.python.org/3/library/sqlite3.html) |
| Railway: Trial de 30 días con US$5 sin tarjeta; Free con US$5/mes que duerme a los 5–10 min sin tráfico saliente; volumen de 0,5 GB; restricción de red saliente en “Limited Trial” hasta verificar con GitHub | [Railway: free plan](https://docs.railway.com/reference/pricing/free-trial), [Railway: pricing](https://railway.com/pricing), [Railway: volumes](https://docs.railway.com/reference/volumes) |
| Railway admite FastAPI por repositorio, CLI o Dockerfile | [Railway: FastAPI](https://railway.com/guides/fastapi) |
| Fly.io: plan Free con US$5/mes al registrar tarjeta; el exceso se cobra sin tope | [Fly.io: pricing](https://docs.fly.io/about/pricing), [Fly.io: billing](https://docs.fly.io/about/billing) |
| Render Free: duerme a los 15 min, disco efímero sin volumen persistente | [Render: free](https://render.com/docs/free) |
| Google Cloud: e2-micro siempre gratis en tres regiones de EE. UU., con tarjeta | [Google Cloud: free features](https://docs.cloud.google.com/free/docs/free-cloud-features) |

## Supuestos sin confirmar

- **Límite de destinatarios del número de prueba de Meta.** El plan asume hasta 5 números verificados;
  la documentación consultada no lo indica. Se confirma en T2.
- **Error 131030 de Meta.** No figura en la página oficial de códigos de error consultada. No se usa
  como prueba hasta observarlo en T2.
- **Railway:** qué puertos salientes permite el “Limited Trial”, cuánto tarda en despertar el plan Free
  y cómo se ejecuta el comando de reinicio (D13) dentro del servicio. Se resuelven en la puerta de 20
  minutos.
- **Compatibilidad de dependencias con Python 3.14**, en particular las versiones fijadas en
  `requirements.txt` del módulo de voz. Se comprueba al instalar.
- **Teléfono del encargado** para `/terreno`: no se sabe si es Android con Chrome o iPhone. Se prueba
  la PWA en el dispositivo real antes de la demo.
- **Costo y latencia de la transcripción** con ElevenLabs: no medidos.

## Consecuencias

- El repositorio tendrá dos lenguajes: Python en el backend y TypeScript en el frontend.
- SQLite admite un solo escritor: T-02 prueba la concurrencia dentro de una instancia y la operación
  queda limitada a un proceso. No se presenta como solución multiinstancia.
- En el plan Free de Railway el servicio duerme; una oferta vencida se rechaza igualmente al recibir la
  aceptación, pero los avisos de vencimiento pueden llegar con retraso.
- El módulo de voz se usa solo como biblioteca. Sus endpoints públicos sin autenticación no se montan
  en el backend del MVP.
- Agregar dependencias (FastAPI, Uvicorn, Pydantic, React, Vite, Tailwind, shadcn/ui, pytest,
  Playwright) y crear cuentas en Meta, Railway o Fly.io sigue requiriendo autorización en el momento.
- Este ADR cierra B-004 y se enlaza desde `PROJECT_CONTEXT.md`.

## Verificación

- T-01 a T-11 de la especificación, con resultado, entorno y fecha; una prueba no ejecutada queda
  “pendiente”.
- T-02 repetida 20 veces sin sobrecupo; cada trigger probado insertando datos inválidos directamente.
- Firma inválida → `401`; webhook repetido → una sola confirmación.
- Puerta de Railway registrada con fecha y resultado antes de desplegar el MVP.
- Si D23 se activa: una nota de voz nunca produce una confirmación sin la respuesta escrita del eco.

## Referencias

- [`0002-seleccion-coordinacion-cuadrillas.md`](0002-seleccion-coordinacion-cuadrillas.md)
- [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md)
- [`../../BACKLOG.md`](../../BACKLOG.md) — B-004, B-006, B-010, B-105
- [`../guides/publicacion-segura.md`](../guides/publicacion-segura.md)
