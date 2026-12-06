"""Cliente HTTP para la API oficial de ElevenLabs (STT y TTS)."""

from __future__ import annotations

import logging
from typing import Any, Optional

import httpx

from voice.config import VoiceSettings

logger = logging.getLogger("yunta.voice")


class ElevenLabsError(Exception):
    """Error controlado al comunicarse con la API de ElevenLabs."""

    def __init__(self, error_code: str, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.status_code = status_code


def _extract_error(response: httpx.Response) -> ElevenLabsError:
    status_code = response.status_code
    detail_status = ""
    detail_message = ""

    try:
        payload = response.json()
    except ValueError:
        payload = None

    if isinstance(payload, dict):
        detail = payload.get("detail")
        if isinstance(detail, dict):
            detail_status = str(detail.get("status", "")).strip()
            detail_message = str(detail.get("message", "")).strip()
        elif isinstance(detail, str):
            detail_message = detail.strip()
        elif payload.get("message"):
            detail_message = str(payload.get("message")).strip()

    if not detail_message:
        detail_message = (response.text or "").strip()[:300] or f"HTTP {status_code}"

    lowered = f"{detail_status} {detail_message}".lower()
    if status_code in (401, 403):
        error_code = "auth_error"
    elif status_code == 429 or "quota" in lowered or "credit" in lowered:
        error_code = "quota_exceeded"
    elif status_code in (400, 422):
        error_code = "invalid_request"
    elif status_code == 404:
        error_code = "not_found"
    elif status_code >= 500:
        error_code = "provider_error"
    else:
        error_code = "provider_error"

    return ElevenLabsError(error_code=error_code, message=detail_message, status_code=status_code)


def _compute_duration(words: list[dict[str, Any]]) -> float | None:
    ends: list[float] = []
    for item in words:
        end = item.get("end")
        if isinstance(end, (int, float)):
            ends.append(float(end))
    return round(max(ends), 3) if ends else None


def _parse_stt_payload(payload: dict[str, Any]) -> dict[str, Any]:
    raw_words = payload.get("words")
    words = raw_words if isinstance(raw_words, list) else []
    word_tokens = [w for w in words if isinstance(w, dict) and w.get("type", "word") == "word"]
    lang_prob = payload.get("language_probability")
    return {
        "text": str(payload.get("text") or "").strip(),
        "language_code": payload.get("language_code"),
        "language_probability": float(lang_prob) if isinstance(lang_prob, (int, float)) else None,
        "words_count": len(word_tokens) if word_tokens else len(words),
        "duration_seconds": _compute_duration([w for w in words if isinstance(w, dict)]),
    }


def _build_tts_payload(
    *,
    text: str,
    model_id: str,
    language_code: str | None,
    stability: float,
    similarity_boost: float,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
        },
    }
    lowered_model = model_id.lower()
    if language_code and ("flash" in lowered_model or "turbo" in lowered_model):
        body["language_code"] = language_code
    return body


class ElevenLabsClient:
    """Wrapper sincrono y asincrono sobre los endpoints STT/TTS de ElevenLabs."""

    def __init__(
        self,
        settings: VoiceSettings,
        *,
        transport: httpx.BaseTransport | None = None,
        async_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self._transport = transport
        self._async_transport = async_transport

    def _headers(self, *, accept: str | None = None) -> dict[str, str]:
        if not self.settings.api_key_configured:
            raise ElevenLabsError(
                "missing_api_key",
                "ELEVENLABS_API_KEY no esta configurada en el entorno.",
            )
        headers = {"xi-api-key": self.settings.api_key}
        if accept:
            headers["Accept"] = accept
        return headers

    def _stt_request_args(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        model_id: str,
        language_code: str | None,
    ) -> dict[str, Any]:
        data: dict[str, str] = {
            "model_id": model_id,
            "tag_audio_events": "false",
        }
        if language_code:
            data["language_code"] = language_code
        return {
            "url": f"{self.settings.base_url}/v1/speech-to-text",
            "headers": self._headers(),
            "data": data,
            "files": {"file": (filename, audio_bytes, content_type)},
        }

    def _tts_request_args(
        self,
        *,
        text: str,
        voice_id: str,
        model_id: str,
        elevenlabs_output_format: str,
        accept_mime: str,
        language_code: str | None,
        stability: float,
        similarity_boost: float,
    ) -> dict[str, Any]:
        return {
            "url": f"{self.settings.base_url}/v1/text-to-speech/{voice_id}",
            "params": {"output_format": elevenlabs_output_format},
            "headers": self._headers(accept=accept_mime),
            "json": _build_tts_payload(
                text=text,
                model_id=model_id,
                language_code=language_code,
                stability=stability,
                similarity_boost=similarity_boost,
            ),
        }

    def transcribe(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        model_id: str,
        language_code: str | None,
    ) -> dict[str, Any]:
        """Transcribe audio de forma sincrona usando /v1/speech-to-text."""
        req = self._stt_request_args(
            audio_bytes=audio_bytes,
            filename=filename,
            content_type=content_type,
            model_id=model_id,
            language_code=language_code,
        )
        try:
            with httpx.Client(timeout=self.settings.timeout_seconds, transport=self._transport) as client:
                response = client.post(**req)
        except httpx.TimeoutException as exc:
            logger.warning("Timeout en ElevenLabs STT: %s", exc)
            raise ElevenLabsError("timeout", "Tiempo de espera agotado al transcribir audio.") from exc
        except httpx.RequestError as exc:
            logger.warning("Error de red en ElevenLabs STT: %s", exc)
            raise ElevenLabsError("network_error", f"No fue posible conectar con ElevenLabs STT: {exc}") from exc

        if response.status_code >= 400:
            err = _extract_error(response)
            logger.warning("Error ElevenLabs STT (%s): %s", err.error_code, err.message)
            raise err

        try:
            payload = response.json()
        except ValueError as exc:
            raise ElevenLabsError("invalid_response", "ElevenLabs STT devolvio JSON invalido.") from exc
        if not isinstance(payload, dict):
            raise ElevenLabsError("invalid_response", "Estructura inesperada en ElevenLabs STT.")
        return _parse_stt_payload(payload)

    async def atranscribe(
        self,
        *,
        audio_bytes: bytes,
        filename: str,
        content_type: str,
        model_id: str,
        language_code: str | None,
    ) -> dict[str, Any]:
        """Transcribe audio de forma asincrona usando /v1/speech-to-text."""
        req = self._stt_request_args(
            audio_bytes=audio_bytes,
            filename=filename,
            content_type=content_type,
            model_id=model_id,
            language_code=language_code,
        )
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.timeout_seconds,
                transport=self._async_transport,
            ) as client:
                response = await client.post(**req)
        except httpx.TimeoutException as exc:
            logger.warning("Timeout en ElevenLabs STT async: %s", exc)
            raise ElevenLabsError("timeout", "Tiempo de espera agotado al transcribir audio.") from exc
        except httpx.RequestError as exc:
            logger.warning("Error de red en ElevenLabs STT async: %s", exc)
            raise ElevenLabsError("network_error", f"No fue posible conectar con ElevenLabs STT: {exc}") from exc

        if response.status_code >= 400:
            err = _extract_error(response)
            logger.warning("Error ElevenLabs STT (%s): %s", err.error_code, err.message)
            raise err

        try:
            payload = response.json()
        except ValueError as exc:
            raise ElevenLabsError("invalid_response", "ElevenLabs STT devolvio JSON invalido.") from exc
        if not isinstance(payload, dict):
            raise ElevenLabsError("invalid_response", "Estructura inesperada en ElevenLabs STT.")
        return _parse_stt_payload(payload)

    def synthesize(
        self,
        *,
        text: str,
        voice_id: str,
        model_id: str,
        elevenlabs_output_format: str,
        accept_mime: str,
        language_code: str | None,
        stability: float,
        similarity_boost: float,
    ) -> bytes:
        """Sintetiza texto a audio de forma sincrona usando /v1/text-to-speech/{voice_id}."""
        req = self._tts_request_args(
            text=text,
            voice_id=voice_id,
            model_id=model_id,
            elevenlabs_output_format=elevenlabs_output_format,
            accept_mime=accept_mime,
            language_code=language_code,
            stability=stability,
            similarity_boost=similarity_boost,
        )
        try:
            with httpx.Client(timeout=self.settings.timeout_seconds, transport=self._transport) as client:
                response = client.post(**req)
        except httpx.TimeoutException as exc:
            logger.warning("Timeout en ElevenLabs TTS: %s", exc)
            raise ElevenLabsError("timeout", "Tiempo de espera agotado al sintetizar audio.") from exc
        except httpx.RequestError as exc:
            logger.warning("Error de red en ElevenLabs TTS: %s", exc)
            raise ElevenLabsError("network_error", f"No fue posible conectar con ElevenLabs TTS: {exc}") from exc

        if response.status_code >= 400:
            err = _extract_error(response)
            logger.warning("Error ElevenLabs TTS (%s): %s", err.error_code, err.message)
            raise err

        if not response.content:
            raise ElevenLabsError("empty_provider_audio", "ElevenLabs TTS devolvio un audio vacio.")
        return response.content

    async def asynthesize(
        self,
        *,
        text: str,
        voice_id: str,
        model_id: str,
        elevenlabs_output_format: str,
        accept_mime: str,
        language_code: str | None,
        stability: float,
        similarity_boost: float,
    ) -> bytes:
        """Sintetiza texto a audio de forma asincrona usando /v1/text-to-speech/{voice_id}."""
        req = self._tts_request_args(
            text=text,
            voice_id=voice_id,
            model_id=model_id,
            elevenlabs_output_format=elevenlabs_output_format,
            accept_mime=accept_mime,
            language_code=language_code,
            stability=stability,
            similarity_boost=similarity_boost,
        )
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.timeout_seconds,
                transport=self._async_transport,
            ) as client:
                response = await client.post(**req)
        except httpx.TimeoutException as exc:
            logger.warning("Timeout en ElevenLabs TTS async: %s", exc)
            raise ElevenLabsError("timeout", "Tiempo de espera agotado al sintetizar audio.") from exc
        except httpx.RequestError as exc:
            logger.warning("Error de red en ElevenLabs TTS async: %s", exc)
            raise ElevenLabsError("network_error", f"No fue posible conectar con ElevenLabs TTS: {exc}") from exc

        if response.status_code >= 400:
            err = _extract_error(response)
            logger.warning("Error ElevenLabs TTS (%s): %s", err.error_code, err.message)
            raise err

        if not response.content:
            raise ElevenLabsError("empty_provider_audio", "ElevenLabs TTS devolvio un audio vacio.")
        return response.content

    def check_connection(self) -> tuple[bool, Optional[str]]:
        """Verifica conectividad basica con ElevenLabs sin consumir generacion."""
        if not self.settings.api_key_configured:
            return False, "ELEVENLABS_API_KEY no configurada"
        timeout = min(self.settings.timeout_seconds, 8.0)
        try:
            with httpx.Client(timeout=timeout, transport=self._transport) as client:
                response = client.get(
                    f"{self.settings.base_url}/v1/voices",
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            return False, f"Error de red verificando ElevenLabs: {exc}"

        if response.status_code >= 400:
            err = _extract_error(response)
            return False, f"{err.error_code}: {err.message}"
        return True, "ok"

    async def acheck_connection(self) -> tuple[bool, Optional[str]]:
        """Version asincrona de check_connection."""
        if not self.settings.api_key_configured:
            return False, "ELEVENLABS_API_KEY no configurada"
        timeout = min(self.settings.timeout_seconds, 8.0)
        try:
            async with httpx.AsyncClient(timeout=timeout, transport=self._async_transport) as client:
                response = await client.get(
                    f"{self.settings.base_url}/v1/voices",
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            return False, f"Error de red verificando ElevenLabs: {exc}"

        if response.status_code >= 400:
            err = _extract_error(response)
            return False, f"{err.error_code}: {err.message}"
        return True, "ok"
