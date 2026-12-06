"""CLI de smoke controlado para verificar ElevenLabs (auto-detect + eleven_v3) y traducción sin HTTP.

Uso desde la raíz del repo (con PYTHONPATH incluyendo raíz y app/backend):
    python -m yunta.integrations.voice_smoke
    python -m yunta.integrations.voice_smoke --live
    python -m yunta.integrations.voice_smoke --live --bilingual
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from yunta.config import get_settings
from yunta.integrations.contracts import SynthesizeInput, TranscribeInput
from yunta.integrations.translation import build_translator
from yunta.integrations.voice import build_canonical_offer_tts_text, build_voice_adapter
from yunta.integrations.whatsapp import build_channel_adapter


async def _run(live: bool, bilingual: bool) -> int:
    settings = get_settings()
    voice_adapter = build_voice_adapter(settings)
    channel_adapter = build_channel_adapter(settings)
    translator = build_translator(settings)

    voice_cap = await voice_adapter.capability_report(verify_provider=live)
    channel_cap = channel_adapter.capability_report()
    translation_cap = translator.capability_report()

    summary: dict[str, object] = {
        "voice_enabled": settings.voice_enabled,
        "channel_mode": settings.channel_mode,
        "translation_enabled": settings.translation_enabled,
        "voice_capability": voice_cap.model_dump(mode="json"),
        "channel_capability": channel_cap.model_dump(mode="json"),
        "translation_capability": translation_cap.model_dump(mode="json"),
    }

    if not live:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if not settings.voice_enabled:
        summary["live_error"] = "VOICE_ENABLED es false; actívalo en entorno para --live."
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 2

    languages = ["es", "ht"] if bilingual else ["es"]
    roundtrips: dict[str, object] = {}
    all_ok = True

    for lang in languages:
        canonical_text = build_canonical_offer_tts_text(
            language=lang,
            faena_code="A",
            date_label="07/12",
            time_window="07:00 a 16:00",
            pay_text="35.000 pesos",
            location_label="Paradero Norte",
            cutoff_label="06:30",
        )
        tts = await voice_adapter.synthesize(
            SynthesizeInput(text=canonical_text, locale=lang, output_format="ogg")
        )
        if tts.status != "OK" or not tts.audio_bytes:
            roundtrips[lang] = {"tts": tts.model_dump(mode="json")}
            all_ok = False
            continue

        # locale=None verifica la detección automática de idioma en ElevenLabs Scribe.
        stt = await voice_adapter.transcribe(
            TranscribeInput(
                audio_bytes=tts.audio_bytes,
                filename=f"smoke_{lang}.ogg",
                mime_type=tts.content_type or "audio/ogg",
                locale=None,
            )
        )
        roundtrips[lang] = {
            "tts_size_bytes": tts.size_bytes,
            "stt_status": stt.status,
            "stt_detected_language": stt.language_code,
            "stt_confidence": stt.confidence,
            "has_transcript": bool(stt.transcript),
        }
        if stt.status != "OK" or not stt.transcript:
            all_ok = False

    summary["live_roundtrips"] = roundtrips
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if all_ok else 4


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test D23 para voz multilingüe (ElevenLabs) y canal.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Ejecuta roundtrip real TTS->STT en memoria contra ElevenLabs (consume créditos).",
    )
    parser.add_argument(
        "--bilingual",
        action="store_true",
        help="Con --live, prueba tanto español ('es') como criollo haitiano ('ht').",
    )
    args = parser.parse_args()
    return asyncio.run(_run(live=args.live, bilingual=args.bilingual))


if __name__ == "__main__":
    sys.exit(main())
