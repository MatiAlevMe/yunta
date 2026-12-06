"""Pruebas de auto-detección Scribe v2, TTS eleven_v3 en criollo haitiano y relay bidireccional es <-> ht."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from voice.client import ElevenLabsClient
from voice.config import VoiceSettings
from yunta.config import Settings
from yunta.integrations.command_parser import (
    CommandKind,
    VoiceCommandOrchestrator,
    VoiceEchoStore,
    parse_deterministic_command,
)
from yunta.integrations.contracts import SynthesizeInput, TranscribeInput
from yunta.integrations.relay import BidirectionalRelayService
from yunta.integrations.translation import (
    DisabledTranslator,
    LanguagePreferenceStore,
    OpenAICompatibleTranslator,
    TranslationInput,
    normalize_language_code,
    render_canonical_offer,
    verify_numeric_tokens_preserved,
)
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.integrations.whatsapp import (
    SimulatedChannelAdapter,
    WhatsAppCloudAdapter,
    mask_subject_ref,
)
from yunta.main import create_app

APP_SECRET = "test-bilingual-secret"
VERIFY_TOKEN = "test-bilingual-verify"
PHONE_NUMBER_ID = "100200300500"
CONTRACTOR_PHONE = "56910000001"
WORKER_HT_PHONE = "56920000002"


def _sign(body: bytes) -> str:
    digest = hmac.new(APP_SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _voice_cfg(tmp_path: Path) -> VoiceSettings:
    return VoiceSettings(
        api_key="test-el-key",
        default_tts_model="eleven_v3",
        default_stt_model="scribe_v2",
        default_stt_language="",
        default_tts_language="",
        audio_dir=tmp_path / "never_created",
    )


@pytest.mark.anyio
async def test_stt_auto_detect_omits_language_code_and_normalizes_creole_and_spanish(tmp_path: Path) -> None:
    observed_bodies: list[bytes] = []
    responses = iter([
        {"text": "Mwen rive nan 10 minit", "language_code": "hat", "language_probability": 0.94, "words": []},
        {"text": "Traigan guantes y agua para la faena A", "language_code": "spa", "language_probability": 0.98, "words": []},
    ])

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            observed_bodies.append(request.content)
            return httpx.Response(200, json=next(responses), request=request)
        return httpx.Response(404, request=request)

    cfg = _voice_cfg(tmp_path)
    adapter = ElevenLabsVoiceAdapter(
        voice_settings=cfg,
        client=ElevenLabsClient(cfg, async_transport=httpx.MockTransport(handler)),
    )

    res_ht = await adapter.transcribe(TranscribeInput(audio_bytes=b"OggS-ht", filename="ht.ogg", locale=None))
    assert res_ht.status == "OK"
    assert res_ht.language_code == "ht"
    assert res_ht.transcript == "Mwen rive nan 10 minit"
    # Verificar que NO se envió language_code y que el modelo es scribe_v2.
    assert b'name="language_code"' not in observed_bodies[0]
    assert b"scribe_v2" in observed_bodies[0]

    res_es = await adapter.transcribe(TranscribeInput(audio_bytes=b"OggS-es", filename="es.ogg", locale="auto"))
    assert res_es.status == "OK"
    assert res_es.language_code == "es"
    assert b'name="language_code"' not in observed_bodies[1]


@pytest.mark.anyio
async def test_tts_eleven_v3_synthesizes_creole_and_spanish_in_memory(tmp_path: Path) -> None:
    seen_models: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/v1/text-to-speech/"):
            payload = json.loads(request.content.decode("utf-8"))
            seen_models.append(payload["model_id"])
            assert "language_code" not in payload
            return httpx.Response(200, content=b"OggS-ELEVEN-V3-BYTES", request=request)
        return httpx.Response(404, request=request)

    cfg = _voice_cfg(tmp_path)
    adapter = ElevenLabsVoiceAdapter(
        voice_settings=cfg,
        client=ElevenLabsClient(cfg, async_transport=httpx.MockTransport(handler)),
    )

    offer_ht = render_canonical_offer(
        language="ht",
        faena_code="A",
        date_label="07/12",
        time_window="07:00 a 16:00",
        pay_text="$35.000 CLP",
        location_label="Paradero Norte",
        cutoff_label="06:30",
    )
    assert "Òf travay A" in offer_ht
    assert "WI A" in offer_ht

    tts_ht = await adapter.synthesize(SynthesizeInput(text=offer_ht, locale="ht", output_format="ogg"))
    assert tts_ht.status == "OK"
    assert tts_ht.audio_bytes == b"OggS-ELEVEN-V3-BYTES"
    assert seen_models == ["eleven_v3"]
    assert not cfg.audio_dir.exists()


def test_bilingual_parser_creole_commands_and_language_store(tmp_path: Path) -> None:
    assert normalize_language_code("hat") == "ht"
    assert normalize_language_code("kreyòl") == "ht"
    assert normalize_language_code("creolé") == "ht"
    assert normalize_language_code("spa") == "es"

    p_accept = parse_deterministic_command("wi A")
    assert p_accept.kind == CommandKind.ACCEPT and p_accept.faena_code == "A"
    assert parse_deterministic_command("aksepte travay B").kind == CommandKind.ACCEPT
    assert parse_deterministic_command("anile B").kind == CommandKind.CANCEL_REQUEST
    assert parse_deterministic_command("wi anile B").kind == CommandKind.CANCEL_CONFIRM
    assert parse_deterministic_command("estati").kind == CommandKind.STATUS

    p_lang = parse_deterministic_command("LANG KREYOL")
    assert p_lang.kind == CommandKind.SET_LANGUAGE and p_lang.target_language == "ht"
    p_lang_es = parse_deterministic_command("idioma español")
    assert p_lang_es.kind == CommandKind.SET_LANGUAGE and p_lang_es.target_language == "es"

    # Negación en criollo haitiano nunca confirma.
    neg = parse_deterministic_command("mwen pa aksepte A")
    assert neg.kind == CommandKind.AMBIGUOUS and neg.requires_clarification is True

    # Eco escrito en criollo haitiano (D23).
    echo_store = VoiceEchoStore(tmp_path / "demo.sqlite")
    orch = VoiceCommandOrchestrator(echo_store, echo_ttl_seconds=180)
    echo = orch.handle_transcript(
        subject_ref="wa_worker_ht",
        transcript="Wi A",
        source_event_id="ev_ht_1",
        language="ht",
    )
    assert echo.mutated_slot is False
    assert "Mwen konprann: WI A" in echo.reply_text
    assert "Reponn 1 pou konfime" in echo.reply_text

    # Preferencia explícita no es sobrescrita por auto-detección posterior.
    lang_store = LanguagePreferenceStore(tmp_path / "demo.sqlite")
    assert lang_store.record_detected_language("wa_u1", "hat") == "ht"
    assert lang_store.get_preference("wa_u1") == "ht"
    lang_store.set_preference("wa_u1", "es", explicit=True)
    assert lang_store.record_detected_language("wa_u1", "hat") == "es"
    assert lang_store.get_preference("wa_u1") == "es"


@pytest.mark.anyio
async def test_translator_bidirectional_and_anti_a08_numeric_guard() -> None:
    assert verify_numeric_tokens_preserved("Pago $35.000 a las 07:00", "Peman $35.000 a 07:00") is True
    assert verify_numeric_tokens_preserved("Pago $35.000 a las 07:00", "Peman $3.500 a 07:00") is False

    async def translator_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        user_msg = body["messages"][1]["content"]
        if "35.000" in user_msg and "corrupt" in user_msg:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Peman $3.500"}}]},
                request=request,
            )
        if "Llego en 10 minutos" in user_msg:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Mwen ap rive nan 10 minit"}}]},
                request=request,
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Llego en 10 minutos al paradero"}}]},
            request=request,
        )

    translator = OpenAICompatibleTranslator(
        api_key="test-key",
        async_transport=httpx.MockTransport(translator_handler),
    )

    same = await translator.translate(
        TranslationInput(text="Hola", source_language="es", target_language="es")
    )
    assert same.status == "UNCHANGED" and same.translated_text == "Hola"

    es_to_ht = await translator.translate(
        TranslationInput(text="Llego en 10 minutos", source_language="es", target_language="ht")
    )
    assert es_to_ht.status == "OK" and es_to_ht.translated_text == "Mwen ap rive nan 10 minit"

    # Guardia anti-A08 rechaza corrupción numérica.
    corrupted = await translator.translate(
        TranslationInput(text="Pago 35.000 corrupt", source_language="es", target_language="ht")
    )
    assert corrupted.status == "FAILED" and corrupted.error_code == "numeric_mismatch"
    assert corrupted.translated_text is None

    disabled = DisabledTranslator()
    res_dis = await disabled.translate(
        TranslationInput(text="Hola", source_language="es", target_language="ht")
    )
    assert res_dis.status == "UNAVAILABLE" and res_dis.error_code == "translation_disabled"


@pytest.mark.anyio
async def test_bidirectional_relay_service_contractor_es_and_worker_ht(tmp_path: Path) -> None:
    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            if b"ht_note" in request.content:
                return httpx.Response(
                    200,
                    json={"text": "Mwen bezwen bis nan Paradero Norte", "language_code": "hat", "words": []},
                    request=request,
                )
            return httpx.Response(
                200,
                json={"text": "El bus sale a las 06:30 desde Paradero Norte", "language_code": "spa", "words": []},
                request=request,
            )
        if request.url.path.startswith("/v1/text-to-speech/"):
            return httpx.Response(200, content=b"OggS-TTS-AUDIO", request=request)
        return httpx.Response(404, request=request)

    async def tr_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        user_msg = body["messages"][1]["content"]
        if "06:30" in user_msg:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Bis la pati a 06:30 nan Paradero Norte"}}]},
                request=request,
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Necesito bus en Paradero Norte"}}]},
            request=request,
        )

    cfg = _voice_cfg(tmp_path)
    voice_adapter = ElevenLabsVoiceAdapter(
        voice_settings=cfg,
        client=ElevenLabsClient(cfg, async_transport=httpx.MockTransport(el_handler)),
    )
    channel = SimulatedChannelAdapter()
    translator = OpenAICompatibleTranslator(
        api_key="test-key",
        async_transport=httpx.MockTransport(tr_handler),
    )
    lang_store = LanguagePreferenceStore(tmp_path / "demo.sqlite")
    lang_store.set_preference("wa_contractor", "es", role="CONTRACTOR", explicit=True)
    lang_store.set_preference("wa_worker_ht", "ht", role="WORKER", explicit=True)

    relay = BidirectionalRelayService(
        voice_adapter=voice_adapter,
        channel_adapter=channel,
        translator=translator,
        lang_store=lang_store,
    )

    # 1. Contratista habla en español -> trabajador haitiano recibe texto + audio en creolé.
    r1 = await relay.relay_message(
        sender_ref="wa_contractor",
        recipient_ref="wa_worker_ht",
        recipient_reply_target=WORKER_HT_PHONE,
        correlation_id="corr-1",
        audio_bytes=b"OggS-es-audio",
        audio_mime="audio/ogg",
        include_audio_reply=True,
    )
    assert r1.source_language == "es"
    assert r1.target_language == "ht"
    assert r1.translation_status == "OK"
    assert r1.translated_text == "Bis la pati a 06:30 nan Paradero Norte"
    assert r1.tts_status == "OK"
    assert len(channel.sent_messages) == 2
    assert channel.sent_messages[0].kind == "TEXT" and channel.sent_messages[0].locale == "ht"
    assert channel.sent_messages[1].kind == "AUDIO" and channel.sent_messages[1].locale == "ht"

    # 2. Trabajador habla en criollo haitiano -> contratista recibe texto + audio en español.
    r2 = await relay.relay_message(
        sender_ref="wa_worker_ht",
        recipient_ref="wa_contractor",
        recipient_reply_target=CONTRACTOR_PHONE,
        correlation_id="corr-2",
        audio_bytes=b"OggS-ht_note-bytes",
        audio_mime="audio/ogg",
        include_audio_reply=True,
    )
    assert r2.source_language == "ht"
    assert r2.target_language == "es"
    assert r2.translated_text == "Necesito bus en Paradero Norte"
    assert r2.tts_status == "OK"
    assert len(channel.sent_messages) == 4
    assert channel.sent_messages[2].kind == "TEXT" and channel.sent_messages[2].locale == "es"
    assert channel.sent_messages[3].kind == "AUDIO" and channel.sent_messages[3].locale == "es"


def test_webhook_end_to_end_language_config_and_bidirectional_relay(tmp_path: Path) -> None:
    sent_messages: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v21.0/media_ht_free":
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/audio/ht_free", "mime_type": "audio/ogg"},
                request=request,
            )
        if request.url.host == "lookaside.fbsbx.com":
            return httpx.Response(200, content=b"OggS-HT-VOICE", request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/media":
            return httpx.Response(200, json={"id": "uploaded_tts_1"}, request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent_messages.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent_messages)}"}]}, request=request)
        return httpx.Response(404, request=request)

    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={"text": "Mwen ap rive nan 15 minit", "language_code": "hat", "words": []},
                request=request,
            )
        if request.url.path.startswith("/v1/text-to-speech/"):
            return httpx.Response(200, content=b"OggS-SPANISH-TTS", request=request)
        return httpx.Response(404, request=request)

    async def tr_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "Llego en 15 minutos"}}]},
            request=request,
        )

    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        voice_enabled=True,
        voice_tts_reply_enabled=True,
        translation_enabled=True,
        translation_api_key="test-tr-key",
        channel_mode="whatsapp",
        whatsapp_access_token="meta-tok",
        whatsapp_phone_number_id=PHONE_NUMBER_ID,
        whatsapp_app_secret=APP_SECRET,
        whatsapp_verify_token=VERIFY_TOKEN,
        whatsapp_allowed_numbers=(CONTRACTOR_PHONE, WORKER_HT_PHONE),
        whatsapp_contractor_number=CONTRACTOR_PHONE,
    )
    v_cfg = _voice_cfg(tmp_path)
    app = create_app(
        settings=settings,
        voice_adapter=ElevenLabsVoiceAdapter(
            voice_settings=v_cfg,
            client=ElevenLabsClient(v_cfg, async_transport=httpx.MockTransport(el_handler)),
        ),
        channel_adapter=WhatsAppCloudAdapter(
            access_token=settings.whatsapp_access_token,
            phone_number_id=settings.whatsapp_phone_number_id,
            app_secret=settings.whatsapp_app_secret,
            verify_token=settings.whatsapp_verify_token,
            allowed_numbers=settings.whatsapp_allowed_numbers,
            async_transport=httpx.MockTransport(meta_handler),
        ),
        translator=OpenAICompatibleTranslator(
            api_key="test-tr-key",
            async_transport=httpx.MockTransport(tr_handler),
        ),
    )

    def _post_msg(msg: dict[str, Any]) -> None:
        payload = {
            "object": "whatsapp_business_account",
            "entry": [{"changes": [{"value": {"metadata": {"phone_number_id": PHONE_NUMBER_ID}, "messages": [msg]}}]}],
        }
        raw = json.dumps(payload).encode("utf-8")
        resp = client.post(
            "/api/webhooks/whatsapp",
            content=raw,
            headers={"X-Hub-Signature-256": _sign(raw), "Content-Type": "application/json"},
        )
        assert resp.status_code == 200

    with TestClient(app) as client:
        # Contratista fija idioma en español.
        _post_msg({"id": "m_lang_c", "from": CONTRACTOR_PHONE, "type": "text", "text": {"body": "IDIOMA ES"}})
        # Trabajador fija idioma en criollo haitiano.
        _post_msg({"id": "m_lang_w", "from": WORKER_HT_PHONE, "type": "text", "text": {"body": "LANG HT"}})
        assert "kreyòl ayisyen" in sent_messages[-1]["text"]["body"]

        # Trabajador envía nota de voz libre en creolé -> STT auto-detecta ht -> traduce a es ->
        # contratista recibe texto + audio TTS en español, y trabajador recibe confirmación en creolé.
        sent_messages.clear()
        _post_msg(
            {
                "id": "m_audio_w",
                "from": WORKER_HT_PHONE,
                "type": "audio",
                "audio": {"id": "media_ht_free", "mime_type": "audio/ogg"},
            }
        )
        assert len(sent_messages) == 3
        assert sent_messages[0]["to"] == CONTRACTOR_PHONE
        assert sent_messages[0]["type"] == "text"
        assert sent_messages[0]["text"]["body"] == "Llego en 15 minutos"
        assert sent_messages[1]["to"] == CONTRACTOR_PHONE
        assert sent_messages[1]["type"] == "audio"
        assert sent_messages[2]["to"] == WORKER_HT_PHONE
        assert "panyòl" in sent_messages[2]["text"]["body"]

        # Verificar /api/capabilities (autenticado) incluye translation y /api/voice/* sigue 404 (C21).
        from conftest import seed_tenant
        from yunta.db import connect

        conn = connect(settings.database_path)
        seed_tenant(conn, tenant_id="T01")
        conn.execute(
            "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
            "VALUES ('TOK-BI', 'T01', 'CONTRACTOR', 'C01', 'CONTRACTOR', '2099-01-01T00:00:00Z', '2026-12-06T00:00:00Z')"
        )
        conn.close()

        caps = client.get("/api/capabilities", headers={"X-Demo-Access": "TOK-BI"}).json()
        assert caps["integrations"]["translation"]["status"] == "LIVE_UNVERIFIED"
        assert caps["integrations"]["voice"]["details"]["auto_detect_language"] is True
        assert client.get("/api/voice/health").status_code == 404
        assert mask_subject_ref(WORKER_HT_PHONE).startswith("wa_")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
