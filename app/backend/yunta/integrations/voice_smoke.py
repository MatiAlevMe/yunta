"""CLI de smoke controlado para verificar ElevenLabs en memoria (D23) sin exponer endpoints HTTP.

Uso desde app/backend (o con PYTHONPATH incluyendo la raíz del repo y app/backend):
    python -m yunta.integrations.voice_smoke
    python -m yunta.integrations.voice_smoke --live
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from yunta.config import get_settings
from yunta.integrations.contracts import SynthesizeInput, TranscribeInput
from yunta.integrations.voice import build_canonical_offer_tts_text, build_voice_adapter
from yunta.integrations.whatsapp import build_channel_adapter


async def _run(live: bool) -> int:
    settings = get_settings()
    voice_adapter = build_voice_adapter(settings)
    channel_adapter = build_channel_adapter(settings)

    voice_cap = await voice_adapter.capability_report(verify_provider=live)
    channel_cap = channel_adapter.capability_report()

    summary: dict[str, object] = {
        "voice_enabled": settings.voice_enabled,
        "channel_mode": settings.channel_mode,
        "voice_capability": voice_cap.model_dump(mode="json"),
        "channel_capability": channel_cap.model_dump(mode="json"),
    }

    if not live:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    if not settings.voice_enabled:
        summary["live_error"] = "VOICE_ENABLED es false; actívalo en entorno para --live."
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 2

    canonical_text = build_canonical_offer_tts_text(
        faena_code="A",
        date_label="07 de diciembre",
        time_window="07:00 a 16:00",
        pay_text="35.000 pesos chilenos",
        location_label="Paradero Norte",
        cutoff_label="06:30",
    )
    tts = await voice_adapter.synthesize(
        SynthesizeInput(text=canonical_text, locale="es", output_format="ogg")
    )
    if tts.status != "OK" or not tts.audio_bytes:
        summary["live_tts"] = tts.model_dump(mode="json")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 3

    stt = await voice_adapter.transcribe(
        TranscribeInput(
            audio_bytes=tts.audio_bytes,
            filename="smoke.ogg",
            mime_type=tts.content_type or "audio/ogg",
            locale="spa",
        )
    )
    summary["live_roundtrip"] = {
        "tts_size_bytes": tts.size_bytes,
        "stt_status": stt.status,
        "stt_language": stt.language_code,
        "matched_expected_keyword": bool(stt.transcript and "faena" in stt.transcript.lower()),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if stt.status == "OK" and bool(stt.transcript) else 4


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test D23 para voz (ElevenLabs) y canal.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Ejecuta roundtrip real TTS->STT en memoria contra ElevenLabs (consume créditos).",
    )
    args = parser.parse_args()
    return asyncio.run(_run(live=args.live))


if __name__ == "__main__":
    sys.exit(main())
