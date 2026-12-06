"""Modulo de voz de Yunta basado en ElevenLabs (STT + TTS)."""

from voice.audio_utils import (
    SUPPORTED_INPUT_EXTENSIONS,
    SUPPORTED_OUTPUT_FORMATS,
    convert_audio_to_ogg_opus,
    is_ffmpeg_available,
)
from voice.client import ElevenLabsClient, ElevenLabsError
from voice.config import VoiceSettings, get_voice_settings
from voice.router import app, create_voice_app, mount_voice_static, router
from voice.schemas import (
    SynthesisResult,
    SynthesizeRequest,
    TranscriptionResult,
    VoiceHealthResponse,
)
from voice.service import (
    asynthesize_speech,
    atranscribe_audio,
    synthesize_speech,
    transcribe_audio,
)

__all__ = [
    "ElevenLabsClient",
    "ElevenLabsError",
    "SUPPORTED_INPUT_EXTENSIONS",
    "SUPPORTED_OUTPUT_FORMATS",
    "SynthesisResult",
    "SynthesizeRequest",
    "TranscriptionResult",
    "VoiceHealthResponse",
    "VoiceSettings",
    "app",
    "asynthesize_speech",
    "atranscribe_audio",
    "convert_audio_to_ogg_opus",
    "create_voice_app",
    "get_voice_settings",
    "is_ffmpeg_available",
    "mount_voice_static",
    "router",
    "synthesize_speech",
    "transcribe_audio",
]
