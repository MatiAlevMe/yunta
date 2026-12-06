"""Utilidades de validacion, almacenamiento y conversion de audio para /voice."""

from __future__ import annotations

import re
import shutil
import subprocess
import uuid
from pathlib import Path

SUPPORTED_INPUT_EXTENSIONS: tuple[str, ...] = (".ogg", ".opus", ".mp3", ".wav", ".m4a", ".webm")
SUPPORTED_OUTPUT_FORMATS: tuple[str, ...] = ("mp3", "ogg", "opus")

_EXTENSION_TO_MIME: dict[str, str] = {
    ".ogg": "audio/ogg",
    ".opus": "audio/opus",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".webm": "audio/webm",
}

_MIME_TO_EXTENSION: dict[str, str] = {
    "audio/ogg": ".ogg",
    "application/ogg": ".ogg",
    "audio/opus": ".opus",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mp4": ".m4a",
    "audio/m4a": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/webm": ".webm",
    "video/webm": ".webm",
}

_TTS_FORMAT_MAP: dict[str, tuple[str, str, str]] = {
    "mp3": ("mp3_44100_128", ".mp3", "audio/mpeg"),
    "ogg": ("opus_48000_64", ".ogg", "audio/ogg"),
    "opus": ("opus_48000_64", ".ogg", "audio/ogg"),
}


class AudioValidationError(ValueError):
    """Error controlado por formato, tamano o archivo de audio invalido."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message


def _clean_mime(content_type: str | None) -> str:
    if not content_type:
        return ""
    return content_type.split(";", 1)[0].strip().lower()


def _sanitize_prefix(prefix: str | None) -> str:
    if not prefix:
        return "yunta"
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", prefix.strip()).strip("_")
    return cleaned[:40] or "yunta"


def load_and_validate_audio(
    audio: bytes | str | Path,
    *,
    filename: str | None = None,
    content_type: str | None = None,
    max_size_bytes: int = 25 * 1024 * 1024,
) -> tuple[bytes, str, str]:
    """Valida bytes o ruta de audio y retorna (bytes, nombre_archivo, content_type)."""
    resolved_name = filename
    if isinstance(audio, (str, Path)):
        path = Path(audio)
        if not path.is_file():
            raise AudioValidationError("file_not_found", f"No existe el archivo de audio: {path}")
        resolved_name = resolved_name or path.name
        audio_bytes = path.read_bytes()
    elif isinstance(audio, (bytes, bytearray)):
        audio_bytes = bytes(audio)
    else:
        raise AudioValidationError(
            "invalid_audio_input",
            "El audio debe entregarse como bytes o ruta de archivo.",
        )

    if not audio_bytes:
        raise AudioValidationError("empty_audio", "El archivo o buffer de audio esta vacio.")

    if len(audio_bytes) > max_size_bytes:
        raise AudioValidationError(
            "file_too_large",
            f"El audio excede el limite permitido de {max_size_bytes} bytes.",
        )

    ext = Path(resolved_name).suffix.lower() if resolved_name else ""
    cleaned_mime = _clean_mime(content_type)

    if ext and ext not in SUPPORTED_INPUT_EXTENSIONS:
        raise AudioValidationError(
            "unsupported_format",
            f"Formato '{ext}' no soportado. Formatos validos: {', '.join(SUPPORTED_INPUT_EXTENSIONS)}.",
        )

    if not ext:
        if cleaned_mime in _MIME_TO_EXTENSION:
            ext = _MIME_TO_EXTENSION[cleaned_mime]
            resolved_name = f"audio{ext}"
        else:
            raise AudioValidationError(
                "unsupported_format",
                "No se pudo determinar un formato de audio compatible (.ogg, .opus, .mp3, .wav, .m4a).",
            )
    elif cleaned_mime and cleaned_mime not in _MIME_TO_EXTENSION and cleaned_mime != "application/octet-stream":
        raise AudioValidationError(
            "unsupported_format",
            f"Content-Type '{cleaned_mime}' no soportado para transcripcion.",
        )

    final_mime = cleaned_mime if cleaned_mime in _MIME_TO_EXTENSION else _EXTENSION_TO_MIME[ext]
    return audio_bytes, resolved_name or f"audio{ext}", final_mime


def resolve_elevenlabs_tts_format(output_format: str) -> tuple[str, str, str]:
    """Mapea el formato pedido ('mp3', 'ogg', 'opus') a (elevenlabs_format, extension, mime)."""
    normalized = (output_format or "mp3").strip().lower().lstrip(".")
    if normalized not in _TTS_FORMAT_MAP:
        raise AudioValidationError(
            "unsupported_output_format",
            f"Formato de salida '{output_format}' no soportado. Usa: {', '.join(SUPPORTED_OUTPUT_FORMATS)}.",
        )
    return _TTS_FORMAT_MAP[normalized]


def save_audio_file(
    audio_bytes: bytes,
    audio_dir: Path,
    extension: str,
    *,
    url_prefix: str = "/static/audio",
    filename_prefix: str | None = None,
) -> tuple[Path, str]:
    """Guarda audio generado en disco y retorna (ruta_local, url_publica)."""
    if not audio_bytes:
        raise AudioValidationError("empty_audio", "No hay bytes de audio para guardar.")

    audio_dir.mkdir(parents=True, exist_ok=True)
    ext = extension if extension.startswith(".") else f".{extension}"
    safe_prefix = _sanitize_prefix(filename_prefix)
    filename = f"{safe_prefix}_{uuid.uuid4().hex[:12]}{ext}"
    target = audio_dir / filename
    target.write_bytes(audio_bytes)

    normalized_prefix = url_prefix if url_prefix.startswith("/") else f"/{url_prefix}"
    public_url = f"{normalized_prefix.rstrip('/')}/{filename}"
    return target, public_url


def is_ffmpeg_available() -> bool:
    """Indica si ffmpeg esta disponible en PATH para transcodificacion local."""
    return shutil.which("ffmpeg") is not None


def convert_audio_to_ogg_opus(audio_bytes: bytes, *, input_format: str = "mp3") -> bytes:
    """Convierte audio a contenedor OGG con codec libopus para notas de voz nativas."""
    if not audio_bytes:
        raise AudioValidationError("empty_audio", "No hay bytes de audio para convertir.")

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError(
            "ffmpeg no esta instalado en PATH; usa salida directa opus/mp3 de ElevenLabs o instala ffmpeg."
        )

    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        input_format,
        "-i",
        "pipe:0",
        "-c:a",
        "libopus",
        "-b:a",
        "64k",
        "-vbr",
        "on",
        "-f",
        "ogg",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, input=audio_bytes, capture_output=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Error al convertir audio con ffmpeg/libopus: {stderr or 'salida vacia'}")
    return proc.stdout
