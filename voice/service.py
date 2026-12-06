"""Capa de servicio reutilizable para STT y TTS en Yunta (/channels y /backend)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from voice.audio_utils import (
    AudioValidationError,
    load_and_validate_audio,
    resolve_elevenlabs_tts_format,
    save_audio_file,
)
from voice.client import ElevenLabsClient, ElevenLabsError
from voice.config import VoiceSettings, get_voice_settings
from voice.schemas import SynthesisResult, TranscriptionResult

logger = logging.getLogger("yunta.voice")


def _normalize_optional_lang(language_code: str | None, default_lang: str) -> str | None:
    """Convierte None, cadena vacía o 'auto' en None para activar auto-detección en ElevenLabs."""
    raw = (language_code if language_code is not None else default_lang).strip()
    if not raw or raw.lower() == "auto":
        return None
    return raw


def _prepare_stt_input(
    audio: bytes | str | Path,
    *,
    filename: str | None,
    content_type: str | None,
    language_code: str | None,
    model_id: str | None,
    settings: VoiceSettings,
) -> tuple[bytes, str, str, str, str | None]:
    audio_bytes, resolved_name, resolved_mime = load_and_validate_audio(
        audio,
        filename=filename,
        content_type=content_type,
        max_size_bytes=settings.max_audio_size_bytes,
    )
    chosen_model = (model_id or settings.default_stt_model).strip()
    chosen_lang = _normalize_optional_lang(language_code, settings.default_stt_language)
    return audio_bytes, resolved_name, resolved_mime, chosen_model, chosen_lang


def _build_stt_success(
    parsed: dict,
    *,
    model_id: str,
    filename: str,
    content_type: str,
    audio_size_bytes: int,
) -> TranscriptionResult:
    text = parsed.get("text", "")
    if not text:
        return TranscriptionResult(
            ok=False,
            text="",
            language_code=parsed.get("language_code"),
            language_probability=parsed.get("language_probability"),
            model_id=model_id,
            filename=filename,
            content_type=content_type,
            audio_size_bytes=audio_size_bytes,
            words_count=parsed.get("words_count", 0),
            duration_seconds=parsed.get("duration_seconds"),
            error_code="empty_transcript",
            error_message="No se detecto voz inteligible en el audio.",
            fallback_mode="text",
        )
    return TranscriptionResult(
        ok=True,
        text=text,
        language_code=parsed.get("language_code"),
        language_probability=parsed.get("language_probability"),
        model_id=model_id,
        filename=filename,
        content_type=content_type,
        audio_size_bytes=audio_size_bytes,
        words_count=parsed.get("words_count", 0),
        duration_seconds=parsed.get("duration_seconds"),
    )


def _build_stt_error(
    error_code: str,
    error_message: str,
    *,
    model_id: str,
    filename: str | None = None,
    content_type: str | None = None,
    audio_size_bytes: int = 0,
) -> TranscriptionResult:
    return TranscriptionResult(
        ok=False,
        text="",
        model_id=model_id,
        filename=filename,
        content_type=content_type,
        audio_size_bytes=audio_size_bytes,
        error_code=error_code,
        error_message=error_message,
        fallback_mode="text",
    )


def _prepare_tts_input(
    text: str,
    *,
    voice_id: str | None,
    model_id: str | None,
    language_code: str | None,
    output_format: str,
    settings: VoiceSettings,
) -> tuple[str, str, str, str | None, str, str, str, str]:
    clean_text = (text or "").strip()
    if not clean_text:
        raise AudioValidationError("empty_text", "El texto para sintetizar no puede estar vacio.")
    elevenlabs_fmt, ext, mime = resolve_elevenlabs_tts_format(output_format)
    chosen_voice = (voice_id or settings.default_voice_id).strip()
    chosen_model = (model_id or settings.default_tts_model).strip()
    chosen_lang = _normalize_optional_lang(language_code, settings.default_tts_language)
    normalized_fmt = output_format.strip().lower().lstrip(".")
    return clean_text, chosen_voice, chosen_model, chosen_lang, normalized_fmt, elevenlabs_fmt, ext, mime


def _build_tts_success(
    audio_bytes: bytes,
    *,
    text: str,
    voice_id: str,
    model_id: str,
    output_format: str,
    elevenlabs_output_format: str,
    extension: str,
    content_type: str,
    save_to_disk: bool,
    filename_prefix: str | None,
    settings: VoiceSettings,
) -> SynthesisResult:
    file_path: str | None = None
    audio_url: str | None = None
    if save_to_disk:
        saved_path, public_url = save_audio_file(
            audio_bytes,
            settings.audio_dir,
            extension,
            url_prefix=settings.audio_url_prefix,
            filename_prefix=filename_prefix,
        )
        file_path = str(saved_path)
        audio_url = public_url

    return SynthesisResult(
        ok=True,
        text=text,
        voice_id=voice_id,
        model_id=model_id,
        format=output_format,
        elevenlabs_output_format=elevenlabs_output_format,
        content_type=content_type,
        size_bytes=len(audio_bytes),
        file_path=file_path,
        audio_url=audio_url,
        audio_bytes=audio_bytes,
    )


def _build_tts_error(
    error_code: str,
    error_message: str,
    *,
    text: str,
    voice_id: str,
    model_id: str,
    output_format: str = "mp3",
    elevenlabs_output_format: str = "mp3_44100_128",
    content_type: str = "audio/mpeg",
) -> SynthesisResult:
    return SynthesisResult(
        ok=False,
        text=text,
        voice_id=voice_id,
        model_id=model_id,
        format=output_format,
        elevenlabs_output_format=elevenlabs_output_format,
        content_type=content_type,
        size_bytes=0,
        error_code=error_code,
        error_message=error_message,
        fallback_mode="text",
    )


def transcribe_audio(
    audio: bytes | str | Path,
    *,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    language_code: Optional[str] = None,
    model_id: Optional[str] = None,
    settings: Optional[VoiceSettings] = None,
    client: Optional[ElevenLabsClient] = None,
) -> TranscriptionResult:
    """Transcribe notas de voz (.ogg, .opus, .mp3, .wav, .m4a) en espanol con ElevenLabs."""
    cfg = settings or get_voice_settings()
    chosen_model = (model_id or cfg.default_stt_model).strip()
    try:
        audio_bytes, resolved_name, resolved_mime, chosen_model, chosen_lang = _prepare_stt_input(
            audio,
            filename=filename,
            content_type=content_type,
            language_code=language_code,
            model_id=model_id,
            settings=cfg,
        )
    except AudioValidationError as exc:
        logger.info("Audio rechazado en STT (%s): %s", exc.error_code, exc.message)
        return _build_stt_error(
            exc.error_code,
            exc.message,
            model_id=chosen_model,
            filename=filename or (Path(audio).name if isinstance(audio, (str, Path)) else None),
            content_type=content_type,
        )

    el_client = client or ElevenLabsClient(cfg)
    try:
        parsed = el_client.transcribe(
            audio_bytes=audio_bytes,
            filename=resolved_name,
            content_type=resolved_mime,
            model_id=chosen_model,
            language_code=chosen_lang,
        )
    except ElevenLabsError as exc:
        return _build_stt_error(
            exc.error_code,
            exc.message,
            model_id=chosen_model,
            filename=resolved_name,
            content_type=resolved_mime,
            audio_size_bytes=len(audio_bytes),
        )

    return _build_stt_success(
        parsed,
        model_id=chosen_model,
        filename=resolved_name,
        content_type=resolved_mime,
        audio_size_bytes=len(audio_bytes),
    )


async def atranscribe_audio(
    audio: bytes | str | Path,
    *,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    language_code: Optional[str] = None,
    model_id: Optional[str] = None,
    settings: Optional[VoiceSettings] = None,
    client: Optional[ElevenLabsClient] = None,
) -> TranscriptionResult:
    """Version asincrona de transcribe_audio para endpoints FastAPI y canales async."""
    cfg = settings or get_voice_settings()
    chosen_model = (model_id or cfg.default_stt_model).strip()
    try:
        audio_bytes, resolved_name, resolved_mime, chosen_model, chosen_lang = _prepare_stt_input(
            audio,
            filename=filename,
            content_type=content_type,
            language_code=language_code,
            model_id=model_id,
            settings=cfg,
        )
    except AudioValidationError as exc:
        logger.info("Audio rechazado en STT async (%s): %s", exc.error_code, exc.message)
        return _build_stt_error(
            exc.error_code,
            exc.message,
            model_id=chosen_model,
            filename=filename or (Path(audio).name if isinstance(audio, (str, Path)) else None),
            content_type=content_type,
        )

    el_client = client or ElevenLabsClient(cfg)
    try:
        parsed = await el_client.atranscribe(
            audio_bytes=audio_bytes,
            filename=resolved_name,
            content_type=resolved_mime,
            model_id=chosen_model,
            language_code=chosen_lang,
        )
    except ElevenLabsError as exc:
        return _build_stt_error(
            exc.error_code,
            exc.message,
            model_id=chosen_model,
            filename=resolved_name,
            content_type=resolved_mime,
            audio_size_bytes=len(audio_bytes),
        )

    return _build_stt_success(
        parsed,
        model_id=chosen_model,
        filename=resolved_name,
        content_type=resolved_mime,
        audio_size_bytes=len(audio_bytes),
    )


def synthesize_speech(
    text: str,
    *,
    voice_id: Optional[str] = None,
    model_id: Optional[str] = None,
    language_code: Optional[str] = None,
    output_format: str = "mp3",
    save_to_disk: bool = True,
    filename_prefix: Optional[str] = None,
    stability: float = 0.5,
    similarity_boost: float = 0.75,
    settings: Optional[VoiceSettings] = None,
    client: Optional[ElevenLabsClient] = None,
) -> SynthesisResult:
    """Convierte texto en audio natural en espanol usando ElevenLabs TTS."""
    cfg = settings or get_voice_settings()
    try:
        (
            clean_text,
            chosen_voice,
            chosen_model,
            chosen_lang,
            normalized_fmt,
            elevenlabs_fmt,
            ext,
            mime,
        ) = _prepare_tts_input(
            text,
            voice_id=voice_id,
            model_id=model_id,
            language_code=language_code,
            output_format=output_format,
            settings=cfg,
        )
    except AudioValidationError as exc:
        return _build_tts_error(
            exc.error_code,
            exc.message,
            text=(text or "").strip(),
            voice_id=(voice_id or cfg.default_voice_id).strip(),
            model_id=(model_id or cfg.default_tts_model).strip(),
        )

    el_client = client or ElevenLabsClient(cfg)
    try:
        audio_bytes = el_client.synthesize(
            text=clean_text,
            voice_id=chosen_voice,
            model_id=chosen_model,
            elevenlabs_output_format=elevenlabs_fmt,
            accept_mime=mime,
            language_code=chosen_lang,
            stability=stability,
            similarity_boost=similarity_boost,
        )
    except ElevenLabsError as exc:
        return _build_tts_error(
            exc.error_code,
            exc.message,
            text=clean_text,
            voice_id=chosen_voice,
            model_id=chosen_model,
            output_format=normalized_fmt,
            elevenlabs_output_format=elevenlabs_fmt,
            content_type=mime,
        )

    return _build_tts_success(
        audio_bytes,
        text=clean_text,
        voice_id=chosen_voice,
        model_id=chosen_model,
        output_format=normalized_fmt,
        elevenlabs_output_format=elevenlabs_fmt,
        extension=ext,
        content_type=mime,
        save_to_disk=save_to_disk,
        filename_prefix=filename_prefix,
        settings=cfg,
    )


async def asynthesize_speech(
    text: str,
    *,
    voice_id: Optional[str] = None,
    model_id: Optional[str] = None,
    language_code: Optional[str] = None,
    output_format: str = "mp3",
    save_to_disk: bool = True,
    filename_prefix: Optional[str] = None,
    stability: float = 0.5,
    similarity_boost: float = 0.75,
    settings: Optional[VoiceSettings] = None,
    client: Optional[ElevenLabsClient] = None,
) -> SynthesisResult:
    """Version asincrona de synthesize_speech para endpoints FastAPI y canales async."""
    cfg = settings or get_voice_settings()
    try:
        (
            clean_text,
            chosen_voice,
            chosen_model,
            chosen_lang,
            normalized_fmt,
            elevenlabs_fmt,
            ext,
            mime,
        ) = _prepare_tts_input(
            text,
            voice_id=voice_id,
            model_id=model_id,
            language_code=language_code,
            output_format=output_format,
            settings=cfg,
        )
    except AudioValidationError as exc:
        return _build_tts_error(
            exc.error_code,
            exc.message,
            text=(text or "").strip(),
            voice_id=(voice_id or cfg.default_voice_id).strip(),
            model_id=(model_id or cfg.default_tts_model).strip(),
        )

    el_client = client or ElevenLabsClient(cfg)
    try:
        audio_bytes = await el_client.asynthesize(
            text=clean_text,
            voice_id=chosen_voice,
            model_id=chosen_model,
            elevenlabs_output_format=elevenlabs_fmt,
            accept_mime=mime,
            language_code=chosen_lang,
            stability=stability,
            similarity_boost=similarity_boost,
        )
    except ElevenLabsError as exc:
        return _build_tts_error(
            exc.error_code,
            exc.message,
            text=clean_text,
            voice_id=chosen_voice,
            model_id=chosen_model,
            output_format=normalized_fmt,
            elevenlabs_output_format=elevenlabs_fmt,
            content_type=mime,
        )

    return _build_tts_success(
        audio_bytes,
        text=clean_text,
        voice_id=chosen_voice,
        model_id=chosen_model,
        output_format=normalized_fmt,
        elevenlabs_output_format=elevenlabs_fmt,
        extension=ext,
        content_type=mime,
        save_to_disk=save_to_disk,
        filename_prefix=filename_prefix,
        settings=cfg,
    )
