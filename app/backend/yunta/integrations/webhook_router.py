"""Router HTTP autorizado de canales y capacidades (GET/POST /api/webhooks/whatsapp y /api/capabilities).

Invariante ADR 0003 D23:
- Nunca expone ``/api/voice/*`` ni ``/static/audio``.
- El webhook valida ``X-Hub-Signature-256`` antes de parsear o descargar multimedia.
- Ningún audio confirma ni cancela un cupo directamente: siempre responde con eco escrito.
- Auto-detección de idioma en STT (Scribe v2) y retransmisión bidireccional (es <-> ht).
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
from yunta.integrations.relay import BidirectionalRelayService
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationPort,
    language_display_name,
    normalize_language_code,
    render_system_message,
)
from yunta.integrations.whatsapp import (
    ChannelInboxStore,
    MediaDownloadError,
    WhatsAppCloudAdapter,
    mask_subject_ref,
    normalize_phone,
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
        translator: TranslationPort = request.app.state.translator
        cached_voice = getattr(request.app.state, "voice_capability_cached", None)
        voice_report = cached_voice or await voice_adapter.capability_report(verify_provider=False)
        channel_report = channel_adapter.capability_report()
        translation_report = translator.capability_report()
        return {
            "voice": voice_report.model_dump(mode="json"),
            "channel": channel_report.model_dump(mode="json"),
            "translation": translation_report.model_dump(mode="json"),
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
        translator: TranslationPort = request.app.state.translator
        inbox_store: ChannelInboxStore = request.app.state.inbox_store
        echo_store: VoiceEchoStore = request.app.state.echo_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store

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
                translator=translator,
                media_adapter=parser_adapter,
                echo_store=echo_store,
                lang_store=lang_store,
                now=now,
            )

        return {"ok": True, "processed": processed, "deduplicated": deduplicated}

    return router


async def _send_reply(
    channel_adapter: ChannelPort,
    envelope: InboundEnvelope,
    text: str,
    *,
    locale: str = "es",
) -> None:
    if not envelope.reply_target:
        return
    outbound = OutboundMessage(
        outbox_id=f"out_{uuid.uuid4().hex[:12]}",
        dedupe_key=f"reply:{envelope.provider_event_id}",
        recipient_ref=envelope.reply_target,
        kind="TEXT",
        text=text,
        locale=locale,
        correlation_id=envelope.correlation_id,
        epoch=envelope.epoch,
    )
    await channel_adapter.send(outbound)


def _resolve_counterpart_target(settings: Any, sender_phone: str | None) -> tuple[str, str] | None:
    """Si hay contratista configurado para demo bidireccional, resuelve (recipient_ref, phone)."""
    contractor_phone = normalize_phone(getattr(settings, "whatsapp_contractor_number", ""))
    clean_sender = normalize_phone(sender_phone or "")
    if not contractor_phone or not clean_sender:
        return None
    if clean_sender != contractor_phone:
        return mask_subject_ref(contractor_phone), contractor_phone
    # Si quien escribe es el contratista, busca el primer trabajador autorizado distinto en allowlist.
    for candidate in getattr(settings, "whatsapp_allowed_numbers", ()):
        clean_cand = normalize_phone(candidate)
        if clean_cand and clean_cand != contractor_phone:
            return mask_subject_ref(clean_cand), clean_cand
    return None


async def _try_bidirectional_relay(
    envelope: InboundEnvelope,
    *,
    text: str,
    sender_lang: str,
    settings: Any,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    translator: TranslationPort,
    lang_store: LanguagePreferenceStore,
    now: datetime,
) -> bool:
    """Retransmite un mensaje libre traducido a la contraparte si está configurada."""
    counterpart = _resolve_counterpart_target(settings, envelope.reply_target)
    if counterpart is None:
        return False
    recipient_ref, recipient_phone = counterpart
    relay = BidirectionalRelayService(
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
        translator=translator,
        lang_store=lang_store,
    )
    res = await relay.relay_message(
        sender_ref=envelope.channel_subject_ref,
        recipient_ref=recipient_ref,
        recipient_reply_target=recipient_phone,
        correlation_id=envelope.correlation_id,
        text=text,
        source_language_hint=sender_lang,
        include_audio_reply=bool(settings.voice_enabled and settings.voice_tts_reply_enabled),
        epoch=envelope.epoch,
        now=now,
    )
    if res.translation_status in {"OK", "UNCHANGED"}:
        target_name = language_display_name(res.target_language, in_language=sender_lang)
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("relay_sent", language=sender_lang, lang_name=target_name),
            locale=sender_lang,
        )
        return True
    await _send_reply(
        channel_adapter,
        envelope,
        render_system_message("translation_unavailable", language=sender_lang),
        locale=sender_lang,
    )
    return True


async def _handle_envelope(
    envelope: InboundEnvelope,
    *,
    settings: Any,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    translator: TranslationPort,
    media_adapter: WhatsAppCloudAdapter,
    echo_store: VoiceEchoStore,
    lang_store: LanguagePreferenceStore,
    now: datetime,
) -> None:
    if envelope.event_kind == InboundEventKind.DELIVERY_STATUS:
        return

    default_lang = normalize_language_code(getattr(settings, "whatsapp_worker_default_language", "es")) or "es"
    sender_lang = lang_store.get_preference(envelope.channel_subject_ref, default=default_lang)

    if envelope.event_kind == InboundEventKind.AUDIO:
        if not settings.voice_enabled:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("voice_disabled", language=sender_lang),
                locale=sender_lang,
            )
            return

        if not envelope.media_ref:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("audio_read_error", language=sender_lang),
                locale=sender_lang,
            )
            return

        try:
            audio_bytes, mime_type = await media_adapter.fetch_media(envelope.media_ref)
        except MediaDownloadError as exc:
            logger.warning("Fallo descargando audio de WhatsApp (%s)", exc.error_code)
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("audio_read_error", language=sender_lang),
                locale=sender_lang,
            )
            return

        # locale=None activa la detección automática de idioma en ElevenLabs Scribe v2.
        stt = await voice_adapter.transcribe(
            TranscribeInput(
                audio_bytes=audio_bytes,
                mime_type=mime_type or envelope.media_mime,
                locale=None,
            )
        )
        if stt.status != "OK" or not stt.transcript:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("stt_failed", language=sender_lang),
                locale=sender_lang,
            )
            return

        sender_lang = lang_store.record_detected_language(
            envelope.channel_subject_ref,
            stt.language_code,
            default=sender_lang,
            now=now,
        )
        parsed = parse_deterministic_command(stt.transcript, allow_echo_shortcut=False)

        if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
            saved_lang = lang_store.set_preference(
                envelope.channel_subject_ref,
                parsed.target_language,
                explicit=True,
                now=now,
            )
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message(
                    "language_updated",
                    language=saved_lang,
                    lang_name=language_display_name(saved_lang, in_language=saved_lang),
                ),
                locale=saved_lang,
            )
            return

        actionable = {
            CommandKind.ACCEPT,
            CommandKind.DECLINE,
            CommandKind.CANCEL_REQUEST,
            CommandKind.CANCEL_CONFIRM,
            CommandKind.STATUS,
        }
        if parsed.kind in actionable:
            orchestrator = VoiceCommandOrchestrator(
                echo_store,
                echo_ttl_seconds=settings.voice_echo_ttl_seconds,
            )
            echo_result = orchestrator.handle_transcript(
                subject_ref=envelope.channel_subject_ref,
                transcript=stt.transcript,
                source_event_id=envelope.provider_event_id,
                language=sender_lang,
                now=now,
            )
            await _send_reply(channel_adapter, envelope, echo_result.reply_text, locale=sender_lang)
            return

        if parsed.kind == CommandKind.UNKNOWN:
            relayed = await _try_bidirectional_relay(
                envelope,
                text=stt.transcript,
                sender_lang=sender_lang,
                settings=settings,
                voice_adapter=voice_adapter,
                channel_adapter=channel_adapter,
                translator=translator,
                lang_store=lang_store,
                now=now,
            )
            if relayed:
                return

        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("audio_unclear", language=sender_lang),
            locale=sender_lang,
        )
        return

    # TEXT o BUTTON: primero verificar si responde a un eco de voz pendiente.
    active_pending = echo_store.get_active_for_subject(envelope.channel_subject_ref, now=now)
    parsed = parse_deterministic_command(
        envelope.text or "",
        allow_echo_shortcut=active_pending is not None,
    )

    if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
        saved_lang = lang_store.set_preference(
            envelope.channel_subject_ref,
            parsed.target_language,
            explicit=True,
            now=now,
        )
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message(
                "language_updated",
                language=saved_lang,
                lang_name=language_display_name(saved_lang, in_language=saved_lang),
            ),
            locale=saved_lang,
        )
        return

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
                render_system_message(
                    "echo_confirmed",
                    language=sender_lang,
                    summary=resolved.summary_text,
                ),
                locale=sender_lang,
            )
        else:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("echo_expired", language=sender_lang),
                locale=sender_lang,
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
            render_system_message("echo_cancelled", language=sender_lang),
            locale=sender_lang,
        )
        return

    if parsed.kind == CommandKind.HELP:
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("help", language=sender_lang),
            locale=sender_lang,
        )
        return

    if parsed.kind == CommandKind.UNKNOWN and (envelope.text or "").strip():
        relayed = await _try_bidirectional_relay(
            envelope,
            text=(envelope.text or "").strip(),
            sender_lang=sender_lang,
            settings=settings,
            voice_adapter=voice_adapter,
            channel_adapter=channel_adapter,
            translator=translator,
            lang_store=lang_store,
            now=now,
        )
        if relayed:
            return

    if parsed.requires_clarification:
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("clarification", language=sender_lang),
            locale=sender_lang,
        )
        return

    await _send_reply(
        channel_adapter,
        envelope,
        render_system_message(
            "command_received",
            language=sender_lang,
            label=parsed.command_label(language=sender_lang),
        ),
        locale=sender_lang,
    )
