"""Prueba en vivo de punta a punta (TTS -> STT) usando ELEVENLABS_API_KEY de .env."""

from __future__ import annotations

import sys

from voice.config import get_voice_settings
from voice.service import synthesize_speech, transcribe_audio

DEMO_PHRASE = (
    "Hola, tenemos cupo confirmado mañana a las 7 AM en Fundo Santa Rosa con bus desde Las Cabras"
)


def main() -> int:
    settings = get_voice_settings()
    if not settings.api_key_configured:
        print("ERROR: ELEVENLABS_API_KEY no esta configurada en .env o entorno.")
        return 1

    print("=== 1. Sintesis TTS en vivo (MP3) ===")
    tts = synthesize_speech(
        DEMO_PHRASE,
        output_format="mp3",
        save_to_disk=True,
        filename_prefix="demo_convocatoria",
        settings=settings,
    )
    if not tts.ok or not tts.file_path:
        print(f"FALLO TTS: [{tts.error_code}] {tts.error_message} (fallback={tts.fallback_mode})")
        return 1

    print(f"Texto original : {DEMO_PHRASE}")
    print(f"Archivo MP3    : {tts.file_path}")
    print(f"URL estatica   : {tts.audio_url}")
    print(f"Tamano (bytes) : {tts.size_bytes}")
    print(f"Modelo / Voz   : {tts.model_id} / {tts.voice_id}")

    print("\n=== 2. Transcripcion STT en vivo (scribe_v1, spa) ===")
    stt = transcribe_audio(tts.file_path, language_code="spa", settings=settings)
    if not stt.ok:
        print(f"FALLO STT: [{stt.error_code}] {stt.error_message} (fallback={stt.fallback_mode})")
        return 1

    print(f"Texto transcrito : {stt.text}")
    print(f"Idioma / Prob    : {stt.language_code} ({stt.language_probability})")
    print(f"Palabras / Durac : {stt.words_count} / {stt.duration_seconds}s")

    normalized = stt.text.lower()
    expected_terms = ["cupo", "santa rosa", "las cabras"]
    missing = [term for term in expected_terms if term not in normalized]
    if missing:
        print(f"ADVERTENCIA: faltaron terminos esperados en la transcripcion: {missing}")
        return 1

    print("\n=== 3. Verificacion adicional formato OGG/Opus en ElevenLabs ===")
    tts_ogg = synthesize_speech(
        "Cupos llenos en Fundo A, no viajes.",
        output_format="ogg",
        save_to_disk=True,
        filename_prefix="demo_no_viajes",
        settings=settings,
    )
    if tts_ogg.ok:
        print(
            f"OGG/Opus OK: {tts_ogg.file_path} ({tts_ogg.size_bytes} bytes, formato={tts_ogg.elevenlabs_output_format})"
        )
    else:
        print(
            f"OGG/Opus no disponible en esta cuenta/tier: [{tts_ogg.error_code}] {tts_ogg.error_message}"
        )

    print("\nCiclo completo TTS -> STT verificado en vivo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
