"""Configuracion del modulo de voz (/voice) cargada desde variables de entorno."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - entornos slim/Docker usan variables de entorno nativas
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False


def _normalize_url_prefix(prefix: str) -> str:
    cleaned = (prefix or "/static/audio").strip()
    if not cleaned.startswith("/"):
        cleaned = f"/{cleaned}"
    return cleaned.rstrip("/") or "/static/audio"


def _parse_float(value: str | None, default: float) -> float:
    if not value:
        return default
    try:
        parsed = float(value)
        return parsed if parsed > 0 else default
    except ValueError:
        return default


def _parse_int(value: str | None, default: int) -> int:
    if not value:
        return default
    try:
        parsed = int(value)
        return parsed if parsed > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class VoiceSettings:
    """Parametros de configuracion para STT y TTS con ElevenLabs."""

    api_key: str
    base_url: str = "https://api.elevenlabs.io"
    default_voice_id: str = "EXAVITQu4vr4xnSDxMaL"
    default_tts_model: str = "eleven_flash_v2_5"
    default_stt_model: str = "scribe_v1"
    default_stt_language: str = "spa"
    default_tts_language: str = "es"
    audio_dir: Path = Path("static/audio")
    audio_url_prefix: str = "/static/audio"
    timeout_seconds: float = 30.0
    max_audio_size_bytes: int = 25 * 1024 * 1024

    @property
    def api_key_configured(self) -> bool:
        """Indica si hay una clave no vacia configurada sin exponer su valor."""
        return bool(self.api_key and self.api_key != "tu_api_key_aqui")


def get_voice_settings(*, reload_dotenv: bool = True) -> VoiceSettings:
    """Lee la configuracion del modulo desde .env y variables de entorno."""
    if reload_dotenv:
        load_dotenv(override=False)

    return VoiceSettings(
        api_key=os.getenv("ELEVENLABS_API_KEY", "").strip(),
        base_url=os.getenv("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io").strip().rstrip("/"),
        default_voice_id=os.getenv("ELEVENLABS_VOICE_ID", "EXAVITQu4vr4xnSDxMaL").strip(),
        default_tts_model=os.getenv("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5").strip(),
        default_stt_model=os.getenv("ELEVENLABS_STT_MODEL", "scribe_v1").strip(),
        default_stt_language=os.getenv("ELEVENLABS_STT_LANGUAGE", "spa").strip(),
        default_tts_language=os.getenv("ELEVENLABS_TTS_LANGUAGE", "es").strip(),
        audio_dir=Path(os.getenv("VOICE_AUDIO_DIR", "static/audio").strip() or "static/audio"),
        audio_url_prefix=_normalize_url_prefix(os.getenv("VOICE_AUDIO_URL_PREFIX", "/static/audio")),
        timeout_seconds=_parse_float(os.getenv("VOICE_TIMEOUT_SECONDS"), 30.0),
        max_audio_size_bytes=_parse_int(os.getenv("VOICE_MAX_AUDIO_SIZE_BYTES"), 25 * 1024 * 1024),
    )
