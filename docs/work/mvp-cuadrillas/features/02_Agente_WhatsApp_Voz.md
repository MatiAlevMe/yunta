# F02 — Agente conversacional transaccional: WhatsApp, texto y ElevenLabs

**Prioridad A · creatividad, funcionalidad y accesibilidad.** Dependencias: 01, 03, 04, 06, 07, 09–10 opcionales. Propiedad: `channels/`, `agents/`, integración de `voice/`. No crear un agente que tome decisiones de cupo. El alcance ampliado requiere aprobación; el corte vigente exige texto real, no audio.

## Resultado funcional

Contratista dicta una necesidad laboral, el agente la convierte en borrador estructurado, pregunta los campos faltantes, muestra condiciones y espera confirmación de publicación. Trabajador usa texto o nota de voz para registrarse, indicar disponibilidad, recibir oferta con condiciones claras, aceptar, rechazar, cancelar, consultar estado y conocer alternativas. No necesita descargar otra app. Los mensajes deben ser comprensibles sin audio y en idioma elegido; español primero, portugués solo tras prueba. Telegram es fallback de mensajería con datos, no solución sin conectividad.

## Reutilización obligatoria del código

Inspeccionar `voice/router.py`, `voice/service.py`, `voice/schemas.py`, `voice/config.py`, `voice/client.py`, `voice/audio_utils.py`, `tests/test_voice.py`. El módulo posee `GET /api/voice/health?verify_provider=true`, `POST /api/voice/transcribe` multipart (`file`, `language_code`, `model_id`), `POST /api/voice/synthesize?return_audio=true` JSON `SynthesizeRequest` y `create_voice_app`. No duplicar cliente ElevenLabs. Montar el router en app de dominio tras ADR; si está en otro proceso usar contrato HTTP existente. STT `TranscriptionResult.ok`, `text`, `language_code`, `error_code`, `fallback_mode`; TTS `SynthesisResult.ok`, bytes o URL, `error_code`. Defaults observados `scribe_v1`, `eleven_flash_v2_5`, STT `spa`, TTS `es`; verificar disponibilidad real antes de cambiar. La API actual puede servir audio estático: no exponer audio de trabajadores; preferir bytes y `save_to_disk=false`, proteger almacenamiento, revisar límite de tamaño antes de leer. No registrar transcripción ni token.

## Historias y flujo

1. Contratista autenticado: «Necesito 3 cosecheros mañana de 7 a 16, pago 35 mil pesos». Extraer campos declarados; no inventar lugar, transporte, fecha ambigua ni unidad de pago. Preguntar uno o pocos faltantes; presentar borrador en formato de F04; confirmar mediante botón o código `PUBLICAR A` ligado a versión y actor.
2. Trabajador: «Puedo mañana, tengo transporte propio». Actualizar disponibilidad solo tras resumen y confirmación. Si «mañana» depende de zona, resolver según zona y hora servidor, mostrando fecha exacta.
3. Oferta: texto `A · 06/12 07:00–16:00 · $35.000 por jornada · encuentro Paradero Norte · responde ACEPTO A antes de HH:mm`. Opcional audio con mismos campos. Mostrar estado de evidencia con fuente si F09 aprobada, agregado bilateral si F10 válido. Nunca sustituir detalle por sello.
4. Aceptación por audio: transcribir, extraer intención; ante ambigüedad, negación, condicional o múltiples ofertas, repreguntar. Para demo exigir confirmación inequívoca con ID/acción explícita y `terms_version`; el backend valida y retorna estado. No decir confirmado antes del commit. Respuestas «sí» solo si se enlazan de manera inequívoca a una oferta activa y se registra versión.
5. Cancelación: confirmar identificación de la faena, mostrar consecuencia y enviar comando F06/F07; recuperación ocurre en backend, no LLM. Consulta de estado usa lectura persistida. Mensaje tardío de una oferta expirada informa vencimiento, no crea reserva.

## Contratos

Proponer `ChannelAdapter.send_text(recipient_ref, text, dedupe_key) -> SendResult`, `send_audio(recipient_ref, bytes, content_type, dedupe_key)`, `normalize_webhook(request) -> InboundEvent`, `verify_signature(request)`. `InboundEvent` contiene provider, provider_event_id, subject_ref, kind TEXT/AUDIO/DELIVERY, occurred_at, received_at, reply_to_message_id?, text?, media_ref?, status?; sin actor suministrado por usuario. Dedup `tenant+provider+provider_event_id`. `SendResult` state `PROVIDER_ACCEPTED|FAILED|UNKNOWN`, message_id?, error_code?, retryable. Entrega `DELIVERED` solo con callback real. Rechazar firma inválida antes de parsear/descargar. Enviar 2xx rápido después de persistir evento; procesar async en outbox/worker del dominio; nunca hacer HTTP externo bajo transacción.

`IntentEnvelope`: `intent` enum PROFILE_UPSERT/OFFER_DRAFT/PUBLISH/ACCEPT/DECLINE/CANCEL/AVAILABILITY/STATUS/HELP/UNKNOWN, `target_id`, `terms_version`, `extracted_fields`, `missing_fields`, `requires_confirmation`, `ambiguities`, `locale`, `source_event_id`. Pydantic estricto; schema de cada intención y lista de campos permitidos; no confiar en `confidence` del LLM. Adaptador de extracción recibe contexto mínimo, plantillas y datos no privilegiados; devuelve solo JSON validado. En fallback parser de comandos explícitos `ACEPTO <id>`, `CANCELO <id>`, `ESTADO <id>`, `AYUDA`; no inventar texto STT. Estado de conversación con `pending_action`, draft/version, expires_at y offered_ids; TTL configurable, evitar aplicar borradores viejos.

## Implementación por tareas

- Crear interfaz y adaptador fake determinista solo para tests; registrar fixture `provenance=synthetic`, nunca presentarlo como WhatsApp real.
- Confirmar proveedor, credenciales env y webhook según documentación oficial disponible; timebox 30–45 min como propuesta, si falla usar canal alternativo autorizado y etiquetar. No asumir Cloud API, Twilio o Telegram ya autorizados ni inventar URL.
- Implementar firma, dedup, resolución de actor, recepción y descarga segura; límites tamaño/MIME, URL allowlist, timeout, sin SSRF ni shell con argumentos sin sanitizar. `ffmpeg` solo si ya está disponible/autorizado.
- Conectar STT, extracción estructurada, validación F03/F04/F06, confirmación, TTS opcional, outbox y estados. Separar recepción de respuesta de commit. Usar versión de plantilla y snapshot canónico de condiciones; no sintetizar contenido generado libremente para remuneración u horario.
- Mantener texto si falla audio, traducir texto controlado y verificar cifras/horas; audio y texto consistentes. Mensaje error con próxima acción; no reintentos sin fin. Métricas de latencia por etapa sin contenido personal.

## Casos límite y pruebas

| ID | Caso | Resultado |
|---|---|---|
| A01 | audio de oferta incompleto | draft no publicado, pregunta campo obligatorio |
| A02 | STT timeout, 429, sin API key | fallback texto real, no transcripción inventada |
| A03 | webhook repetido, orden invertido | un comando, estados monotónicos |
| A04 | «no acepto», «si me pagan más», «sí» con 2 ofertas | no confirmar; aclaración |
| A05 | aceptación después de expirar o términos cambiados | 409 y nueva oferta/estado, sin cupo |
| A06 | firma inválida/URL interna/media grande | rechazar antes de efectos externos |
| A07 | fallo envío tras commit de aceptación | confirmado persiste, UI muestra fallo aviso y reintento |
| A08 | audio y texto dicen distinto monto | bloquear envío de audio o usar texto validado |
| A09 | dos teléfonos reales | evidencia de ida, respuesta, commit y entrega diferenciados |
| A10 | prompt injection en nota | no modifica reglas, no revela datos ni ejecuta herramientas arbitrarias |

Ejecutar pruebas existentes de voz sin cambiar sus contratos; roundtrip live solo con autorización/credenciales. Agregar unit tests de parser, schema y firma, pruebas de integración con backend fake y real; registro manual de proveedor con IDs anonimizados. Demo: audio real de contratista → borrador → confirmación → oferta real → aceptación → UI actualizada. Si STT/TTS no probados, mostrar solo texto y declarar límites. No mostrar audio fake como live.
