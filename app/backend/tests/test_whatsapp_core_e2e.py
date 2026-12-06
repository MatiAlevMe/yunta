"""Pruebas E2E completas: WhatsApp + Voz (es/ht, D23) conectados al Backend Core READY."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from conftest import BASE, seed_transport
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings
from yunta.api.deps import get_clock
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import seed_demo
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.integrations.whatsapp import WhatsAppCloudAdapter
from yunta.main import create_app
from yunta.services import faenas as faenas_svc

APP_SECRET = "e2e-meta-secret"
VERIFY_TOKEN = "e2e-verify-token"
PHONE_NUMBER_ID = "900100200300"
W01_PHONE = "56911110001"
W02_PHONE = "56911110002"
W03_PHONE = "56911110003"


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


def _build_e2e_app(
    tmp_path: Path,
    *,
    meta_handler,
    el_handler=None,
    voice_enabled: bool = True,
    tts_reply: bool = True,
    clock: FrozenClock | None = None,
) -> tuple[Any, Settings, FrozenClock]:
    active_clock = clock or FrozenClock(BASE)
    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        voice_enabled=voice_enabled,
        voice_tts_reply_enabled=tts_reply,
        voice_echo_ttl_seconds=180,
        channel_mode="whatsapp",
        whatsapp_access_token="meta-e2e-tok",
        whatsapp_phone_number_id=PHONE_NUMBER_ID,
        whatsapp_app_secret=APP_SECRET,
        whatsapp_verify_token=VERIFY_TOKEN,
        whatsapp_allowed_numbers=(W01_PHONE, W02_PHONE, W03_PHONE),
        whatsapp_worker_map=(("W01", W01_PHONE), ("W02", W02_PHONE), ("W03", W03_PHONE)),
    )
    voice_cfg = VoiceSettings(
        api_key="el-e2e-key",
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
    app.dependency_overrides[get_clock] = lambda: active_clock
    return app, settings, active_clock


def test_e2e_1_outbox_dispatch_and_text_accept_confirms_slot_with_receipt(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_e2e_app(tmp_path, meta_handler=meta_handler, voice_enabled=False, tts_reply=False)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        # 1. Contratista ofrece faena A a W01 vía API del Core.
        offer_resp = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "e2e-off-1"},
        )
        assert offer_resp.status_code == 201
        assignment_id = offer_resp.json()["id"]

        # 2. Despachar outbox -> W01 recibe oferta canónica en español por WhatsApp.
        disp = client.post("/api/jobs/dispatch", headers={"X-Demo-Access": "DEMO-C"})
        assert disp.status_code == 200
        assert disp.json()["outbox"]["sent"] == 1
        assert len(sent) == 1
        assert sent[0]["to"] == W01_PHONE
        assert "Oferta faena A" in sent[0]["text"]["body"]

        # 3. W01 responde "SI A" por webhook firmado -> confirmación atómica en Core + recibo.
        resp = _post_wa(
            client,
            _wa_msg({"id": "wamid.in.1", "from": W01_PHONE, "type": "text", "text": {"body": "SI A"}}),
        )
        assert resp.status_code == 200
        assert len(sent) == 2
        assert "Cupo confirmado en faena A" in sent[1]["text"]["body"]
        assert "Recibo R-" in sent[1]["text"]["body"]

        # 4. Verificar verdad persistida en la API del Core.
        check = client.get(f"/api/assignments/{assignment_id}", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert check["state"] == "CONFIRMADA"
        assert check["receipt"] is not None


def test_e2e_2_creole_voice_note_requires_written_echo_before_confirming_core(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v21.0/media_wi_a":
            return httpx.Response(
                200,
                json={"url": "https://lookaside.fbsbx.com/audio/wi_a", "mime_type": "audio/ogg"},
                request=request,
            )
        if request.url.host == "lookaside.fbsbx.com":
            return httpx.Response(200, content=b"OggS-CREOLE-WI-A", request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/media":
            return httpx.Response(200, json={"id": "meta_tts_media_1"}, request=request)
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={"text": "Wi A", "language_code": "hat", "language_probability": 0.96, "words": []},
                request=request,
            )
        if request.url.path.startswith("/v1/text-to-speech/"):
            return httpx.Response(200, content=b"OggS-ELEVEN-V3-CREOLE", request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_e2e_app(
        tmp_path,
        meta_handler=meta_handler,
        el_handler=el_handler,
        voice_enabled=True,
        tts_reply=True,
    )
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        # 1. W02 configura su idioma en criollo haitiano.
        _post_wa(client, _wa_msg({"id": "m_ht_lang", "from": W02_PHONE, "type": "text", "text": {"body": "LANG HT"}}))
        sent.clear()

        # 2. Contratista ofrece faena A a W02 y despacha outbox -> W02 recibe oferta en creolé + audio TTS.
        offer_resp = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": "DEMO-C"},
            json={"faena_id": "A", "worker_id": "W02"},
        )
        assignment_id = offer_resp.json()["id"]
        disp = client.post("/api/jobs/dispatch", headers={"X-Demo-Access": "DEMO-C"})
        assert disp.status_code == 200
        assert disp.json()["outbox"]["sent"] == 1
        assert disp.json()["outbox"]["audio_sent"] == 1
        assert "Òf travay A" in sent[0]["text"]["body"]
        assert sent[1]["type"] == "audio"
        sent.clear()

        # 3. W02 envía nota de voz "Wi A" -> Scribe v2 auto-detecta ht -> eco escrito D23 (NO confirma todavía!).
        _post_wa(
            client,
            _wa_msg(
                {
                    "id": "m_ht_audio",
                    "from": W02_PHONE,
                    "type": "audio",
                    "audio": {"id": "media_wi_a", "mime_type": "audio/ogg"},
                }
            ),
        )
        assert len(sent) == 1
        assert "Mwen konprann: WI A" in sent[0]["text"]["body"]
        still_offered = client.get(f"/api/assignments/{assignment_id}", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert still_offered["state"] == "OFERTA_ENVIADA"
        assert still_offered["receipt"] is None

        # 4. W02 confirma el eco respondiendo "1" -> ahora sí se confirma atómicamente en el Core!
        _post_wa(client, _wa_msg({"id": "m_ht_1", "from": W02_PHONE, "type": "text", "text": {"body": "1"}}))
        assert len(sent) == 2
        assert "Plas ou konfime nan travay A" in sent[1]["text"]["body"]
        confirmed = client.get(f"/api/assignments/{assignment_id}", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert confirmed["state"] == "CONFIRMADA"
        assert confirmed["receipt"] is not None


def test_e2e_3_waitlist_no_viajes_two_step_cancel_and_auto_fifo_recovery(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_e2e_app(tmp_path, meta_handler=meta_handler, voice_enabled=False, tts_reply=False)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        # Crear faena C con capacidad 1 para probar cupo lleno -> espera -> cancelación -> recovery FIFO.
        draft = faenas_svc.create_faena(
            conn,
            clock,
            tenant_id="T01",
            contractor_id="C01",
            title="Poda C",
            location_label="Paradero Sur",
            start_at=BASE + timedelta(days=2),
            end_at=BASE + timedelta(days=2, hours=4),
            timezone="America/Santiago",
            capacity=1,
            currency="CLP",
            declared_pay_minor=35000,
            pay_unit="JORNADA",
            required_skills=["PODA"],
            faena_id="C",
        )
        faenas_svc.publish_faena(conn, clock, faena_id="C", tenant_id="T01", expected_version=draft["version"])
        seed_transport(conn, option_id="TR-C", faena_id="C", seats=1, resource_id="BUS1")
        conn.close()

        # Ofrecer C a W01 y W02.
        a1 = client.post("/api/assignments/offer", headers={"X-Demo-Access": "DEMO-C"}, json={"faena_id": "C", "worker_id": "W01"}).json()["id"]
        a2 = client.post("/api/assignments/offer", headers={"X-Demo-Access": "DEMO-C"}, json={"faena_id": "C", "worker_id": "W02"}).json()["id"]

        # W01 acepta primero -> CONFIRMADA.
        _post_wa(client, _wa_msg({"id": "c_w1_yes", "from": W01_PHONE, "type": "text", "text": {"body": "SI C"}}))
        assert client.get(f"/api/assignments/{a1}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CONFIRMADA"

        # W02 acepta sin cupo -> EN_ESPERA + aviso inequívoco NO VIAJES.
        sent.clear()
        _post_wa(client, _wa_msg({"id": "c_w2_yes", "from": W02_PHONE, "type": "text", "text": {"body": "SI C"}}))
        assert client.get(f"/api/assignments/{a2}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "EN_ESPERA"
        assert "NO VIAJES" in sent[0]["text"]["body"]

        # W01 envía CANCELAR C (D4 paso 1) -> sigue CONFIRMADA y pide SI CANCELO C.
        sent.clear()
        _post_wa(client, _wa_msg({"id": "c_w1_can1", "from": W01_PHONE, "type": "text", "text": {"body": "CANCELAR C"}}))
        assert client.get(f"/api/assignments/{a1}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CONFIRMADA"
        assert "SI CANCELO C" in sent[0]["text"]["body"]

        # W01 confirma SI CANCELO C (D4 paso 2) -> CANCELADA + vacante + recovery FIFO despacha oferta a W02.
        sent.clear()
        _post_wa(client, _wa_msg({"id": "c_w1_can2", "from": W01_PHONE, "type": "text", "text": {"body": "SI CANCELO C"}}))
        assert client.get(f"/api/assignments/{a1}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CANCELADA"
        recipients = [m["to"] for m in sent]
        assert W01_PHONE in recipients
        assert W02_PHONE in recipients
        assert any("Oferta faena C" in m["text"]["body"] for m in sent if m["to"] == W02_PHONE)

        # W02 acepta la oferta de recuperación -> CONFIRMADA y vacante FILLED.
        _post_wa(client, _wa_msg({"id": "c_w2_rec", "from": W02_PHONE, "type": "text", "text": {"body": "SI C"}}))
        assert client.get(f"/api/assignments/{a2}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "CONFIRMADA"
        conn = connect(settings.database_path)
        vac = conn.execute("SELECT state, recovered_assignment_id FROM vacancies WHERE faena_id = 'C'").fetchone()
        conn.close()
        assert vac is not None and vac["state"] == "FILLED" and vac["recovered_assignment_id"] == a2


def test_e2e_4_double_commitment_status_and_delivery_callback_in_provider_inbox(tmp_path: Path) -> None:
    sent: list[dict[str, Any]] = []

    async def meta_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == f"/v21.0/{PHONE_NUMBER_ID}/messages":
            sent.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"messages": [{"id": f"wamid.out.{len(sent)}"}]}, request=request)
        return httpx.Response(404, request=request)

    app, settings, clock = _build_e2e_app(tmp_path, meta_handler=meta_handler, voice_enabled=False, tts_reply=False)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        # Crear faena D superpuesta con faena A (ambas en day=2).
        draft = faenas_svc.create_faena(
            conn,
            clock,
            tenant_id="T01",
            contractor_id="C01",
            title="Poda D",
            location_label="Sector D",
            start_at=BASE + timedelta(days=2, hours=1),
            end_at=BASE + timedelta(days=2, hours=5),
            timezone="America/Santiago",
            capacity=2,
            currency="CLP",
            declared_pay_minor=35000,
            pay_unit="JORNADA",
            required_skills=["PODA"],
            faena_id="D",
        )
        faenas_svc.publish_faena(conn, clock, faena_id="D", tenant_id="T01", expected_version=draft["version"])
        conn.close()

        client.post("/api/assignments/offer", headers={"X-Demo-Access": "DEMO-C"}, json={"faena_id": "A", "worker_id": "W01"})
        ad = client.post("/api/assignments/offer", headers={"X-Demo-Access": "DEMO-C"}, json={"faena_id": "D", "worker_id": "W01"}).json()["id"]

        # W01 confirma A, luego intenta confirmar D superpuesta -> BLOQUEADA (DOBLE_COMPROMISO).
        _post_wa(client, _wa_msg({"id": "dc_1", "from": W01_PHONE, "type": "text", "text": {"body": "SI A"}}))
        sent.clear()
        _post_wa(client, _wa_msg({"id": "dc_2", "from": W01_PHONE, "type": "text", "text": {"body": "SI D"}}))
        assert client.get(f"/api/assignments/{ad}", headers={"X-Demo-Access": "DEMO-C"}).json()["state"] == "BLOQUEADA"
        assert "BLOQUEADA" in sent[0]["text"]["body"]

        # ESTADO devuelve estado persistido real.
        sent.clear()
        _post_wa(client, _wa_msg({"id": "dc_st", "from": W01_PHONE, "type": "text", "text": {"body": "ESTADO"}}))
        assert "Faena A: CONFIRMADA" in sent[0]["text"]["body"]
        assert "Faena D: BLOQUEADA" in sent[0]["text"]["body"]

        # Callback DELIVERY_STATUS queda en provider_inbox del Core (I6) sin mutar asignaciones.
        status_payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": PHONE_NUMBER_ID},
                                "statuses": [{"id": "wamid.out.1", "status": "delivered", "recipient_id": W01_PHONE}],
                            }
                        }
                    ]
                }
            ],
        }
        assert _post_wa(client, status_payload).status_code == 200
        conn = connect(settings.database_path)
        inbox_count = conn.execute("SELECT COUNT(*) FROM provider_inbox WHERE provider = 'whatsapp'").fetchone()[0]
        conn.close()
        assert inbox_count == 1


def test_e2e_5_dispatch_auth_openapi_and_d23_security(tmp_path: Path) -> None:
    async def meta_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"messages": [{"id": "wamid.1"}]}, request=request)

    app, settings, clock = _build_e2e_app(tmp_path, meta_handler=meta_handler, voice_enabled=True, tts_reply=False)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code="DEMO")
        conn.close()

        assert client.post("/api/jobs/dispatch").status_code == 401
        assert client.post("/api/jobs/dispatch", headers={"X-Demo-Access": "DEMO-W01"}).status_code == 403
        ok = client.post("/api/jobs/dispatch", headers={"X-Demo-Access": "DEMO-C"})
        assert ok.status_code == 200

        # PortRegistry refleja channel=True y voice=True cuando están habilitados y configurados.
        caps = client.get("/api/capabilities", headers={"X-Demo-Access": "DEMO-C"}).json()
        assert caps["capabilities"]["channel"] is True
        assert caps["capabilities"]["voice"] is True

        # OpenAPI sigue válido con operationId únicos y D23 intacto.
        schema = client.get("/openapi.json").json()
        assert "/api/jobs/dispatch" in schema["paths"]
        assert "/api/webhooks/whatsapp" in schema["paths"]
        assert client.get("/api/voice/health").status_code == 404
        assert client.get("/static/audio/x.ogg").status_code == 404
