"""Pruebas E2E para Twilio WhatsApp Sandbox: firma proxy, audio es/ht, auto-despacho y Core."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode

import httpx
from fastapi.testclient import TestClient

from conftest import BASE
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings
from yunta import config as yunta_config
from yunta.api.deps import get_clock
from yunta.api.openapi import operation_ids
from yunta.config import Settings, get_settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import seed_demo
from yunta.integrations.contracts import OutboundMessage
from yunta.integrations.twilio_whatsapp import (
    TwilioWhatsAppAdapter,
    compute_twilio_signature,
    verify_twilio_signature,
)
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.main import create_app

ACCOUNT_SID = "AC00000000000000000000000000000000"
AUTH_TOKEN = "twilio-test-auth-secret"
SANDBOX_FROM = "whatsapp:+14155238886"
W01_PHONE = "56911118801"
W02_PHONE = "56911118802"
PUBLIC_WEBHOOK_URL = "https://yunta-production.up.railway.app/api/webhooks/twilio"


def _post_twilio(
    client: TestClient,
    params: dict[str, str],
    *,
    sign_url: str = PUBLIC_WEBHOOK_URL,
    auth_token: str = AUTH_TOKEN,
    extra_headers: dict[str, str] | None = None,
) -> Any:
    encoded = urlencode(params)
    sig = compute_twilio_signature(sign_url, params, auth_token)
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Twilio-Signature": sig,
        "X-Forwarded-Proto": "https",
        "X-Forwarded-Host": "yunta-production.up.railway.app",
    }
    if extra_headers:
        headers.update(extra_headers)
    return client.post("/api/webhooks/twilio", content=encoded, headers=headers)


def _build_twilio_app(tmp_path: Path, *, twilio_handler, el_handler=None):
    clock = FrozenClock(BASE)
    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://api.twilio.com/",
        egress_timeout_s=5.0,
        voice_enabled=el_handler is not None,
        voice_tts_reply_enabled=False,
        voice_echo_ttl_seconds=180,
        channel_mode="twilio_whatsapp",
        whatsapp_allowed_numbers=(W01_PHONE, W02_PHONE),
        whatsapp_worker_map=(("W01", W01_PHONE), ("W02", W02_PHONE)),
        whatsapp_interactive_buttons=False,
        whatsapp_auto_dispatch=True,
        twilio_account_sid=ACCOUNT_SID,
        twilio_auth_token=AUTH_TOKEN,
        twilio_whatsapp_from=SANDBOX_FROM,
    )
    voice_cfg = VoiceSettings(
        api_key="el-twilio-key",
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
    channel_adapter = TwilioWhatsAppAdapter(
        account_sid=ACCOUNT_SID,
        auth_token=AUTH_TOKEN,
        whatsapp_from=SANDBOX_FROM,
        allowed_numbers=(W01_PHONE, W02_PHONE),
        async_transport=httpx.MockTransport(twilio_handler),
    )
    app = create_app(
        settings=settings,
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
    )
    app.dependency_overrides[get_clock] = lambda: clock
    return app, settings, clock


def test_twilio_get_settings_and_openapi_health(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CHANNEL_MODE", "twilio")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", ACCOUNT_SID)
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", AUTH_TOKEN)
    monkeypatch.delenv("WHATSAPP_AUTO_DISPATCH", raising=False)
    monkeypatch.delenv("WHATSAPP_INTERACTIVE_BUTTONS", raising=False)
    loaded = get_settings()
    assert loaded.channel_mode == "twilio_whatsapp"
    assert loaded.whatsapp_auto_dispatch is True
    assert loaded.whatsapp_interactive_buttons is False

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, request=request)

    app, _, _ = _build_twilio_app(tmp_path, twilio_handler=handler)
    with TestClient(app) as client:
        schema = client.get("/openapi.json").json()
        ids = operation_ids(schema)
        assert len(ids) == len(set(ids))
        assert "twilio_webhook_receive" in ids

        salud = client.get("/api/salud").json()
        assert salud["capacidades"]["canal"]["modo"] == "twilio_whatsapp"
        assert salud["capacidades"]["canal"]["estado"] == "LIVE_UNVERIFIED"
        text = str(salud).lower()
        for forbidden in ("token", "password", "secret", "api_key", "authorization"):
            assert forbidden not in text


def test_twilio_signature_dedupe_voice_ht_and_core_e2e(tmp_path: Path) -> None:
    sent_forms: list[dict[str, str]] = []
    media_auth_headers: list[str | None] = []

    async def twilio_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/2010-04-01/Accounts/{ACCOUNT_SID}/Messages.json":
            form = dict(parse_qsl(request.content.decode("utf-8")))
            sent_forms.append(form)
            return httpx.Response(201, json={"sid": f"SM{len(sent_forms):030d}"}, request=request)
        if request.url.path == "/2010-04-01/Accounts/media/audio_ht":
            media_auth_headers.append(request.headers.get("authorization"))
            return httpx.Response(
                307,
                headers={"Location": "https://media.twiliocdn.com/signed/audio_ht.ogg"},
                request=request,
            )
        if request.url.host == "media.twiliocdn.com":
            media_auth_headers.append(request.headers.get("authorization"))
            return httpx.Response(
                200,
                content=b"OggS-TWILIO-HT",
                headers={"content-type": "audio/ogg"},
                request=request,
            )
        return httpx.Response(404, request=request)

    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={"text": "Wi A", "language_code": "hat", "language_probability": 0.96, "words": []},
                request=request,
            )
        return httpx.Response(404, request=request)

    app, settings, clock = _build_twilio_app(
        tmp_path,
        twilio_handler=twilio_handler,
        el_handler=el_handler,
    )
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        # 1. Firma inválida o ausente -> 401.
        bad = _post_twilio(
            client,
            {"MessageSid": "SM_BAD", "From": f"whatsapp:+{W02_PHONE}", "Body": "ESTADO"},
            auth_token="wrong-secret",
        )
        assert bad.status_code == 401

        # 2. Configurar idioma ht por texto + dedupe I6 de MessageSid repetido.
        lang_params = {"MessageSid": "SM_LANG_1", "From": f"whatsapp:+{W02_PHONE}", "Body": "LANG HT"}
        lang_resp = _post_twilio(client, lang_params)
        assert lang_resp.status_code == 200
        assert lang_resp.headers.get("content-type", "").startswith("text/xml")
        assert "<Response></Response>" in lang_resp.text
        assert _post_twilio(client, lang_params).status_code == 200
        assert len(sent_forms) == 1
        assert "kreyòl ayisyen" in sent_forms[0]["Body"]
        sent_forms.clear()

        # 3. Oferta desde Core API -> auto-despacho envía SMS/WhatsApp vía Twilio en criollo haitiano.
        offer = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W02", "idempotency_key": "tw-off-w02"},
        )
        assert offer.status_code == 201
        assignment_id = offer.json()["id"]
        assert len(sent_forms) == 1
        assert sent_forms[0]["From"] == SANDBOX_FROM
        assert sent_forms[0]["To"] == f"whatsapp:+{W02_PHONE}"
        assert "Òf travay A" in sent_forms[0]["Body"]
        sent_forms.clear()

        # 4. Nota de voz entrante (redirect sin filtrar Basic Auth) -> eco escrito ht sin confirmar todavía.
        voice_in = _post_twilio(
            client,
            {
                "MessageSid": "SM_AUDIO_HT",
                "From": f"whatsapp:+{W02_PHONE}",
                "NumMedia": "1",
                "MediaUrl0": "https://api.twilio.com/2010-04-01/Accounts/media/audio_ht",
                "MediaContentType0": "audio/ogg",
            },
        )
        assert voice_in.status_code == 200
        # Primer hop autenticado con Basic Auth; segundo hop tras redirect sin Basic Auth.
        assert media_auth_headers[0] is not None and media_auth_headers[0].startswith("Basic ")
        assert media_auth_headers[1] is None
        assert len(sent_forms) == 1
        assert "Mwen konprann: WI A" in sent_forms[0]["Body"]
        assert client.get(f"/api/assignments/{assignment_id}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "OFERTA_ENVIADA"
        sent_forms.clear()

        # 5. Respuesta "1" -> confirma atómicamente en Core con TR-A y envía recibo en ht.
        confirm_in = _post_twilio(
            client,
            {"MessageSid": "SM_CONFIRM_1", "From": f"whatsapp:+{W02_PHONE}", "Body": "1"},
        )
        assert confirm_in.status_code == 200
        confirmed = client.get(f"/api/assignments/{assignment_id}", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert confirmed["state"] == "CONFIRMADA"
        assert confirmed["transport_option_id"] == "TR-A"
        assert "Plas ou konfime nan travay A" in sent_forms[0]["Body"]


def test_twilio_cancelacion_d4_recuperacion_y_status_callback(tmp_path: Path) -> None:
    sent_forms: list[dict[str, str]] = []

    async def twilio_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/2010-04-01/Accounts/{ACCOUNT_SID}/Messages.json":
            sent_forms.append(dict(parse_qsl(request.content.decode("utf-8"))))
            return httpx.Response(201, json={"sid": f"SM{len(sent_forms):030d}"}, request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_twilio_app(tmp_path, twilio_handler=twilio_handler)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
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

        assert _post_twilio(client, {"MessageSid": "SM_W1_SI", "From": f"whatsapp:+{W01_PHONE}", "Body": "SI A"}).status_code == 200
        assert _post_twilio(client, {"MessageSid": "SM_W2_SI", "From": f"whatsapp:+{W02_PHONE}", "Body": "SI A"}).status_code == 200
        assert client.get(f"/api/assignments/{o2['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "EN_ESPERA"
        sent_forms.clear()

        # Cancelación D4 en 2 pasos -> libera cupo y auto-recupera a W02 vía Twilio.
        assert _post_twilio(client, {"MessageSid": "SM_C1", "From": f"whatsapp:+{W01_PHONE}", "Body": "CANCELAR A"}).status_code == 200
        assert "SI CANCELO A" in sent_forms[0]["Body"]
        sent_forms.clear()

        assert _post_twilio(client, {"MessageSid": "SM_C2", "From": f"whatsapp:+{W01_PHONE}", "Body": "SI CANCELO A"}).status_code == 200
        assert client.get(f"/api/assignments/{o1['id']}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CANCELADA"
        assert any(m["To"] == f"whatsapp:+{W02_PHONE}" and "Oferta faena A" in m["Body"] for m in sent_forms)

        # Status callback de Twilio queda persistido en provider_inbox.
        st = _post_twilio(
            client,
            {"MessageSid": "SM_STATUS_1", "MessageStatus": "delivered", "To": f"whatsapp:+{W02_PHONE}"},
        )
        assert st.status_code == 200

    conn = connect(settings.database_path)
    try:
        rows = conn.execute("SELECT COUNT(*) FROM provider_inbox WHERE provider = 'twilio_whatsapp'").fetchone()[0]
        assert rows == 1
    finally:
        conn.close()


def test_twilio_send_extracts_error_code_and_shallow_config_path_safe(monkeypatch) -> None:
    monkeypatch.setattr(yunta_config, "__file__", "/srv/yunta/config.py")
    yunta_config._load_local_env()

    async def err_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={"code": 63007, "message": "Channel not found"},
            request=request,
        )

    adapter = TwilioWhatsAppAdapter(
        account_sid=ACCOUNT_SID,
        auth_token=AUTH_TOKEN,
        whatsapp_from=SANDBOX_FROM,
        allowed_numbers=(W01_PHONE,),
        async_transport=httpx.MockTransport(err_handler),
    )
    res = asyncio.run(
        adapter.send(
            OutboundMessage(
                outbox_id="out_err_1",
                dedupe_key="dedupe_err_1",
                recipient_ref=W01_PHONE,
                kind="TEXT",
                text="Hola",
                locale="es",
                correlation_id="corr_1",
                epoch="demo",
            )
        )
    )
    assert res.status == "FAILED"
    assert res.retryable is False
    assert res.error_code == "http_400:63007"


def test_twilio_trial_21654_falls_back_to_twiml_reply_and_supports_get(tmp_path: Path) -> None:
    async def trial_21654_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={"code": 21654, "message": "ContentSid Required"},
            request=request,
        )

    app, settings, clock = _build_twilio_app(tmp_path, twilio_handler=trial_21654_handler)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        # 1. POST con rechazo REST 21654 -> responde directamente vía TwiML <Message>.
        post_resp = _post_twilio(
            client,
            {"MessageSid": "SM_TWIML_1", "From": f"whatsapp:+{W01_PHONE}", "Body": "ESTADO"},
        )
        assert post_resp.status_code == 200
        assert post_resp.headers.get("content-type", "").startswith("text/xml")
        assert "<Response><Message>" in post_resp.text
        assert "ofertas ni cupos registrados" in post_resp.text
        assert "</Message></Response>" in post_resp.text

        # 2. GET firmado con query params -> también procesa y responde vía TwiML <Message>.
        query = urlencode({"MessageSid": "SM_TWIML_GET_1", "From": f"whatsapp:+{W01_PHONE}", "Body": "AYUDA"})
        full_get_url = f"{PUBLIC_WEBHOOK_URL}?{query}"
        get_sig = compute_twilio_signature(full_get_url, {}, AUTH_TOKEN)
        get_resp = client.get(
            f"/api/webhooks/twilio?{query}",
            headers={
                "X-Twilio-Signature": get_sig,
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Host": "yunta-production.up.railway.app",
            },
        )
        assert get_resp.status_code == 200
        assert get_resp.headers.get("content-type", "").startswith("text/xml")
        assert "<Response><Message>" in get_resp.text
        assert "Comandos válidos:" in get_resp.text
        assert "SI &lt;codigo&gt;" in get_resp.text

        # 3. Variante de puerto :443 aceptada + diagnóstico en /api/salud sin PII ni secretos.
        port_url = "https://yunta-production.up.railway.app:443/api/webhooks/twilio"
        port_params = {"MessageSid": "SM_PORT_443", "From": f"whatsapp:+{W01_PHONE}", "Body": "ESTADO"}
        assert verify_twilio_signature(
            PUBLIC_WEBHOOK_URL,
            port_params,
            compute_twilio_signature(port_url, port_params, AUTH_TOKEN),
            AUTH_TOKEN,
        )
        port_resp = _post_twilio(client, port_params, sign_url=port_url)
        assert port_resp.status_code == 200
        assert "<Response><Message>" in port_resp.text

        salud = client.get("/api/salud").json()
        diag = salud["capacidades"]["canal"]["diagnostico_webhook"]
        assert diag["hits"] >= 3
        assert diag["last_sig_ok"] is True
        assert diag["last_status"] == 200
        assert diag["last_twiml_count"] == 1
        assert "Body" in diag["last_keys"]
        salud_text = str(salud).lower()
        assert W01_PHONE not in salud_text
        for forbidden in ("token", "password", "secret", "api_key", "authorization"):
            assert forbidden not in salud_text
