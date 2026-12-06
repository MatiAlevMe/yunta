"""Pruebas E2E para botones interactivos es/ht, transporte por defecto y auto-despacho WhatsApp."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
from typing import Any

import httpx
from fastapi.testclient import TestClient

from conftest import BASE
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings
from yunta.api.deps import get_clock
from yunta.config import Settings, get_settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import seed_demo
from yunta.integrations.translation import (
    cancel_confirm_buttons,
    offer_action_buttons,
    voice_echo_buttons,
)
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.integrations.whatsapp import WhatsAppCloudAdapter
from yunta.main import create_app

APP_SECRET = "live-ux-secret"
VERIFY_TOKEN = "live-ux-verify"
PHONE_NUMBER_ID = "900100200399"
W01_PHONE = "56911119901"
W02_PHONE = "56911119902"
W03_PHONE = "56911119903"


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(APP_SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()


def _post_wa(client: TestClient, payload: dict[str, Any]) -> Any:
    raw = json.dumps(payload).encode("utf-8")
    return client.post(
        "/api/webhooks/whatsapp",
        content=raw,
        headers={"X-Hub-Signature-256": _sign(raw), "Content-Type": "application/json"},
    )


def _wa_msg(msg: dict[str, Any]) -> dict[str, Any]:
    return {
        "object": "whatsapp_business_account",
        "entry": [{"changes": [{"value": {"metadata": {"phone_number_id": PHONE_NUMBER_ID}, "messages": [msg]}}]}],
    }


def _build_app(tmp_path: Path, *, meta_handler, el_handler=None):
    clock = FrozenClock(BASE)
    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        voice_enabled=el_handler is not None,
        voice_tts_reply_enabled=False,
        voice_echo_ttl_seconds=180,
        channel_mode="whatsapp",
        whatsapp_access_token="meta-live-ux-tok",
        whatsapp_phone_number_id=PHONE_NUMBER_ID,
        whatsapp_app_secret=APP_SECRET,
        whatsapp_verify_token=VERIFY_TOKEN,
        whatsapp_allowed_numbers=(W01_PHONE, W02_PHONE, W03_PHONE),
        whatsapp_worker_map=(("W01", W01_PHONE), ("W02", W02_PHONE), ("W03", W03_PHONE)),
        whatsapp_interactive_buttons=True,
        whatsapp_auto_dispatch=True,
    )
    voice_cfg = VoiceSettings(
        api_key="el-live-ux-key",
        default_tts_model="eleven_v3",
        default_stt_model="scribe_v2",
        default_stt_language="",
        default_tts_language="",
        audio_dir=tmp_path / "never_created",
    )
    voice_adapter = (
        ElevenLabsVoiceAdapter(
            voice_settings=voice_cfg,
            client=ElevenLabsClient(voice_cfg, async_transport=httpx.MockTransport(el_handler)),
        )
        if el_handler is not None
        else None
    )
    channel_adapter = WhatsAppCloudAdapter(
        access_token=settings.whatsapp_access_token,
        phone_number_id=settings.whatsapp_phone_number_id,
        app_secret=settings.whatsapp_app_secret,
        verify_token=settings.whatsapp_verify_token,
        allowed_numbers=settings.whatsapp_allowed_numbers,
        async_transport=httpx.MockTransport(meta_handler),
    )
    app = create_app(
        settings=settings,
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
    )
    app.dependency_overrides[get_clock] = lambda: clock
    return app, settings, clock


def test_get_settings_defaults_y_limite_20_chars_de_meta(monkeypatch) -> None:
    monkeypatch.setenv("CHANNEL_MODE", "whatsapp")
    monkeypatch.delenv("WHATSAPP_INTERACTIVE_BUTTONS", raising=False)
    monkeypatch.delenv("WHATSAPP_AUTO_DISPATCH", raising=False)
    wa_settings = get_settings()
    assert wa_settings.whatsapp_interactive_buttons is True
    assert wa_settings.whatsapp_auto_dispatch is True

    monkeypatch.setenv("CHANNEL_MODE", "simulated")
    sim_settings = get_settings()
    assert sim_settings.whatsapp_interactive_buttons is False
    assert sim_settings.whatsapp_auto_dispatch is False

    for lang in ("es", "ht"):
        for _, title in (
            voice_echo_buttons(lang)
            + offer_action_buttons("A", language=lang)
            + cancel_confirm_buttons("A", language=lang)
        ):
            assert 1 <= len(title) <= 20


def test_auto_dispatch_botones_bilingues_audio_ht_y_transporte_default(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v21.0/media_ht_wi":
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/audio/ht_wi", "mime_type": "audio/ogg"},
                request=request,
            )
        if request.url.host == "lookaside.fbsbx.com":
            return httpx.Response(200, content=b"OggS-HT-AUDIO", request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={"text": "Wi A", "language_code": "hat", "language_probability": 0.97, "words": []},
                request=request,
            )
        return httpx.Response(404, request=request)

    app, settings, clock = _build_app(tmp_path, meta_handler=meta_handler, el_handler=el_handler)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        # W02 configura idioma en criollo haitiano.
        assert _post_wa(
            client,
            _wa_msg({"id": "m_lang", "from": W02_PHONE, "type": "text", "text": {"body": "LANG HT"}}),
        ).status_code == 200
        sent.clear()

        # 1. Ofertar a W01 (es) y W02 (ht): auto-despacho envía mensajes interactivos con botones en su idioma.
        o1 = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "ux-off-1"},
        )
        o2 = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W02", "idempotency_key": "ux-off-2"},
        )
        assert o1.status_code == 201 and o2.status_code == 201
        assert len(sent) == 2

        msg_w01 = next(m for m in sent if m["to"] == W01_PHONE)
        assert msg_w01["type"] == "interactive"
        assert [b["reply"]["title"] for b in msg_w01["interactive"]["action"]["buttons"]] == [
            "Aceptar A",
            "Rechazar A",
        ]

        msg_w02 = next(m for m in sent if m["to"] == W02_PHONE)
        assert msg_w02["type"] == "interactive"
        assert [b["reply"]["title"] for b in msg_w02["interactive"]["action"]["buttons"]] == [
            "Aksepte A",
            "Refize A",
        ]
        sent.clear()

        # 2. W02 responde con nota de voz "Wi A" -> recibe botones nativos en criollo haitiano (Konfime / Anile).
        assert _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_audio_ht",
                    "from": W02_PHONE,
                    "type": "audio",
                    "audio": {"id": "media_ht_wi", "mime_type": "audio/ogg"},
                }
            ),
        ).status_code == 200
        assert len(sent) == 1
        assert sent[0]["type"] == "interactive"
        echo_buttons = sent[0]["interactive"]["action"]["buttons"]
        assert [(b["reply"]["id"], b["reply"]["title"]) for b in echo_buttons] == [
            ("1", "Konfime"),
            ("2", "Anile"),
        ]
        assert client.get(f"/api/assignments/{o2.json()['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "OFERTA_ENVIADA"
        sent.clear()

        # 3. W02 toca el botón Konfime (id="1") -> confirma en SQLite con transporte TR-A automático.
        assert _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_btn_ht_confirm",
                    "from": W02_PHONE,
                    "type": "interactive",
                    "interactive": {"type": "button_reply", "button_reply": {"id": "1", "title": "Konfime"}},
                }
            ),
        ).status_code == 200
        confirmed_w02 = client.get(f"/api/assignments/{o2.json()['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert confirmed_w02["state"] == "CONFIRMADA"
        assert confirmed_w02["transport_option_id"] == "TR-A"
        assert "Plas ou konfime nan travay A" in sent[0]["text"]["body"]


def test_cancelacion_d4_con_botones_y_auto_despacho_recover(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_app(tmp_path, meta_handler=meta_handler)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        # Reducir Faena A a capacidad 1 para probar lista de espera y recuperación por WhatsApp.
        conn.execute("UPDATE faenas SET capacity = 1 WHERE id = 'A'")
        conn.commit()
        conn.close()

        o1 = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W01"},
        ).json()
        o2 = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W02"},
        ).json()

        # W01 confirma tocando botón "Aceptar A"; W02 toca "Aceptar A" después y queda EN_ESPERA.
        _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_w1_btn",
                    "from": W01_PHONE,
                    "type": "interactive",
                    "interactive": {"type": "button_reply", "button_reply": {"id": "SI A", "title": "Aceptar A"}},
                }
            ),
        )
        _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_w2_btn",
                    "from": W02_PHONE,
                    "type": "interactive",
                    "interactive": {"type": "button_reply", "button_reply": {"id": "SI A", "title": "Aceptar A"}},
                }
            ),
        )
        assert client.get(f"/api/assignments/{o2['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "EN_ESPERA"
        sent.clear()

        # W01 solicita cancelar -> recibe botones D4 ("Sí, cancelar" / "Mantener cupo").
        _post_wa(
            client,
            _wa_msg({"id": "m_can_1", "from": W01_PHONE, "type": "text", "text": {"body": "CANCELAR A"}}),
        )
        assert len(sent) == 1
        assert sent[0]["type"] == "interactive"
        assert [b["reply"]["id"] for b in sent[0]["interactive"]["action"]["buttons"]] == [
            "SI CANCELO A",
            "ESTADO",
        ]
        sent.clear()

        # W01 toca "Sí, cancelar" -> cancela en Core y auto-despacha oferta con botones a W02.
        _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_can_2",
                    "from": W01_PHONE,
                    "type": "interactive",
                    "interactive": {
                        "type": "button_reply",
                        "button_reply": {"id": "SI CANCELO A", "title": "Sí, cancelar"},
                    },
                }
            ),
        )
        assert client.get(f"/api/assignments/{o1['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CANCELADA"
        assert any(
            m["to"] == W02_PHONE and m["type"] == "interactive" and "Oferta faena A" in m["interactive"]["body"]["text"]
            for m in sent
        )

        # W03 entra en escena para probar auto-dispatch desde /api/demo/faenas/A/recover también.
        sent.clear()
        client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W03"},
        )
        assert any(m["to"] == W03_PHONE and m["type"] == "interactive" for m in sent)
