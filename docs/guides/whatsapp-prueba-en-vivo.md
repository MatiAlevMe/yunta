# Guía paso a paso — Prueba en vivo de WhatsApp y Voz (`es` ↔ `ht`)

Procedimiento reproducible para probar el canal WhatsApp (texto y notas de voz con ElevenLabs)
conectado al Backend Core de Yunta. Incluye **Twilio Sandbox (recomendado para demos sin verificar
empresa)** y **Meta WhatsApp Cloud API**.

> [!IMPORTANT]
> Nunca escribas secretos, tokens ni números telefónicos reales en Git, issues ni capturas públicas.
> Todas las credenciales se cargan exclusivamente en el panel de variables de Railway (o `.env` local
> ignorado por `.gitignore`).

---

## Opción rápida sin verificar empresa: Twilio Sandbox para WhatsApp

Si Meta bloquea tu porfolio por verificación de empresa (código `131031`), **Twilio Sandbox**
funciona de inmediato con celulares reales sin subir documentos legales ni tarjetas de empresa.

### 1. Configurar Twilio (3 minutos)

1. Crea una cuenta gratuita en [https://www.twilio.com/try-twilio](https://www.twilio.com/try-twilio)
   y verifica tu correo y teléfono.
2. En el panel inicial (**Account Info**), copia:
   - **Account SID** → `TWILIO_ACCOUNT_SID`
   - **Auth Token** → `TWILIO_AUTH_TOKEN`
3. En el menú izquierdo entra a:
   **Messaging → Try it out → Send a WhatsApp message**.
4. En pantalla verás:
   - El número de Sandbox (normalmente **`+1 415 523 8886`**).
   - Un código único tipo **`join palabra-clave`** (ej. `join warm-tiger`).
5. **Desde cada celular de prueba**, envía ese mensaje exacto (`join palabra-clave`) por WhatsApp
   al `+1 415 523 8886`. Twilio responderá que quedaron conectados al Sandbox.
6. Entra a la pestaña **Sandbox settings** (junto a *Sandbox participants*) y pega:
   - **When a message comes in:** `https://yunta-production.up.railway.app/api/webhooks/twilio`
     (método **`POST`**)
   - Guarda con **Save**.

### 2. Cargar variables en Railway para Twilio

```env
# --- Base demo ---
DEMO_MODE=true
DEMO_ACCESS_CODE=<secreto-demo-de-al-menos-16-caracteres>
DEMO_SEED_IF_EMPTY=true

# --- Canal Twilio Sandbox ---
CHANNEL_MODE=twilio_whatsapp
TWILIO_ACCOUNT_SID=<tu-Account-SID>
TWILIO_AUTH_TOKEN=<tu-Auth-Token>
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
TWILIO_WEBHOOK_URL=https://yunta-production.up.railway.app/api/webhooks/twilio
WHATSAPP_ALLOWED_NUMBERS=<tel1>,<tel2>
WHATSAPP_WORKER_MAP=W01:<tel1>,W02:<tel2>
WHATSAPP_WORKER_DEFAULT_LANGUAGE=es
WHATSAPP_AUTO_DISPATCH=true

# --- Voz bilingüe (notas de voz es/ht con ElevenLabs, regla D23) ---
VOICE_ENABLED=true
VOICE_ECHO_TTL_SECONDS=180
ELEVENLABS_API_KEY=<tu-api-key-elevenlabs>
```

*(Los teléfonos en `WHATSAPP_ALLOWED_NUMBERS` y `WHATSAPP_WORKER_MAP` van solo dígitos con código de
país, sin `+` ni espacios, ej. `56911111111`).*

### 3. Probar en vivo en tus teléfonos (Twilio)

1. Abre `GET /api/salud` y verifica `capacidades.canal.modo: "twilio_whatsapp"` y `estado: "LIVE_UNVERIFIED"`.
2. Desde Celular 1 (`W01`), envía `ESTADO`; desde Celular 2 (`W02`), envía `LANG HT`.
3. En la web (`/`), entra como contratista, selecciona **Faena A** y convoca a `W01` y `W02`.
4. Ambos reciben la oferta en su idioma (`es` y `ht`). Responde `SI A` desde `W01`, o manda una
   **nota de voz diciendo `"Wi A"`** desde `W02` y confirma respondiendo **`1`**.

> **Nota de diseño en Twilio Sandbox:** las notas de voz entrantes (`es`/`ht`) funcionan al 100%, y
> las respuestas salen en texto claro en el idioma de cada trabajador (sin audios TTS salientes ni
> botones Meta, para respetar la regla D23 de no exponer audios en URLs públicas).

---

## Opción B · Meta WhatsApp Cloud API (con porfolio habilitado)

### 1. Requisitos previos

1. Servidor desplegado con HTTPS público (por ejemplo Railway: `https://yunta-production.up.railway.app`).
2. Una cuenta en **Meta for Developers** con una app de tipo *Business* y el producto **WhatsApp**
   agregado.
3. Dos teléfonos reales de prueba (por ejemplo: Trabajador 1 para español y Trabajador 2 para criollo
   haitiano; opcionalmente un tercero si deseas probar el puente contratista ↔ trabajador).
4. *(Opcional para notas de voz)* API Key de **ElevenLabs** (`ELEVENLABS_API_KEY`) con acceso a
   `scribe_v2` (STT con autodetección) y `eleven_v3` (TTS).
5. *(Opcional para mensajes libres `es` ↔ `ht`)* API Key compatible OpenAI para `TRANSLATION_API_KEY`.

---

## 2. Configurar Meta Developers (WhatsApp Cloud API)

1. En **Meta for Developers → tu App → WhatsApp → API Setup**:
   - Copia el **Phone Number ID** (`WHATSAPP_PHONE_NUMBER_ID`).
   - Copia o genera el **Access Token** (`WHATSAPP_ACCESS_TOKEN`).
     > El token temporal de pruebas vence cada **24 horas**. Si presentas una demo al día siguiente,
     > renuévalo antes o genera un *System User Token* en Meta Business Settings.
   - En **To (Manage phone number list)**, agrega y verifica por SMS los números reales de prueba en
     formato internacional sin `+` ni espacios (ej. `56911111111`).
2. En **App Settings → Basic**, copia el **App Secret** (`WHATSAPP_APP_SECRET`). Meta firma cada
   evento con `X-Hub-Signature-256`; si falta o no coincide, el backend devuelve `401`.
3. Inventa un token largo aleatorio para verificación del webhook (`WHATSAPP_VERIFY_TOKEN`, sin
   espacios).
4. En **WhatsApp → Configuration → Webhook → Edit**:
   - **Callback URL:** `https://yunta-production.up.railway.app/api/webhooks/whatsapp`
   - **Verify token:** el mismo valor de `WHATSAPP_VERIFY_TOKEN`.
   - Haz clic en **Verify and save** (el backend responderá `200` al handshake GET).
   - En **Webhook fields → Manage**, suscríbete al campo **`messages`**.

---

## 3. Cargar variables en Railway (o `.env` local)

Carga estas variables en tu servicio (ajusta tus valores reales solo en Railway, nunca en Git):

```env
# --- Base demo ---
DEMO_MODE=true
DEMO_ACCESS_CODE=<secreto-demo-de-al-menos-16-caracteres>
DEMO_SEED_IF_EMPTY=true

# --- WhatsApp Cloud API ---
CHANNEL_MODE=whatsapp
WHATSAPP_ACCESS_TOKEN=<token-de-meta>
WHATSAPP_PHONE_NUMBER_ID=<phone-number-id>
WHATSAPP_APP_SECRET=<app-secret-de-meta>
WHATSAPP_VERIFY_TOKEN=<tu-verify-token>
WHATSAPP_GRAPH_VERSION=v21.0
WHATSAPP_ALLOWED_NUMBERS=<tel1>,<tel2>
WHATSAPP_WORKER_MAP=W01:<tel1>,W02:<tel2>
WHATSAPP_WORKER_DEFAULT_LANGUAGE=es
WHATSAPP_INTERACTIVE_BUTTONS=true
WHATSAPP_AUTO_DISPATCH=true

# --- Voz bilingüe (opcional, regla ADR 0003 D23) ---
VOICE_ENABLED=true
VOICE_TTS_REPLY_ENABLED=true
VOICE_ECHO_TTL_SECONDS=180
ELEVENLABS_API_KEY=<tu-api-key-elevenlabs>

# --- Traducción de mensajes libres es <-> ht (opcional) ---
TRANSLATION_ENABLED=false
TRANSLATION_API_KEY=
WHATSAPP_CONTRACTOR_NUMBER=
```

### Comprobación rápida tras el deploy

1. Abre `GET /api/salud`:
   - `capacidades.canal.estado` debe decir `LIVE_UNVERIFIED` y `modo: whatsapp_cloud_api`.
   - `capacidades.voz.estado` debe decir `LIVE_UNVERIFIED` (si `VOICE_ENABLED=true`) o `DISABLED`.
2. Abre `GET /api/voice/health` y `GET /static/audio/demo.mp3`: ambos **deben devolver `404`** (regla D23).

---

## 4. Paso previo obligatorio: abrir la ventana de 24 horas en Meta

Meta bloquea enviar mensajes libres o interactivos a un teléfono si esa persona no escribió primero al
bot en las últimas 24 horas.

- Desde **cada teléfono** del `WHATSAPP_WORKER_MAP`, envía un WhatsApp al número de prueba de Meta:
  - Trabajador 1 (español): escribe `hola` o `ESTADO`.
  - Trabajador 2 (criollo haitiano): escribe `LANG HT` (cambia su idioma preferido a Kreyòl Ayisyen).

---

## 5. Guion paso a paso para probar el flujo completo

### Escenario A · Oferta desde la web y confirmación con botón en WhatsApp
1. Abre el panel web (`/`), inicia sesión con `<DEMO_ACCESS_CODE>-C` y selecciona **Faena A (Poda A)**.
2. En **Convocar trabajador**, selecciona `W01` y presiona **Enviar oferta**.
3. Con `WHATSAPP_AUTO_DISPATCH=true`, el outbox se despacha en segundo plano (si prefieres disparo
   manual, usa el botón **Despachar WhatsApp** del encabezado).
4. En el teléfono de `W01` llegará la oferta en español con dos botones nativos: **`Aceptar A`** y
   **`Rechazar A`**.
5. Toca **`Aceptar A`**:
   - Yunta asigna el bus `TR-A` (si tiene asientos libres), confirma el cupo en SQLite y responde por
     WhatsApp con el número de recibo (`R-...`).
   - En el panel web (Contratista o Trabajador), presiona **Actualizar lectura** y verás a `W01` en
     `CONFIRMADA`.

### Escenario B · Nota de voz en criollo haitiano + botón de confirmación (regla D23)
1. Envía una oferta a `W02` en **Faena A**.
2. Como `W02` configuró `LANG HT`, recibe la oferta en criollo haitiano (*"Òf travay A..."*) con los
   botones **`Aksepte A`** y **`Refize A`** (y audio TTS si `VOICE_TTS_REPLY_ENABLED=true`).
3. En lugar de tocar el botón, **graba una nota de voz** diciendo: *"Wi A"*.
4. Yunta descarga el audio en memoria, lo transcribe con ElevenLabs `scribe_v2` detectando `ht`,
   **NO confirma todavía** y responde con eco escrito + botones nativos:
   - Texto: *"Mwen konprann: WI A. Reponn 1 pou konfime oswa 2 pou anile..."*
   - Botones: **`Konfime`** y **`Anile`**.
5. Verifica en la web que `W02` sigue en `OFERTA_ENVIADA` hasta que toque **`Konfime`**.
6. Toca **`Konfime`**: el cupo pasa a `CONFIRMADA` y llega el recibo en criollo haitiano.

### Escenario C · Cancelación en 2 pasos (D4) y recuperación automática
1. Desde `W01` envía `CANCELAR A` (por texto o nota de voz + confirmación).
2. Yunta **no cancela todavía** y muestra los botones **`Sí, cancelar`** y **`Mantener cupo`**.
3. Toca **`Sí, cancelar`**:
   - Se libera la plaza de `W01` y, si existe alguien en `EN_ESPERA` compatible, se le envía
     automáticamente 1 oferta de recuperación.

---

## 6. Diagnóstico rápido de problemas comunes

| Síntoma | Causa probable | Cómo resolverlo |
|---|---|---|
| Log muestra `401 Invalid webhook signature` | `WHATSAPP_APP_SECRET` no coincide con la app de Meta | Copia de nuevo App Secret desde Meta Developers → Basic |
| El bot recibe el mensaje pero no responde | El remitente no está en `WHATSAPP_ALLOWED_NUMBERS` o falta `WHATSAPP_ACCESS_TOKEN` | Verifica números sin `+` (ej. `569...`) y renueva el token |
| Responder `"SI A"` dice que no encuentra oferta o identidad | Falta `WHATSAPP_WORKER_MAP` o el prefijo país no coincide (`569...`) | Revisa `W01:569...,W02:569...` con el mismo formato que envía Meta |
| El envío saliente falla con `http_400` / error de ventana | El teléfono no escribió al bot en las últimas 24 h | Envía `ESTADO` o `hola` desde ese teléfono y presiona **Despachar WhatsApp** |
| Token vencido después de 24 h | Token temporal de pruebas de Meta expirado | Genera uno nuevo o usa un System User Token permanente |
| En notas de voz dice `"audio desactivado"` | `VOICE_ENABLED=false` o falta `ELEVENLABS_API_KEY` | Activa `VOICE_ENABLED=true` y verifica la API key |
