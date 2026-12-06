"""Endpoints FastAPI y montaje estatico para el modulo /voice."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, File, Form, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from voice.audio_utils import (
    SUPPORTED_INPUT_EXTENSIONS,
    SUPPORTED_OUTPUT_FORMATS,
    is_ffmpeg_available,
)
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings, get_voice_settings
from voice.schemas import (
    SynthesisResult,
    SynthesizeRequest,
    TranscriptionResult,
    VoiceHealthResponse,
)
from voice.service import asynthesize_speech, atranscribe_audio

router = APIRouter(prefix="/api/voice", tags=["voice"])

_VALIDATION_ERROR_CODES = {
    "empty_audio",
    "unsupported_format",
    "unsupported_output_format",
    "file_too_large",
    "file_not_found",
    "invalid_audio_input",
    "empty_text",
}


def _get_settings(request: Request) -> VoiceSettings:
    configured = getattr(request.app.state, "voice_settings", None)
    return configured if isinstance(configured, VoiceSettings) else get_voice_settings()


def _get_client(request: Request) -> Optional[ElevenLabsClient]:
    configured = getattr(request.app.state, "voice_client", None)
    return configured if isinstance(configured, ElevenLabsClient) else None


@router.get("/health", response_model=VoiceHealthResponse)
async def voice_health(
    verify_provider: bool = Query(
        default=False,
        description="Si es true, consulta /v1/voices en ElevenLabs para validar conectividad.",
    ),
    settings: VoiceSettings = Depends(_get_settings),
    client: Optional[ElevenLabsClient] = Depends(_get_client),
) -> VoiceHealthResponse:
    """Reporta estado de configuracion y capacidades locales del modulo /voice."""
    api_reachable: Optional[bool] = None
    detail: Optional[str] = None

    if verify_provider:
        el_client = client or ElevenLabsClient(settings)
        api_reachable, detail = await el_client.acheck_connection()
    elif not settings.api_key_configured:
        detail = "ELEVENLABS_API_KEY no configurada en el entorno"

    is_ok = settings.api_key_configured and (api_reachable is not False)
    return VoiceHealthResponse(
        status="ok" if is_ok else "degraded",
        api_key_configured=settings.api_key_configured,
        stt_model=settings.default_stt_model,
        tts_model=settings.default_tts_model,
        default_voice_id=settings.default_voice_id,
        audio_dir=str(settings.audio_dir),
        ffmpeg_available=is_ffmpeg_available(),
        supported_input_formats=list(SUPPORTED_INPUT_EXTENSIONS),
        supported_output_formats=list(SUPPORTED_OUTPUT_FORMATS),
        api_reachable=api_reachable,
        detail=detail,
    )


@router.post("/transcribe", response_model=TranscriptionResult)
async def transcribe_endpoint(
    file: UploadFile = File(..., description="Audio de entrada (.ogg, .opus, .mp3, .wav, .m4a)"),
    language_code: Optional[str] = Form(default=None),
    model_id: Optional[str] = Form(default=None),
    settings: VoiceSettings = Depends(_get_settings),
    client: Optional[ElevenLabsClient] = Depends(_get_client),
) -> TranscriptionResult | JSONResponse:
    """Transcribe un archivo de audio en espanol usando ElevenLabs STT."""
    raw_bytes = await file.read()
    result = await atranscribe_audio(
        raw_bytes,
        filename=file.filename,
        content_type=file.content_type,
        language_code=language_code,
        model_id=model_id,
        settings=settings,
        client=client,
    )
    if result.ok:
        return result

    if result.error_code in _VALIDATION_ERROR_CODES:
        status_code = 400
    elif result.error_code == "empty_transcript":
        status_code = 422
    else:
        status_code = 503
    return JSONResponse(status_code=status_code, content=result.model_dump())


@router.post("/synthesize", response_model=SynthesisResult)
async def synthesize_endpoint(
    payload: SynthesizeRequest,
    return_audio: bool = Query(
        default=False,
        description="Si es true, devuelve directamente los bytes de audio en el cuerpo HTTP.",
    ),
    settings: VoiceSettings = Depends(_get_settings),
    client: Optional[ElevenLabsClient] = Depends(_get_client),
) -> SynthesisResult | Response:
    """Sintetiza texto en audio natural en espanol usando ElevenLabs TTS."""
    result = await asynthesize_speech(
        payload.text,
        voice_id=payload.voice_id,
        model_id=payload.model_id,
        language_code=payload.language_code,
        output_format=payload.output_format,
        save_to_disk=payload.save_to_disk,
        filename_prefix=payload.filename_prefix,
        stability=payload.stability,
        similarity_boost=payload.similarity_boost,
        settings=settings,
        client=client,
    )
    if not result.ok:
        status_code = 400 if result.error_code in _VALIDATION_ERROR_CODES else 503
        return JSONResponse(status_code=status_code, content=result.model_dump())

    if return_audio and result.audio_bytes:
        headers: dict[str, str] = {}
        if result.audio_url:
            headers["X-Voice-Audio-Url"] = result.audio_url
        return Response(
            content=result.audio_bytes,
            media_type=result.content_type,
            headers=headers,
        )
    return result


def mount_voice_static(app: FastAPI, settings: Optional[VoiceSettings] = None) -> None:
    """Crea la carpeta de audios generados y la expone como archivos estaticos."""
    cfg = settings or get_voice_settings()
    cfg.audio_dir.mkdir(parents=True, exist_ok=True)
    app.mount(
        cfg.audio_url_prefix,
        StaticFiles(directory=str(cfg.audio_dir)),
        name="voice_audio",
    )


def create_voice_app(
    *,
    settings: Optional[VoiceSettings] = None,
    client: Optional[ElevenLabsClient] = None,
) -> FastAPI:
    """Construye una aplicacion FastAPI lista para probar /voice de forma autonoma."""
    cfg = settings or get_voice_settings()
    voice_app = FastAPI(
        title="Yunta Voice API",
        description="Modulo de voz (ElevenLabs STT y TTS) para Yunta.",
        version="0.1.0",
    )
    if settings is not None:
        voice_app.state.voice_settings = settings
    if client is not None:
        voice_app.state.voice_client = client
    voice_app.include_router(router)
    mount_voice_static(voice_app, cfg)
    return voice_app


app = create_voice_app()
