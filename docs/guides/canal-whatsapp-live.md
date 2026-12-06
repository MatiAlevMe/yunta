# Canal WhatsApp real — runbook de prueba (B-010 / B-124)

> Procedimiento para probar el canal de texto real entre **dos teléfonos autorizados**. No certifica
> entrega, lectura ni identidad: registra qué se observó. Si no se ejecuta, el canal sigue siendo
> `simulated` y no se afirma lo contrario en demo ni pitch.

## Antes de empezar

- **Timebox:** 45 minutos. Si el handshake o el primer mensaje no funcionan en 15 minutos, detener y
  declarar el fallo; no seguir cambiando variables a ciegas.
- **Criterio de éxito:** dos teléfonos autorizados completan oferta → respuesta → confirmación y una
  cancelación → recuperación; los estados de proveedor se registran por separado de la aceptación.
- **Criterio de fallo:** mensajes rechazados por firma, número no autorizado, ventana de 24 h o
  credencial inválida. El fallback es el canal simulado, explícitamente rotulado.
- **Datos:** usar números de prueba autorizados. No copiar teléfonos, tokens ni payloads con datos
  personales a Git, chats, capturas o logs. Enmascarar identificadores en la evidencia.

## Variables de entorno

Cargar en Railway dev (nunca en Git):

```text
CHANNEL_MODE=whatsapp
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_APP_SECRET=...
WHATSAPP_VERIFY_TOKEN=...
WHATSAPP_ALLOWED_NUMBERS=<tel1>,<tel2>
WHATSAPP_WORKER_MAP=W01:<tel1>,W02:<tel2>
WHATSAPP_CONTRACTOR_NUMBER=<tel_contratista_opcional>
DEMO_ACCESS_CODE=<secreto de 16+ caracteres>
```

`WHATSAPP_ALLOWED_NUMBERS` se completa automáticamente con los números de `WHATSAPP_WORKER_MAP`. El
mapa conecta cada teléfono con un `worker_id` sintético; no se inventan números ni identidades.

Voz opcional (si se prueba B-124):

```text
VOICE_ENABLED=true
ELEVENLABS_API_KEY=...
VERIFY_VOICE_PROVIDER=true
ELEVENLABS_STT_MODEL=scribe_v2
ELEVENLABS_TTS_MODEL=eleven_v3
```

## Preparación

1. Desplegar `develop` con las variables y reiniciar la base de demo si hace falta una corrida limpia.
2. Verificar `GET /api/salud`: `base`, migraciones, `siembra_demo` y la capacidad `canal`. El estado
   esperado con Meta configurado es `LIVE_UNVERIFIED` hasta completar esta prueba.
3. Verificar que `/api/voice/health` y `/static/audio/*` responden `404` (D23).
4. Configurar en Meta el webhook `https://<host>/api/webhooks/whatsapp` con el mismo
   `WHATSAPP_VERIFY_TOKEN` y suscribir los eventos de mensajes. El `GET` debe devolver el challenge.
5. Confirmar que el contratista puede convocar con su sesión web o `X-Demo-Access` solo para la prueba.

## Prueba 1 · Handshake y mensaje entrante

1. Desde Meta, validar el webhook; registrar fecha, host y código HTTP del handshake.
2. Enviar un texto desde el teléfono de `W01` al número de prueba.
3. Confirmar que el mensaje entra en `provider_inbox` sin duplicarse y que no se crea una confirmación
   por el solo hecho de recibirlo.
4. Si el mensaje no llega, revisar firma (`X-Hub-Signature-256`), `phone_number_id`, allowlist y
   ventana de 24 h. No afirmar entrega si no se observó.

## Prueba 2 · Oferta, aceptación y entrega

1. Desde contratista, ofertar Faena A a `W01`.
2. Registrar por separado:
   - oferta **preparada** en el Core;
   - aceptación del proveedor (si se observa);
   - **entregado** (si se observa);
   - **respondido** por la persona;
   - **aceptación en el sistema** (`CONFIRMADA`).
3. `W01` responde `SI A`. Confirmar que la asignación queda `CONFIRMADA` y que existe comprobante
   operacional.
4. Repetir la oferta desde otro teléfono o reenviar el webhook: no debe crearse otra reserva ni otro
   cupo. Verificar idempotencia por evento del proveedor.

## Prueba 3 · Cancelación y recuperación

1. `W01` responde `CANCELAR A` y luego `SI CANCELO A` (dos pasos).
2. Confirmar que el cupo se libera una sola vez y que el panel muestra la vacante.
3. Ejecutar recuperación; `W02` debe recibir la oferta y responder `SI A`.
4. Confirmar que `W02` queda `CONFIRMADA` y que `W01` no conserva el cupo. No hay sobrecupo.

## Prueba 4 · Voz opcional (B-124)

1. Enviar una nota de voz en `es` y otra en criollo haitiano `ht` si hay hablante disponible.
2. Verificar que el audio **no** confirma ni cancela por sí solo: genera un eco escrito.
3. Responder `1` al eco y confirmar la acción. Si STT/TTS fallan, usar texto y registrar el fallo.
4. No publicar audios ni transcripciones; guardar solo la conclusión agregada fuera de Git.

## Evidencia mínima (sin datos personales)

| Prueba | Resultado observado | Estado proveedor | Estado en Yunta | Fecha/hora | Límite |
|---|---|---|---|---|---|
| Handshake | | | | | |
| Mensaje entrante | | | | | |
| Oferta → `SI A` | | preparado / aceptado / entregado / respondido | `CONFIRMADA` | | |
| Duplicado | | | sin segunda reserva | | |
| `CANCELAR A` → `SI CANCELO A` | | | `CANCELADA` + vacante | | |
| Recuperación a `W02` | | | `CONFIRMADA` | | |
| Voz `es`/`ht` | | | eco + `1` | | |

Registrar modelos de teléfono solo si aporta; no registrar números completos. Si no se observó
`DELIVERED` o `READ`, escribir “no observado”, nunca “entregado”.

## Fallback y cierre

- Si el canal falla, mantener `CHANNEL_MODE=simulated` y decir en demo/pitch que el canal real no está
  probado.
- Rotar tokens y contraseñas si se compartieron; revocar números de prueba que ya no se usen.
- Actualizar `BACKLOG.md` B-010/B-124 con el resultado y la fecha, y el handoff de `mvp-cuadrillas`.
- Un resultado positivo demuestra el flujo de mensajería, **no** adopción, impacto ni cobertura de todos
  los teléfonos o operadores.

## Referencias

- Prueba T2 y criterios: [`../plans/2026-12-05-mvp-cuadrillas.md`](../plans/2026-12-05-mvp-cuadrillas.md)
- Configuración y webhook: [`../work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md`](../work/mvp-cuadrillas/backend/INTEGRACION_BACKEND.md)
- Voz y límites: [`../decisions/0003-arquitectura-mvp-cuadrillas.md`](../decisions/0003-arquitectura-mvp-cuadrillas.md)
- Preparación de pruebas con canales: [`pruebas-agentes.md`](pruebas-agentes.md)
