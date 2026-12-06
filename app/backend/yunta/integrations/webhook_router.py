"""Router HTTP autorizado de canales y capacidades (GET/POST /api/webhooks/whatsapp y /api/capabilities).

Invariante ADR 0003 D23:
- Nunca expone ``/api/voice/*`` ni ``/static/audio``.
- El webhook valida ``X-Hub-Signature-256`` antes de parsear o descargar multimedia.
- Ningún audio confirma ni cancela un cupo directamente: siempre responde con eco escrito.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from yunta.integrations.command_parser import (
    CommandKind,
    VoiceCommandOrchestrator,
    VoiceEchoStore,
    parse_deterministic_command,
)
from yunta.integrations.contracts import (
    ChannelPort,
    InboundEnvelope,
    InboundEventKind,
    OutboundMessage,
    TranscribeInput,
    VoicePort,
)
from yunta.integrations.whatsapp import (
    ChannelInboxStore,
    MediaDownloadError,
    WhatsAppCloudAdapter,
    verify_webhook_challenge,
    verify_webhook_signature,
)

logger = logging.getLogger("yunta.integrations.webhook")


def build_channels_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["channels"])

    @router.get("/capabilities")
    async def get_capabilities(request: Request) -> dict[str, Any]:
        """Informa capacidades reales sin secretos ni efectos externos."""
        voice_adapter: VoicePort = request.app.state.voice_adapter
        channel_adapter: ChannelPort = request.app.state.channel_adapter
        cached_voice = getattr(request.app.state, "voice_capability_cached", None)
        voice_report = cached_voice or await voice_adapter.capability_report(verify_provider=False)
        channel_report = channel_adapter.capability_report()
        return {
            "voice": voice_report.model_dump(mode="json"),
            "channel": channel_report.model_dump(mode="json"),
        }

    @router.get("/webhooks/whatsapp")
    async def whatsapp_webhook_verify(
        request: Request,
        hub_mode: str | None = Query(default=None, alias="hub.mode"),
        hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
        hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
    ) -> PlainTextResponse:
        """Handshake GET de verificación de webhook de Meta."""
        settings = request.app.state.settings
        challenge = verify_webhook_challenge(
            mode=hub_mode,
            verify_token=hub_verify_token,
            challenge=hub_challenge,
            expected_token=settings.whatsapp_verify_token,
        )
        if challenge is None:
            raise HTTPException(status_code=403, detail="Webhook verification failed")
        return PlainTextResponse(content=challenge, status_code=200)

    @router.post("/webhooks/whatsapp")
    async def whatsapp_webhook_receive(request: Request) -> dict[str, Any]:
        """Recibe eventos firmados de Meta WhatsApp Cloud API (D12, I6, D23)."""
        settings = request.app.state.settings
        raw_body = await request.body()
        signature = request.headers.get("X-Hub-Signature-256")
        if not verify_webhook_signature(raw_body, signature, settings.whatsapp_app_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        try:
            payload = await request.json()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Expected JSON object")

        channel_adapter: ChannelPort = request.app.state.channel_adapter
        voice_adapter: VoicePort = request.app.state.voice_adapter
        inbox_store: ChannelInboxStore = request.app.state.inbox_store
        echo_store: VoiceEchoStore = request.app.state.echo_store

        parser_adapter = (
            channel_adapter
            if isinstance(channel_adapter, WhatsAppCloudAdapter)
            else WhatsAppCloudAdapter(
                access_token=settings.whatsapp_access_token,
                phone_number_id=settings.whatsapp_phone_number_id,
                app_secret=settings.whatsapp_app_secret,
                verify_token=settings.whatsapp_verify_token,
                graph_version=settings.whatsapp_graph_version,
                allowed_numbers=settings.whatsapp_allowed_numbers,
            )
        )

        now = datetime.now(UTC)
        envelopes = parser_adapter.parse_webhook(payload, received_at=now, epoch="demo")
        processed = 0
        deduplicated = 0

        for env in envelopes:
            if not inbox_store.record_if_new(env):
                deduplicated += 1
                continue
            processed += 1
            await _handle_envelope(
                env,
                settings=settings,
                voice_adapter=voice_adapter,
                channel_adapter=channel_adapter,
                media_adapter=parser_adapter,
                echo_store=echo_store,
                now=now,
            )

        return {"ok": True, "processed": processed, "deduplicated": deduplicated}

    return router


async def _send_reply(
    channel_adapter: ChannelPort,
    envelope: InboundEnvelope,
    text: str,
) -> None:
    if not envelope.reply_target:
        return
    outbound = OutboundMessage(
        outbox_id=f"out_{uuid.uuid4().hex[:12]}",
        dedupe_key=f"reply:{envelope.provider_event_id}",
        recipient_ref=envelope.reply_target,
        kind="TEXT",
        text=text,
        correlation_id=envelope.correlation_id,
        epoch=envelope.epoch,
    )
    await channel_adapter.send(outbound)


async def _handle_envelope(
    envelope: InboundEnvelope,
    *,
    settings: Any,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    media_adapter: WhatsAppCloudAdapter,
    echo_store: VoiceEchoStore,
    now: datetime,
) -> None:
    if envelope.event_kind == InboundEventKind.DELIVERY_STATUS:
        return

    if envelope.event_kind == InboundEventKind.AUDIO:
        if not settings.voice_enabled:
            await _send_reply(
                channel_adapter,
                envelope,
                "El procesamiento de audio está desactivado. Responde por texto (ej: SI A, NO A, ESTADO).",
            )
            return

        if not envelope.media_ref:
            await _send_reply(
                channel_adapter,
                envelope,
                "No pudimos leer tu nota de voz. Responde por texto con el código de faena (ej: SI A).",
            )
            return

        try:
            audio_bytes, mime_type = await media_adapter.fetch_media(envelope.media_ref)
        except MediaDownloadError as exc:
            logger.warning("Fallo descargando audio de WhatsApp (%s)", exc.error_code)
            await _send_reply(
                channel_adapter,
                envelope,
                "No pudimos procesar tu nota de voz. Por favor responde por texto (ej: SI A, NO A, CANCELAR A).",
            )
            return

        stt = await voice_adapter.transcribe(
            TranscribeInput(
                audio_bytes=audio_bytes,
                mime_type=mime_type or envelope.media_mime,
                locale="spa",
            )
        )
        if stt.status != "OK" or not stt.transcript:
            await _send_reply(
                channel_adapter,
                envelope,
                "No pudimos transcribir tu audio en este momento. Responde por texto (ej: SI A, NO A, ESTADO).",
            )
            return

        orchestrator = VoiceCommandOrchestrator(
            echo_store,
            echo_ttl_seconds=settings.voice_echo_ttl_seconds,
        )
        echo_result = orchestrator.handle_transcript(
            subject_ref=envelope.channel_subject_ref,
            transcript=stt.transcript,
            source_event_id=envelope.provider_event_id,
            now=now,
        )
        await _send_reply(channel_adapter, envelope, echo_result.reply_text)
        return

    # TEXT o BUTTON: primero verificar si responde a un eco de voz pendiente.
    active_pending = echo_store.get_active_for_subject(envelope.channel_subject_ref, now=now)
    parsed = parse_deterministic_command(
        envelope.text or "",
        allow_echo_shortcut=active_pending is not None,
    )

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CONFIRM:
        resolved = echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CONFIRMED",
            now=now,
        )
        if resolved and resolved.status == "CONFIRMED":
            await _send_reply(
                channel_adapter,
                envelope,
                f"Confirmación escrita recibida para '{resolved.summary_text}'. "
                "Registrada para validación en el núcleo de cupos.",
            )
        else:
            await _send_reply(
                channel_adapter,
                envelope,
                "La confirmación de tu audio venció. Envíalo nuevamente o responde por texto (ej: SI A).",
            )
        return

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CANCEL:
        echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CANCELLED",
            now=now,
        )
        await _send_reply(
            channel_adapter,
            envelope,
            "Acción por audio cancelada. No se realizaron cambios.",
        )
        return

    if parsed.kind == CommandKind.HELP:
        await _send_reply(
            channel_adapter,
            envelope,
            "Comandos válidos: SI <codigo>, NO <codigo>, CANCELAR <codigo>, SI CANCELO <codigo>, ESTADO.",
        )
        return

    if parsed.requires_clarification:
        await _send_reply(
            channel_adapter,
            envelope,
            "No entendí el comando de forma inequívoca. Usa el código de faena (ej: SI A, NO A, CANCELAR A).",
        )
        return

    await _send_reply(
        channel_adapter,
        envelope,
        f"Recibimos tu instrucción '{parsed.command_label()}'. "
        "El estado oficial de cupo se confirmará cuando el núcleo procese tu solicitud.",
    )
