"""Contratos estrictos y puertos tipados para integraciones de canal y voz (INTEGRACION_BACKEND §9)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class CapabilityStatus(StrEnum):
    DISABLED = "DISABLED"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    MOCK = "MOCK"
    LIVE_UNVERIFIED = "LIVE_UNVERIFIED"
    LIVE_TESTED = "LIVE_TESTED"
    DEGRADED = "DEGRADED"


class CapabilityReport(BaseModel):
    """Estado estructurado y sin secretos de una capacidad o proveedor externo."""

    model_config = ConfigDict(extra="forbid")

    name: str
    status: CapabilityStatus
    mode: str
    reason_code: str
    checked_at: datetime
    details: dict[str, str | bool | int | None] = Field(default_factory=dict)


class DeliveryState(StrEnum):
    PREPARED = "PREPARED"
    SUBMITTED = "SUBMITTED"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    READ = "READ"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class InboundEventKind(StrEnum):
    TEXT = "TEXT"
    AUDIO = "AUDIO"
    BUTTON = "BUTTON"
    DELIVERY_STATUS = "DELIVERY_STATUS"


class InboundEnvelope(BaseModel):
    """Evento externo normalizado después de validar la firma del proveedor."""

    model_config = ConfigDict(extra="forbid")

    provider: str
    provider_event_id: str = Field(..., min_length=1, max_length=256)
    channel_subject_ref: str = Field(..., min_length=1, max_length=128)
    reply_target: str | None = Field(default=None, exclude=True)
    event_kind: InboundEventKind
    received_at: datetime
    provider_occurred_at: datetime | None = None
    text: str | None = Field(default=None, max_length=4000)
    media_ref: str | None = Field(default=None, max_length=256)
    media_mime: str | None = Field(default=None, max_length=128)
    reply_context: str | None = Field(default=None, max_length=256)
    delivery_status: DeliveryState | None = None
    correlation_id: str = Field(..., min_length=1, max_length=128)
    epoch: str = Field(default="demo", min_length=1, max_length=64)


class OutboundMessage(BaseModel):
    """Mensaje saliente preparado por el servidor para despacho después del commit."""

    model_config = ConfigDict(extra="forbid")

    outbox_id: str = Field(..., min_length=1, max_length=128)
    dedupe_key: str = Field(..., min_length=1, max_length=256)
    recipient_ref: str = Field(..., min_length=1, max_length=128)
    kind: Literal["TEXT", "AUDIO", "BUTTONS"] = "TEXT"
    text: str | None = Field(default=None, max_length=4000)
    buttons: list[tuple[str, str]] = Field(default_factory=list, max_length=3)
    audio_bytes: bytes | None = Field(default=None, exclude=True)
    audio_mime: str | None = Field(default=None, max_length=128)
    locale: str = Field(default="es-CL", max_length=16)
    offer_id: str | None = Field(default=None, max_length=128)
    terms_version: int | None = None
    correlation_id: str = Field(..., min_length=1, max_length=128)
    epoch: str = Field(default="demo", min_length=1, max_length=64)
    expires_at: datetime | None = None


class SendResult(BaseModel):
    """Resultado honesto de despacho de canal; nunca equivale a aceptación."""

    model_config = ConfigDict(extra="forbid")

    provider_message_id: str | None = None
    status: Literal["SUBMITTED", "FAILED", "UNKNOWN"]
    retryable: bool = False
    error_code: str | None = None
    checked_at: datetime
    provenance: Literal["synthetic", "live"] = "live"


class TranscribeInput(BaseModel):
    """Entrada en memoria para STT (sin ruta en disco ni persistencia de audio).

    ``locale=None`` activa la detección automática de idioma en ElevenLabs Scribe.
    """

    model_config = ConfigDict(extra="forbid")

    audio_bytes: bytes = Field(..., exclude=True)
    filename: str | None = Field(default=None, max_length=128)
    mime_type: str | None = Field(default=None, max_length=128)
    locale: str | None = Field(default=None, max_length=16)
    max_bytes: int = Field(default=10 * 1024 * 1024, gt=0, le=25 * 1024 * 1024)


class TranscribeResult(BaseModel):
    """Resultado controlado de STT con degradación explícita a texto."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["OK", "DISABLED", "FAILED", "EMPTY"]
    transcript: str | None = None
    language_code: str | None = None
    confidence: float | None = None
    error_code: str | None = None
    fallback_mode: Literal["text"] = "text"


class SynthesizeInput(BaseModel):
    """Entrada validada para TTS en memoria (save_to_disk=False siempre).

    ``locale=None`` deja que ``eleven_v3`` detecte el idioma del texto (ej. español o criollo haitiano).
    """

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=1500)
    locale: str | None = Field(default=None, max_length=16)
    output_format: Literal["ogg", "opus", "mp3"] = "ogg"
    voice_id: str | None = Field(default=None, max_length=128)


class SynthesizeResult(BaseModel):
    """Resultado controlado de TTS estrictamente en memoria."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["OK", "DISABLED", "FAILED"]
    audio_bytes: bytes | None = Field(default=None, exclude=True)
    content_type: str | None = None
    size_bytes: int = 0
    error_code: str | None = None
    fallback_mode: Literal["text"] = "text"


class VoicePort(Protocol):
    """Puerto asíncrono de voz (ADR 0003 D23)."""

    async def transcribe(self, request: TranscribeInput) -> TranscribeResult: ...

    async def synthesize(self, request: SynthesizeInput) -> SynthesizeResult: ...

    async def capability_report(self, *, verify_provider: bool = False) -> CapabilityReport: ...


class ChannelPort(Protocol):
    """Puerto asíncrono de mensajería (WhatsApp Cloud API o canal simulado)."""

    async def send(self, message: OutboundMessage) -> SendResult: ...

    def capability_report(self) -> CapabilityReport: ...
