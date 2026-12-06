"""Adaptador interno de voz con ElevenLabs bajo ADR 0003 D23.

Reglas invariantes:
- ``VOICE_ENABLED`` apagado por defecto; nunca se monta ``/api/voice/*`` ni ``/static/audio``.
- Procesamiento estrictamente en memoria (``save_to_disk=False`` siempre).
- Nunca registrar transcripciones crudas ni claves API en logs.
- Degradación controlada a texto (``fallback_mode="text"``) ante cualquier fallo del proveedor.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from voice.client import ElevenLabsClient
from voice.config import VoiceSettings, get_voice_settings
from voice.service import asynthesize_speech, atranscribe_audio
from yunta.integrations.contracts import (
    CapabilityReport,
    CapabilityStatus,
    SynthesizeInput,
    SynthesizeResult,
    TranscribeInput,
    TranscribeResult,
    VoicePort,
)

if TYPE_CHECKING:
    from yunta.config import Settings

logger = logging.getLogger("yunta.integrations.voice")


def build_canonical_offer_tts_text(
    *,
    faena_code: str,
    date_label: str,
    time_window: str,
    pay_text: str,
    location_label: str,
    cutoff_label: str,
) -> str:
    """Construye un guion TTS controlado desde condiciones validadas (anti-A08)."""
    code = faena_code.strip().upper()
    if not code:
        raise ValueError("faena_code es obligatorio para el texto canonico de oferta.")
    return (
        f"Oferta faena {code}. "
        f"Fecha {date_label.strip()}, horario {time_window.strip()}. "
        f"Pago declarado {pay_text.strip()}. "
        f"Punto de encuentro {location_label.strip()}. "
        f"Para confirmar responde SI {code} por texto antes de las {cutoff_label.strip()}."
    )


def build_voice_echo_message(command_label: str, ttl_minutes: int) -> str:
    """Construye el eco escrito obligatorio antes de confirmar cualquier acción por audio (D23)."""
    mins = max(1, ttl_minutes)
    return (
        f"Entendí: {command_label}. "
        f"Responde 1 para confirmar o 2 para cancelar (vence en {mins} min)."
    )


class DisabledVoiceAdapter:
    """Adaptador por defecto cuando VOICE_ENABLED=false (ADR 0003 D23)."""

    async def transcribe(self, request: TranscribeInput) -> TranscribeResult:
        return TranscribeResult(
            status="DISABLED",
            transcript=None,
            error_code="voice_disabled",
            fallback_mode="text",
        )

    async def synthesize(self, request: SynthesizeInput) -> SynthesizeResult:
        return SynthesizeResult(
            status="DISABLED",
            audio_bytes=None,
            size_bytes=0,
            error_code="voice_disabled",
            fallback_mode="text",
        )

    async def capability_report(self, *, verify_provider: bool = False) -> CapabilityReport:
        return CapabilityReport(
            name="voice",
            status=CapabilityStatus.DISABLED,
            mode="disabled",
            reason_code="voice_flag_disabled",
            checked_at=datetime.now(UTC),
            details={"voice_enabled": False, "provider": "elevenlabs"},
        )


class ElevenLabsVoiceAdapter:
    """Adaptador interno que envuelve ``voice.service`` en memoria sin exponer endpoints HTTP."""

    def __init__(
        self,
        *,
        voice_settings: VoiceSettings | None = None,
        client: ElevenLabsClient | None = None,
    ) -> None:
        self._settings = voice_settings or get_voice_settings(reload_dotenv=False)
        self._client = client

    async def transcribe(self, request: TranscribeInput) -> TranscribeResult:
        if not request.audio_bytes:
            return TranscribeResult(
                status="FAILED",
                error_code="empty_audio",
                fallback_mode="text",
            )
        if len(request.audio_bytes) > request.max_bytes:
            return TranscribeResult(
                status="FAILED",
                error_code="file_too_large",
                fallback_mode="text",
            )

        scoped = VoiceSettings(
            api_key=self._settings.api_key,
            base_url=self._settings.base_url,
            default_voice_id=self._settings.default_voice_id,
            default_tts_model=self._settings.default_tts_model,
            default_stt_model=self._settings.default_stt_model,
            default_stt_language=self._settings.default_stt_language,
            default_tts_language=self._settings.default_tts_language,
            audio_dir=self._settings.audio_dir,
            audio_url_prefix=self._settings.audio_url_prefix,
            timeout_seconds=self._settings.timeout_seconds,
            max_audio_size_bytes=min(self._settings.max_audio_size_bytes, request.max_bytes),
        )
        result = await atranscribe_audio(
            request.audio_bytes,
            filename=request.filename,
            content_type=request.mime_type,
            language_code=request.locale,
            settings=scoped,
            client=self._client,
        )
        if result.ok and result.text:
            logger.info(
                "STT completado en memoria (model=%s, bytes=%d, words=%d)",
                result.model_id,
                result.audio_size_bytes,
                result.words_count,
            )
            return TranscribeResult(
                status="OK",
                transcript=result.text,
                language_code=result.language_code,
                confidence=result.language_probability,
                error_code=None,
                fallback_mode="text",
            )

        logger.warning(
            "STT degradado a texto (error_code=%s, bytes=%d)",
            result.error_code,
            result.audio_size_bytes,
        )
        status = "EMPTY" if result.error_code == "empty_transcript" else "FAILED"
        return TranscribeResult(
            status=status,
            transcript=None,
            language_code=result.language_code,
            error_code=result.error_code or "stt_failed",
            fallback_mode="text",
        )

    async def synthesize(self, request: SynthesizeInput) -> SynthesizeResult:
        # Invariante D23: save_to_disk=False siempre; nunca escribir audio a disco.
        result = await asynthesize_speech(
            request.text,
            voice_id=request.voice_id,
            language_code=request.locale,
            output_format=request.output_format,
            save_to_disk=False,
            settings=self._settings,
            client=self._client,
        )
        if result.ok and result.audio_bytes:
            logger.info(
                "TTS completado en memoria (model=%s, format=%s, bytes=%d)",
                result.model_id,
                result.format,
                result.size_bytes,
            )
            return SynthesizeResult(
                status="OK",
                audio_bytes=result.audio_bytes,
                content_type=result.content_type,
                size_bytes=result.size_bytes,
                error_code=None,
                fallback_mode="text",
            )

        logger.warning("TTS degradado a texto (error_code=%s)", result.error_code)
        return SynthesizeResult(
            status="FAILED",
            audio_bytes=None,
            content_type=None,
            size_bytes=0,
            error_code=result.error_code or "tts_failed",
            fallback_mode="text",
        )

    async def capability_report(self, *, verify_provider: bool = False) -> CapabilityReport:
        now = datetime.now(UTC)
        details: dict[str, str | bool | int | None] = {
            "voice_enabled": True,
            "provider": "elevenlabs",
            "api_key_configured": self._settings.api_key_configured,
            "stt_model": self._settings.default_stt_model,
            "tts_model": self._settings.default_tts_model,
            "save_to_disk": False,
        }
        if not self._settings.api_key_configured:
            return CapabilityReport(
                name="voice",
                status=CapabilityStatus.DEGRADED,
                mode="elevenlabs_library",
                reason_code="missing_api_key",
                checked_at=now,
                details=details,
            )

        if not verify_provider:
            return CapabilityReport(
                name="voice",
                status=CapabilityStatus.LIVE_UNVERIFIED,
                mode="elevenlabs_library",
                reason_code="configured_not_probed",
                checked_at=now,
                details=details,
            )

        el_client = self._client or ElevenLabsClient(self._settings)
        reachable, detail = await el_client.acheck_connection()
        details["api_reachable"] = reachable
        if reachable:
            return CapabilityReport(
                name="voice",
                status=CapabilityStatus.LIVE_TESTED,
                mode="elevenlabs_library",
                reason_code="provider_reachable",
                checked_at=now,
                details=details,
            )
        return CapabilityReport(
            name="voice",
            status=CapabilityStatus.DEGRADED,
            mode="elevenlabs_library",
            reason_code="provider_unreachable",
            checked_at=now,
            details={**details, "probe_error": (detail or "unknown")[:120]},
        )


def build_voice_adapter(
    settings: Settings,
    *,
    voice_settings: VoiceSettings | None = None,
    client: ElevenLabsClient | None = None,
) -> VoicePort:
    """Construye el adaptador de voz respetando el interruptor VOICE_ENABLED (D23)."""
    if not settings.voice_enabled:
        return DisabledVoiceAdapter()
    return ElevenLabsVoiceAdapter(voice_settings=voice_settings, client=client)
