"""Pruebas unitarias (mock) y de integracion en vivo (TTS -> STT) para /voice."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from voice.audio_utils import AudioValidationError, convert_audio_to_ogg_opus
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings, get_voice_settings
from voice.router import create_voice_app
from voice.service import synthesize_speech, transcribe_audio


def _test_settings(tmp_path: Path, *, api_key: str = "test-key-123") -> VoiceSettings:
    return VoiceSettings(
        api_key=api_key,
        base_url="https://api.elevenlabs.io",
        default_voice_id="EXAVITQu4vr4xnSDxMaL",
        default_tts_model="eleven_flash_v2_5",
        default_stt_model="scribe_v1",
        default_stt_language="spa",
        default_tts_language="es",
        audio_dir=tmp_path / "audio",
        audio_url_prefix="/static/audio",
        timeout_seconds=10.0,
    )


def test_transcribe_rejects_empty_audio_cleanly(tmp_path: Path) -> None:
    settings = _test_settings(tmp_path)
    result = transcribe_audio(b"", filename="nota.ogg", settings=settings)

    assert result.ok is False
    assert result.error_code == "empty_audio"
    assert result.fallback_mode == "text"
    assert result.text == ""


def test_transcribe_rejects_unsupported_format(tmp_path: Path) -> None:
    settings = _test_settings(tmp_path)
    result = transcribe_audio(b"fake-bytes", filename="documento.pdf", settings=settings)

    assert result.ok is False
    assert result.error_code == "unsupported_format"
    assert result.fallback_mode == "text"


def test_missing_api_key_returns_controlled_fallback(tmp_path: Path) -> None:
    settings = _test_settings(tmp_path, api_key="")
    stt = transcribe_audio(b"audio-data", filename="nota.ogg", settings=settings)
    tts = synthesize_speech("Hola cuadrilla", save_to_disk=False, settings=settings)

    assert stt.ok is False
    assert stt.error_code == "missing_api_key"
    assert stt.fallback_mode == "text"

    assert tts.ok is False
    assert tts.error_code == "missing_api_key"
    assert tts.fallback_mode == "text"


def test_timeout_and_quota_errors_do_not_crash_or_invent_text(tmp_path: Path) -> None:
    settings = _test_settings(tmp_path)

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Simulated read timeout", request=request)

    timeout_client = ElevenLabsClient(settings, transport=httpx.MockTransport(timeout_handler))
    stt_timeout = transcribe_audio(
        b"ogg-bytes",
        filename="voz.ogg",
        settings=settings,
        client=timeout_client,
    )
    assert stt_timeout.ok is False
    assert stt_timeout.error_code == "timeout"
    assert stt_timeout.text == ""
    assert stt_timeout.fallback_mode == "text"

    def quota_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"detail": {"status": "quota_exceeded", "message": "Monthly quota reached"}},
            request=request,
        )

    quota_client = ElevenLabsClient(settings, transport=httpx.MockTransport(quota_handler))
    tts_quota = synthesize_speech(
        "Cupo confirmado en Fundo A",
        save_to_disk=False,
        settings=settings,
        client=quota_client,
    )
    assert tts_quota.ok is False
    assert tts_quota.error_code == "quota_exceeded"
    assert tts_quota.fallback_mode == "text"
    assert tts_quota.size_bytes == 0


def test_fastapi_endpoints_and_static_audio_serving(tmp_path: Path) -> None:
    settings = _test_settings(tmp_path)

    async def mock_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "text": "Confirmo mi cupo para manana en Santa Rosa",
                    "language_code": "spa",
                    "language_probability": 0.98,
                    "words": [
                        {"text": "Confirmo", "start": 0.1, "end": 0.5, "type": "word"},
                        {"text": "Santa", "start": 1.2, "end": 1.6, "type": "word"},
                    ],
                },
                request=request,
            )
        if request.url.path.startswith("/v1/text-to-speech/"):
            return httpx.Response(200, content=b"ID3-FAKE-MP3-BYTES", request=request)
        if request.url.path == "/v1/voices":
            return httpx.Response(200, json={"voices": []}, request=request)
        return httpx.Response(404, json={"detail": "not found"}, request=request)

    mock_client = ElevenLabsClient(settings, async_transport=httpx.MockTransport(mock_handler))
    app = create_voice_app(settings=settings, client=mock_client)
    test_client = TestClient(app)

    health = test_client.get("/api/voice/health?verify_provider=true")
    assert health.status_code == 200
    health_data = health.json()
    assert health_data["status"] == "ok"
    assert health_data["api_reachable"] is True

    bad_upload = test_client.post(
        "/api/voice/transcribe",
        files={"file": ("vacio.ogg", b"", "audio/ogg")},
    )
    assert bad_upload.status_code == 400
    assert bad_upload.json()["error_code"] == "empty_audio"
    assert bad_upload.json()["fallback_mode"] == "text"

    good_upload = test_client.post(
        "/api/voice/transcribe",
        files={"file": ("nota.ogg", b"OggS-fake-audio", "audio/ogg; codecs=opus")},
    )
    assert good_upload.status_code == 200
    stt_data = good_upload.json()
    assert stt_data["ok"] is True
    assert "Santa Rosa" in stt_data["text"]
    assert stt_data["words_count"] == 2
    assert stt_data["duration_seconds"] == 1.6

    synth_json = test_client.post(
        "/api/voice/synthesize",
        json={"text": "Hola cuadrilla", "output_format": "mp3", "filename_prefix": "convocatoria"},
    )
    assert synth_json.status_code == 200
    tts_data = synth_json.json()
    assert tts_data["ok"] is True
    assert tts_data["audio_url"].startswith("/static/audio/convocatoria_")

    static_fetch = test_client.get(tts_data["audio_url"])
    assert static_fetch.status_code == 200
    assert static_fetch.content == b"ID3-FAKE-MP3-BYTES"

    synth_raw = test_client.post(
        "/api/voice/synthesize?return_audio=true",
        json={"text": "Hola cuadrilla", "output_format": "mp3", "save_to_disk": False},
    )
    assert synth_raw.status_code == 200
    assert synth_raw.content == b"ID3-FAKE-MP3-BYTES"


def test_convert_audio_empty_raises_validation_error() -> None:
    with pytest.raises(AudioValidationError):
        convert_audio_to_ogg_opus(b"")


def test_live_tts_to_stt_roundtrip(tmp_path: Path) -> None:
    """Prueba real en vivo TTS -> STT usando ELEVENLABS_API_KEY desde .env."""
    live_settings = get_voice_settings()
    if not live_settings.api_key_configured:
        pytest.fail("ELEVENLABS_API_KEY no esta configurada en .env para la prueba en vivo.")

    scoped_settings = VoiceSettings(
        api_key=live_settings.api_key,
        base_url=live_settings.base_url,
        default_voice_id=live_settings.default_voice_id,
        default_tts_model=live_settings.default_tts_model,
        default_stt_model=live_settings.default_stt_model,
        default_stt_language=live_settings.default_stt_language,
        default_tts_language=live_settings.default_tts_language,
        audio_dir=tmp_path / "live_audio",
        audio_url_prefix="/static/audio",
        timeout_seconds=live_settings.timeout_seconds,
    )

    phrase = "Hola, tenemos cupo confirmado mañana a las 7 AM en Fundo Santa Rosa con bus desde Las Cabras"
    tts = synthesize_speech(
        phrase,
        output_format="mp3",
        save_to_disk=True,
        filename_prefix="test_live",
        settings=scoped_settings,
    )
    assert tts.ok is True, f"TTS fallo: {tts.error_code} - {tts.error_message}"
    assert tts.size_bytes > 1000
    assert tts.file_path is not None and Path(tts.file_path).is_file()

    stt = transcribe_audio(
        tts.file_path,
        language_code="spa",
        settings=scoped_settings,
    )
    assert stt.ok is True, f"STT fallo: {stt.error_code} - {stt.error_message}"
    lowered = stt.text.lower()
    assert "cupo" in lowered
    assert "santa rosa" in lowered
    assert "las cabras" in lowered
