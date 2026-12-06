"""Servicio de retransmisión bidireccional voz/texto (ej. contratista es <-> trabajador ht)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from yunta.integrations.contracts import (
    ChannelPort,
    OutboundMessage,
    SendResult,
    SynthesizeInput,
    TranscribeInput,
    VoicePort,
)
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationInput,
    TranslationPort,
    normalize_language_code,
)


class RelayResult(BaseModel):
    """Resultado trazable de una retransmisión bidireccional entre dos idiomas."""

    model_config = ConfigDict(extra="forbid")

    source_language: str
    target_language: str
    original_text: str | None = None
    translated_text: str | None = None
    translation_status: Literal["OK", "UNCHANGED", "UNAVAILABLE", "FAILED"]
    text_send_result: SendResult | None = None
    audio_send_result: SendResult | None = None
    tts_status: Literal["OK", "DISABLED", "FAILED", "SKIPPED"] = "SKIPPED"
    error_code: str | None = None


class BidirectionalRelayService:
    """Orquesta STT auto-detect -> traducción -> texto y TTS opcional en memoria (D23)."""

    def __init__(
        self,
        *,
        voice_adapter: VoicePort,
        channel_adapter: ChannelPort,
        translator: TranslationPort,
        lang_store: LanguagePreferenceStore,
    ) -> None:
        self._voice = voice_adapter
        self._channel = channel_adapter
        self._translator = translator
        self._lang_store = lang_store

    async def relay_message(
        self,
        *,
        sender_ref: str,
        recipient_ref: str,
        recipient_reply_target: str,
        correlation_id: str,
        text: str | None = None,
        audio_bytes: bytes | None = None,
        audio_mime: str | None = None,
        source_language_hint: str | None = None,
        include_audio_reply: bool = False,
        epoch: str = "demo",
        now: datetime | None = None,
    ) -> RelayResult:
        current = now or datetime.now(UTC)
        source_text = (text or "").strip()
        detected_lang: str | None = normalize_language_code(source_language_hint)

        if audio_bytes is not None and not source_text:
            stt = await self._voice.transcribe(
                TranscribeInput(
                    audio_bytes=audio_bytes,
                    mime_type=audio_mime or "audio/ogg",
                    locale=source_language_hint,
                )
            )
            if stt.status != "OK" or not stt.transcript:
                src_fallback = self._lang_store.get_preference(sender_ref, default="es")
                tgt_fallback = self._lang_store.get_preference(recipient_ref, default="es")
                return RelayResult(
                    source_language=src_fallback,
                    target_language=tgt_fallback,
                    translation_status="FAILED",
                    error_code=stt.error_code or "stt_failed",
                )
            source_text = stt.transcript.strip()
            detected_lang = normalize_language_code(stt.language_code) or detected_lang
            if detected_lang:
                self._lang_store.record_detected_language(sender_ref, detected_lang, now=current)

        source_lang = detected_lang or self._lang_store.get_preference(sender_ref, default="es")
        target_lang = self._lang_store.get_preference(recipient_ref, default="es")

        if not source_text:
            return RelayResult(
                source_language=source_lang,
                target_language=target_lang,
                translation_status="FAILED",
                error_code="empty_message",
            )

        translation = await self._translator.translate(
            TranslationInput(
                text=source_text,
                source_language=source_lang,
                target_language=target_lang,
            )
        )
        if translation.status not in {"OK", "UNCHANGED"} or not translation.translated_text:
            return RelayResult(
                source_language=source_lang,
                target_language=target_lang,
                original_text=source_text,
                translated_text=None,
                translation_status=translation.status,
                error_code=translation.error_code,
            )

        delivered_text = translation.translated_text
        text_result = await self._channel.send(
            OutboundMessage(
                outbox_id=f"out_txt_{uuid.uuid4().hex[:10]}",
                dedupe_key=f"relay_txt:{correlation_id}:{recipient_ref}",
                recipient_ref=recipient_reply_target,
                kind="TEXT",
                text=delivered_text,
                locale=target_lang,
                correlation_id=correlation_id,
                epoch=epoch,
            )
        )

        audio_result: SendResult | None = None
        tts_status: Literal["OK", "DISABLED", "FAILED", "SKIPPED"] = "SKIPPED"
        if include_audio_reply:
            tts = await self._voice.synthesize(
                SynthesizeInput(
                    text=delivered_text,
                    locale=target_lang,
                    output_format="ogg",
                )
            )
            tts_status = tts.status
            if tts.status == "OK" and tts.audio_bytes:
                audio_result = await self._channel.send(
                    OutboundMessage(
                        outbox_id=f"out_aud_{uuid.uuid4().hex[:10]}",
                        dedupe_key=f"relay_aud:{correlation_id}:{recipient_ref}",
                        recipient_ref=recipient_reply_target,
                        kind="AUDIO",
                        audio_bytes=tts.audio_bytes,
                        audio_mime=tts.content_type or "audio/ogg",
                        locale=target_lang,
                        correlation_id=correlation_id,
                        epoch=epoch,
                    )
                )

        return RelayResult(
            source_language=source_lang,
            target_language=target_lang,
            original_text=source_text,
            translated_text=delivered_text,
            translation_status=translation.status,
            text_send_result=text_result,
            audio_send_result=audio_result,
            tts_status=tts_status,
        )
