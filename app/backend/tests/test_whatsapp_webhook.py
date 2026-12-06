"""Pruebas del webhook firmado de WhatsApp Cloud API, deduplicación I6, SSRF y flujo de audio D23."""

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
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.integrations.whatsapp import (
    MediaDownloadError,
    WhatsAppCloudAdapter,
    validate_meta_media_url,
)
from yunta.main import create_app

APP_SECRET = "test-meta-app-secret"
VERIFY_TOKEN = "test-verify-token"
PHONE_NUMBER_ID = "100200300400"
ALLOWED_PHONE = "56911112222"


def _sign(body: bytes, secret: str = APP_SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def _whatsapp_settings(tmp_path: Path, *, voice_enabled: bool = True) -> Settings:
    return Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        voice_enabled=voice_enabled,
        voice_echo_ttl_seconds=180,
        channel_mode="whatsapp",
        whatsapp_access_token="meta-token-test",
        whatsapp_phone_number_id=PHONE_NUMBER_ID,
        whatsapp_app_secret=APP_SECRET,
        whatsapp_verify_token=VERIFY_TOKEN,
        whatsapp_graph_version="v21.0",
        whatsapp_allowed_numbers=(ALLOWED_PHONE,),
    )


def _webhook_payload(
    *,
    messages: list[dict[str, Any]] | None = None,
    statuses: list[dict[str, Any]] | None = None,
    phone_number_id: str = PHONE_NUMBER_ID,
) -> dict[str, Any]:
    value: dict[str, Any] = {"metadata": {"phone_number_id": phone_number_id}}
    if messages is not None:
        value["messages"] = messages
    if statuses is not None:
        value["statuses"] = statuses
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": value}]}]}


def test_webhook_get_challenge_verification(tmp_path: Path) -> None:
    app = create_app(settings=_whatsapp_settings(tmp_path))
    with TestClient(app) as client:
        ok = client.get(
            "/api/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": VERIFY_TOKEN,
                "hub.challenge": "123456789",
            },
        )
        assert ok.status_code == 200
        assert ok.text == "123456789"

        bad = client.get(
            "/api/webhooks/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong-token",
                "hub.challenge": "123456789",
            },
        )
        assert bad.status_code == 403


def test_a06_d12_invalid_signature_rejected_before_parsing(tmp_path: Path) -> None:
    app = create_app(settings=_whatsapp_settings(tmp_path))
    with TestClient(app) as client:
        raw = b"{not-even-valid-json"
        missing = client.post("/api/webhooks/whatsapp", content=raw)
        assert missing.status_code == 401

        wrong = client.post(
            "/api/webhooks/whatsapp",
            content=raw,
            headers={"X-Hub-Signature-256": _sign(raw, secret="wrong-secret")},
        )
        assert wrong.status_code == 401


def test_audio_webhook_to_written_echo_and_confirmation_and_i6_replay(tmp_path: Path) -> None:
    sent_payloads: list[dict[str, Any]] = []
    stt_calls = 0

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v21.0/media_audio_01":
            return httpx.Response(
                200,
                json={
                    "url": "https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=1",
                    "mime_type": "audio/ogg",
                },
                request=request,
            )
        if request.url.host == "lookaside.fbsbx.com":
            return httpx.Response(200, content=b"OggS-VOICE-NOTE-BYTES", request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent_payloads.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": "wamid.out.1"}]}, request=request)
        return httpx.Response(404, request=request)

    async def elevenlabs_handler(request: httpx.Request) -> httpx.Response:
        nonlocal stt_calls
        if request.url.path == "/v1/speech-to-text":
            stt_calls += 1
            return httpx.Response(
                200,
                json={"text": "SI A", "language_code": "spa", "language_probability": 0.97, "words": []},
                request=request,
            )
        return httpx.Response(404, request=request)

    settings = _whatsapp_settings(tmp_path, voice_enabled=True)
    voice_cfg = VoiceSettings(
        api_key="test-key",
        audio_dir=tmp_path / "never_created",
    )
    voice_adapter = ElevenLabsVoiceAdapter(
        voice_settings=voice_cfg,
        client=ElevenLabsClient(voice_cfg, async_transport=httpx.MockTransport(elevenlabs_handler)),
    )
    channel_adapter = WhatsAppCloudAdapter(
        access_token=settings.whatsapp_access_token,
        phone_number_id=settings.whatsapp_phone_number_id,
        app_secret=settings.whatsapp_app_secret,
        verify_token=settings.whatsapp_verify_token,
        graph_version=settings.whatsapp_graph_version,
        allowed_numbers=settings.whatsapp_allowed_numbers,
        async_transport=httpx.MockTransport(meta_handler),
    )

    app = create_app(
        settings=settings,
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
    )

    with TestClient(app) as client:
        # 1. Nota de voz entrante -> descarga en memoria -> STT -> eco escrito (NO confirma directo).
        audio_payload = _webhook_payload(
            messages=[
                {
                    "id": "wamid.audio.1",
                    "from": ALLOWED_PHONE,
                    "timestamp": "1796537000",
                    "type": "audio",
                    "audio": {"id": "media_audio_01", "mime_type": "audio/ogg"},
                }
            ]
        )
        raw_audio = json.dumps(audio_payload).encode("utf-8")
        resp1 = client.post(
            "/api/webhooks/whatsapp",
            content=raw_audio,
            headers={"X-Hub-Signature-256": _sign(raw_audio), "Content-Type": "application/json"},
        )
        assert resp1.status_code == 200
        assert resp1.json() == {"ok": True, "processed": 1, "deduplicated": 0}
        assert stt_calls == 1
        assert len(sent_payloads) == 1
        assert "Entendí: SI A" in sent_payloads[0]["text"]["body"]
        assert "Responde 1 para confirmar" in sent_payloads[0]["text"]["body"]
        assert not voice_cfg.audio_dir.exists()

        # 2. Replay duplicado del mismo webhook (I6 / A03) -> 200 sin re-invocar STT ni reenviar.
        resp_dup = client.post(
            "/api/webhooks/whatsapp",
            content=raw_audio,
            headers={"X-Hub-Signature-256": _sign(raw_audio), "Content-Type": "application/json"},
        )
        assert resp_dup.status_code == 200
        assert resp_dup.json() == {"ok": True, "processed": 0, "deduplicated": 1}
        assert stt_calls == 1
        assert len(sent_payloads) == 1

        # 3. Respuesta escrita "1" confirma el eco pendiente.
        confirm_payload = _webhook_payload(
            messages=[
                {
                    "id": "wamid.text.2",
                    "from": ALLOWED_PHONE,
                    "timestamp": "1796537020",
                    "type": "text",
                    "text": {"body": "1"},
                }
            ]
        )
        raw_confirm = json.dumps(confirm_payload).encode("utf-8")
        resp2 = client.post(
            "/api/webhooks/whatsapp",
            content=raw_confirm,
            headers={"X-Hub-Signature-256": _sign(raw_confirm), "Content-Type": "application/json"},
        )
        assert resp2.status_code == 200
        assert len(sent_payloads) == 2
        assert "Confirmación escrita recibida" in sent_payloads[1]["text"]["body"]


def test_audio_webhook_when_voice_disabled_degrades_cleanly_to_text(tmp_path: Path) -> None:
    sent_payloads: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent_payloads.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": "wamid.out.2"}]}, request=request)
        return httpx.Response(404, request=request)

    settings = _whatsapp_settings(tmp_path, voice_enabled=False)
    channel_adapter = WhatsAppCloudAdapter(
        access_token=settings.whatsapp_access_token,
        phone_number_id=settings.whatsapp_phone_number_id,
        app_secret=settings.whatsapp_app_secret,
        verify_token=settings.whatsapp_verify_token,
        allowed_numbers=settings.whatsapp_allowed_numbers,
        async_transport=httpx.MockTransport(meta_handler),
    )
    app = create_app(settings=settings, channel_adapter=channel_adapter)

    with TestClient(app) as client:
        payload = _webhook_payload(
            messages=[
                {
                    "id": "wamid.audio.disabled",
                    "from": ALLOWED_PHONE,
                    "type": "audio",
                    "audio": {"id": "media_x", "mime_type": "audio/ogg"},
                }
            ]
        )
        raw = json.dumps(payload).encode("utf-8")
        resp = client.post(
            "/api/webhooks/whatsapp",
            content=raw,
            headers={"X-Hub-Signature-256": _sign(raw), "Content-Type": "application/json"},
        )
        assert resp.status_code == 200
        assert len(sent_payloads) == 1
        assert "desactivado" in sent_payloads[0]["text"]["body"].lower()


def test_foreign_phone_id_unauthorized_sender_and_delivery_status(tmp_path: Path) -> None:
    sent_payloads: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        sent_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"messages": [{"id": "wamid.out.3"}]}, request=request)

    settings = _whatsapp_settings(tmp_path, voice_enabled=False)
    channel_adapter = WhatsAppCloudAdapter(
        access_token=settings.whatsapp_access_token,
        phone_number_id=settings.whatsapp_phone_number_id,
        app_secret=settings.whatsapp_app_secret,
        verify_token=settings.whatsapp_verify_token,
        allowed_numbers=settings.whatsapp_allowed_numbers,
        async_transport=httpx.MockTransport(meta_handler),
    )
    app = create_app(settings=settings, channel_adapter=channel_adapter)

    with TestClient(app) as client:
        # 1. phone_number_id ajeno -> ignorado.
        foreign = json.dumps(
            _webhook_payload(
                phone_number_id="999999999",
                messages=[{"id": "m1", "from": ALLOWED_PHONE, "type": "text", "text": {"body": "SI A"}}],
            )
        ).encode("utf-8")
        r1 = client.post(
            "/api/webhooks/whatsapp",
            content=foreign,
            headers={"X-Hub-Signature-256": _sign(foreign)},
        )
        assert r1.status_code == 200 and r1.json()["processed"] == 0

        # 2. Remitente fuera de allowlist -> ignorado sin filtrar datos.
        unauth = json.dumps(
            _webhook_payload(
                messages=[{"id": "m2", "from": "56999998888", "type": "text", "text": {"body": "SI A"}}],
            )
        ).encode("utf-8")
        r2 = client.post(
            "/api/webhooks/whatsapp",
            content=unauth,
            headers={"X-Hub-Signature-256": _sign(unauth)},
        )
        assert r2.status_code == 200 and r2.json()["processed"] == 0

        # 3. Delivery status -> persistido, nunca envía respuesta ni confirma.
        status_body = json.dumps(
            _webhook_payload(
                statuses=[{"id": "wamid.out.1", "status": "delivered", "recipient_id": ALLOWED_PHONE}]
            )
        ).encode("utf-8")
        r3 = client.post(
            "/api/webhooks/whatsapp",
            content=status_body,
            headers={"X-Hub-Signature-256": _sign(status_body)},
        )
        assert r3.status_code == 200 and r3.json()["processed"] == 1
        assert len(sent_payloads) == 0


def test_ssrf_and_oversized_media_guards() -> None:
    for unsafe_url in (
        "http://127.0.0.1/secret",
        "https://127.0.0.1/secret",
        "https://169.254.169.254/latest/meta-data/",
        "https://localhost/internal",
        "https://evil.example.com/audio.ogg",
        "http://lookaside.fbsbx.com/audio.ogg",
    ):
        with pytest.raises(MediaDownloadError) as exc_info:
            validate_meta_media_url(unsafe_url)
        assert exc_info.value.error_code == "unsafe_media_url"

    assert validate_meta_media_url("https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=1")


@pytest.mark.anyio
async def test_fetch_media_rejects_oversized_stream() -> None:
    async def oversized_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v21.0/big_audio":
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/media/big", "mime_type": "audio/ogg"},
                request=request,
            )
        return httpx.Response(200, content=b"x" * 1024, request=request)

    adapter = WhatsAppCloudAdapter(
        access_token="tok",
        phone_number_id=PHONE_NUMBER_ID,
        app_secret=APP_SECRET,
        verify_token=VERIFY_TOKEN,
        max_media_bytes=256,
        async_transport=httpx.MockTransport(oversized_handler),
    )
    with pytest.raises(MediaDownloadError) as exc_info:
        await adapter.fetch_media("big_audio")
    assert exc_info.value.error_code == "file_too_large"


def test_capabilities_and_salud_expose_status_without_secrets(tmp_path: Path) -> None:
    settings = _whatsapp_settings(tmp_path, voice_enabled=False)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        # /api/capabilities exige autenticación demo (C12/C19).
        assert client.get("/api/capabilities").status_code == 401

        from conftest import seed_tenant
        from yunta.db import connect

        conn = connect(settings.database_path)
        seed_tenant(conn, tenant_id="T01")
        conn.execute(
            "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
            "VALUES ('TOK-CAP', 'T01', 'CONTRACTOR', 'C01', 'CONTRACTOR', '2099-01-01T00:00:00Z', '2026-12-06T00:00:00Z')"
        )
        conn.close()

        caps = client.get("/api/capabilities", headers={"X-Demo-Access": "TOK-CAP"})
        assert caps.status_code == 200
        body = caps.json()
        assert body["integrations"]["voice"]["status"] == "DISABLED"
        assert body["integrations"]["channel"]["status"] == "LIVE_UNVERIFIED"
        assert body["integrations"]["channel"]["mode"] == "whatsapp"
        # Ningún secreto filtrado en las respuestas.
        raw_caps = json.dumps(body)
        assert APP_SECRET not in raw_caps
        assert VERIFY_TOKEN not in raw_caps
        assert "meta-token-test" not in raw_caps

        salud = client.get("/api/salud").json()
        assert salud["estado"] == "ok"
        assert salud["capacidades"]["voz"]["estado"] == "DISABLED"
        assert salud["capacidades"]["canal"]["modo"] == "whatsapp"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
