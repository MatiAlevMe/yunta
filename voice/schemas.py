"""Esquemas Pydantic de entrada, salida y fallback para el modulo /voice."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class TranscriptionResult(BaseModel):
    """Resultado estructurado de Speech-to-Text (STT)."""

    ok: bool
    text: str = ""
    language_code: Optional[str] = None
    language_probability: Optional[float] = None
    model_id: str
    filename: Optional[str] = None
    content_type: Optional[str] = None
    audio_size_bytes: int = 0
    words_count: int = 0
    duration_seconds: Optional[float] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    fallback_mode: Optional[str] = None


class SynthesizeRequest(BaseModel):
    """Payload REST para convertir texto de faena o respuesta en audio."""

    text: str = Field(..., min_length=1, max_length=5000)
    voice_id: Optional[str] = None
    model_id: Optional[str] = None
    language_code: Optional[str] = None
    output_format: Literal["mp3", "ogg", "opus"] = "mp3"
    save_to_disk: bool = True
    filename_prefix: Optional[str] = None
    stability: float = Field(default=0.5, ge=0.0, le=1.0)
    similarity_boost: float = Field(default=0.75, ge=0.0, le=1.0)


class SynthesisResult(BaseModel):
    """Resultado estructurado de Text-to-Speech (TTS)."""

    ok: bool
    text: str
    voice_id: str
    model_id: str
    format: str
    elevenlabs_output_format: str
    content_type: str
    size_bytes: int = 0
    file_path: Optional[str] = None
    audio_url: Optional[str] = None
    audio_bytes: Optional[bytes] = Field(default=None, exclude=True)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    fallback_mode: Optional[str] = None


class VoiceHealthResponse(BaseModel):
    """Estado de salud del modulo /voice y capacidades locales."""

    status: Literal["ok", "degraded"]
    provider: str = "elevenlabs"
    api_key_configured: bool
    stt_model: str
    tts_model: str
    default_voice_id: str
    audio_dir: str
    ffmpeg_available: bool
    supported_input_formats: list[str]
    supported_output_formats: list[str]
    api_reachable: Optional[bool] = None
    detail: Optional[str] = None
