"""Pruebas E2E del canal de chat operativo embebido (Core, outbox FIFO, es/ht y voz D23)."""

from __future__ import annotations

from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from conftest import BASE
from voice.client import ElevenLabsClient
from voice.config import VoiceSettings
from yunta.api.deps import get_clock
from yunta.api.openapi import operation_ids
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import access_codes, seed_demo
from yunta.integrations.voice import ElevenLabsVoiceAdapter
from yunta.main import create_app
from yunta.persistence.migrator import apply_migrations

SECRET = "sintetico" * 3


def _build_chat_app(tmp_path: Path, *, el_handler=None):
    clock = FrozenClock(BASE)
    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_password_revisor="Demo-Revisor-2026!",
        session_cookie_secure=False,
        voice_enabled=el_handler is not None,
        voice_tts_reply_enabled=False,
        voice_echo_ttl_seconds=180,
        channel_mode="simulated",
    )
    voice_cfg = VoiceSettings(
        api_key="el-chat-test-key",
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
    app = create_app(settings=settings, voice_adapter=voice_adapter)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, settings, clock


def test_web_chat_role_isolation_and_openapi_guardrails(tmp_path: Path) -> None:
    app, settings, clock = _build_chat_app(tmp_path)
    codes = access_codes(SECRET)
    conn = connect(settings.database_path)
    apply_migrations(conn)
    seed_demo(conn, clock, access_code=SECRET)
    conn.close()
    with TestClient(app) as client:

        schema = client.get("/openapi.json").json()
        ids = operation_ids(schema)
        assert len(ids) == len(set(ids))
        for expected_op in (
            "list_web_chat_threads",
            "list_web_chat_messages",
            "send_web_chat_message",
            "send_web_chat_audio",
        ):
            assert expected_op in ids

        assert client.get("/api/voice/health").status_code == 404

        w1_headers = {"X-Demo-Access": codes["W01"]}
        # Trabajador no puede leer ni enviar en el hilo de otro trabajador.
        assert client.get("/api/channel/chat/messages?worker_id=W02", headers=w1_headers).status_code == 403
        assert (
            client.post(
                "/api/channel/chat/messages",
                headers=w1_headers,
                json={"text": "ESTADO", "worker_id": "W02"},
            ).status_code
            == 403
        )
        assert client.get("/api/channel/chat/threads", headers=w1_headers).status_code == 403

        # Revisor es solo lectura (autenticado por cookie HttpOnly).
        with TestClient(app) as rev_client:
            rev_login = rev_client.post(
                "/api/auth/login",
                json={"username": "revisor", "password": "Demo-Revisor-2026!"},
            )
            assert rev_login.status_code == 200
            assert rev_client.get("/api/channel/chat/threads").status_code == 200
            assert (
                rev_client.post(
                    "/api/channel/chat/messages",
                    json={"text": "Hola", "worker_id": "W01"},
                ).status_code
                == 403
            )


def test_web_chat_outbox_omite_oferta_pendiente_tras_retirar_consentimiento(tmp_path: Path) -> None:
    app, settings, clock = _build_chat_app(tmp_path)
    codes = access_codes(SECRET)
    worker_headers = {"X-Demo-Access": codes["W01"]}
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        try:
            seed_demo(conn, clock, access_code=SECRET)
        finally:
            conn.close()
        offered = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": codes["C01"]},
            json={"faena_id": "A", "worker_id": "W01"},
        )
        assert offered.status_code == 201, offered.text
        withdrawn = client.patch(
            "/api/workers/W01", headers=worker_headers,
            json={"expected_profile_version": 1, "opt_in": False},
        )
        assert withdrawn.status_code == 200, withdrawn.text
        messages = client.get("/api/channel/chat/messages", headers=worker_headers)
        assert messages.status_code == 200, messages.text
        assert all(message["kind"] != "OFFER" for message in messages.json()["messages"])


def test_web_chat_outbox_accept_d4_cancel_and_ht_recovery(tmp_path: Path) -> None:
    app, settings, clock = _build_chat_app(tmp_path)
    codes = access_codes(SECRET)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code=SECRET)
        conn.execute("UPDATE faenas SET capacity = 1 WHERE id = 'A'")
        conn.commit()
        conn.close()

        c_headers = {"X-Demo-Access": codes["C01"]}
        w1_headers = {"X-Demo-Access": codes["W01"]}
        w2_headers = {"X-Demo-Access": codes["W02"]}

        # W02 configura idioma criollo haitiano desde el chat.
        lang_res = client.post(
            "/api/channel/chat/messages",
            headers=w2_headers,
            json={"text": "IDIOMA HT", "language": "ht"},
        )
        assert lang_res.status_code == 200
        assert lang_res.json()["language"] == "ht"

        # Contratista oferta a W01 y W02; el chat espeja la oferta de outbox con botones.
        o1 = client.post(
            "/api/assignments/offer",
            headers=c_headers,
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "wc-o1"},
        )
        o2 = client.post(
            "/api/assignments/offer",
            headers=c_headers,
            json={"faena_id": "A", "worker_id": "W02", "idempotency_key": "wc-o2"},
        )
        assert o1.status_code == 201 and o2.status_code == 201
        a1_id = o1.json()["id"]
        a2_id = o2.json()["id"]

        w1_msgs = client.get("/api/channel/chat/messages", headers=w1_headers).json()["messages"]
        assert any(
            m["kind"] == "OFFER" and any(b["id"] == "SI A" for b in m["buttons"])
            for m in w1_msgs
        )

        # W01 acepta ("SI A") -> CONFIRMADA; W02 acepta -> EN_ESPERA ("NO VIAJES").
        acc1 = client.post("/api/channel/chat/messages", headers=w1_headers, json={"text": "SI A"})
        assert acc1.status_code == 200
        assert acc1.json()["mutated_core"] is True
        assert client.get(f"/api/assignments/{a1_id}", headers=c_headers).json()["state"] == "CONFIRMADA"

        acc2 = client.post("/api/channel/chat/messages", headers=w2_headers, json={"text": "WI A"})
        assert acc2.status_code == 200
        assert client.get(f"/api/assignments/{a2_id}", headers=c_headers).json()["state"] == "EN_ESPERA"

        # Cancelación D4 en 2 pasos: "CANCELAR A" devuelve botón "SI CANCELO A" sin cancelar todavía.
        c1 = client.post("/api/channel/chat/messages", headers=w1_headers, json={"text": "CANCELAR A"})
        assert c1.status_code == 200
        last_btn_ids = [b["id"] for b in c1.json()["messages"][-1]["buttons"]]
        assert "SI CANCELO A" in last_btn_ids
        assert client.get(f"/api/assignments/{a1_id}", headers=c_headers).json()["state"] == "CONFIRMADA"

        # Paso 2 ("SI CANCELO A") libera cupo y espeja oferta FIFO a W02 en criollo haitiano.
        c2 = client.post("/api/channel/chat/messages", headers=w1_headers, json={"text": "SI CANCELO A"})
        assert c2.status_code == 200
        assert client.get(f"/api/assignments/{a1_id}", headers=c_headers).json()["state"] == "CANCELADA"

        w2_msgs = client.get("/api/channel/chat/messages", headers=w2_headers).json()["messages"]
        assert any("Òf travay A" in m["text"] and any(b["id"] == "WI A" for b in m["buttons"]) for m in w2_msgs)


def test_web_chat_audio_requires_written_echo_before_core_mutation_and_contractor_chat(tmp_path: Path) -> None:
    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={"text": "Wi A", "language_code": "hat", "language_probability": 0.97, "words": []},
                request=request,
            )
        return httpx.Response(404, request=request)

    app, settings, clock = _build_chat_app(tmp_path, el_handler=el_handler)
    codes = access_codes(SECRET)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code=SECRET)
        conn.close()

        c_headers = {"X-Demo-Access": codes["C01"]}
        w1_headers = {"X-Demo-Access": codes["W01"]}

        offer = client.post(
            "/api/assignments/offer",
            headers=c_headers,
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "wc-voice-o1"},
        )
        assert offer.status_code == 201
        assignment_id = offer.json()["id"]

        # Audio -> transcribe ElevenLabs -> crea eco pendiente "1"/"2", SIN confirmar cupo aún (D23).
        audio_res = client.post(
            "/api/channel/chat/audio",
            headers={**w1_headers, "Content-Type": "audio/webm"},
            content=b"WEBM-AUDIO-BYTES",
        )
        assert audio_res.status_code == 200
        body = audio_res.json()
        assert body["transcript"] == "Wi A"
        assert body["detected_language"] == "ht"
        assert body["has_pending_echo"] is True
        assert any(m["kind"] == "AUDIO_TRANSCRIPT" and "[Voz] Wi A" in m["text"] for m in body["messages"])
        assert [b["id"] for b in body["messages"][-1]["buttons"]] == ["1", "2"]
        assert client.get(f"/api/assignments/{assignment_id}", headers=c_headers).json()["state"] == "OFERTA_ENVIADA"

        # Confirmación escrita "1" -> ejecuta en Core.
        confirm_res = client.post("/api/channel/chat/messages", headers=w1_headers, json={"text": "1"})
        assert confirm_res.status_code == 200
        assert confirm_res.json()["has_pending_echo"] is False
        assert confirm_res.json()["mutated_core"] is True
        assert client.get(f"/api/assignments/{assignment_id}", headers=c_headers).json()["state"] == "CONFIRMADA"

        # Conversación bidireccional contratista <-> trabajador.
        c_msg = client.post(
            "/api/channel/chat/messages",
            headers=c_headers,
            json={"worker_id": "W01", "text": "El bus sale a las 06:30 desde Plaza Sur."},
        )
        assert c_msg.status_code == 200
        w_free = client.post(
            "/api/channel/chat/messages",
            headers=w1_headers,
            json={"text": "Perfecto, voy en camino."},
        )
        assert w_free.status_code == 200

        threads = client.get("/api/channel/chat/threads", headers=c_headers).json()["threads"]
        w1_thread = next(t for t in threads if t["worker_id"] == "W01")
        assert w1_thread["last_message_text"] == "Perfecto, voy en camino."
        assert w1_thread["last_sender_role"] == "WORKER"


def test_worker_apply_to_published_faena_creates_offer_and_syncs_chat(tmp_path: Path) -> None:
    app, settings, clock = _build_chat_app(tmp_path)
    codes = access_codes(SECRET)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code=SECRET)
        conn.close()

        c_headers = {"X-Demo-Access": codes["C01"]}
        w1_headers = {"X-Demo-Access": codes["W01"]}

        created = client.post(
            "/api/faenas",
            headers=c_headers,
            json={
                "title": "Faena Nueva En Vivo",
                "location_label": "Curicó Norte",
                "start_at": "2026-12-11T11:00:00+00:00",
                "end_at": "2026-12-11T19:00:00+00:00",
                "timezone": "America/Santiago",
                "capacity": 2,
                "currency": "CLP",
                "declared_pay_minor": 28000,
                "pay_unit": "JORNADA",
                "required_skills": ["PODA"],
            },
        )
        assert created.status_code == 201
        faena_id = created.json()["id"]
        version = created.json()["version"]

        pub = client.post(
            f"/api/faenas/{faena_id}/publish",
            headers=c_headers,
            json={"expected_version": version},
        )
        assert pub.status_code == 200

        # Vista del trabajador ve la nueva faena publicada antes de que tenga asignación.
        w_view = client.get("/api/demo/workers/W01/assignments", headers=w1_headers)
        assert w_view.status_code == 200
        open_item = next(f for f in w_view.json()["faenas"] if f["id"] == faena_id)
        assert open_item["status"] == "PUBLISHED"
        assert open_item["available_count"] == 2

        # Contratista no puede postular como trabajador (403).
        assert client.post(f"/api/faenas/{faena_id}/apply", headers=c_headers).status_code == 403

        # Trabajador postula -> recibe OFERTA_ENVIADA D1 (no confirma automáticamente) + idempotencia.
        apply1 = client.post(f"/api/faenas/{faena_id}/apply", headers=w1_headers)
        assert apply1.status_code == 201
        assert apply1.json()["state"] == "OFERTA_ENVIADA"
        apply2 = client.post(f"/api/faenas/{faena_id}/apply", headers=w1_headers)
        assert apply2.status_code == 201
        assert apply2.json()["id"] == apply1.json()["id"]

        # Aparece en asignaciones del trabajador y se espeja en Chat en vivo con botones.
        w_view_after = client.get("/api/demo/workers/W01/assignments", headers=w1_headers).json()
        assert any(a["faena_id"] == faena_id and a["state"] == "OFERTA_ENVIADA" for a in w_view_after["assignments"])
        w_msgs = client.get("/api/channel/chat/messages", headers=w1_headers).json()["messages"]
        assert any(
            m["kind"] == "OFFER"
            and faena_id.upper() in m["text"].upper()
            and any(b["id"] == f"SI {faena_id.upper()}" for b in m["buttons"])
            for m in w_msgs
        )

        # El trabajador puede aceptar la faena nueva (F-<hex>) directamente por botón en Chat en vivo.
        accept_chat = client.post(
            "/api/channel/chat/messages",
            headers=w1_headers,
            json={"text": f"SI {faena_id.upper()}"},
        )
        assert accept_chat.status_code == 200
        assert accept_chat.json()["mutated_core"] is True
        assignment_id = apply1.json()["id"]
        assert client.get(f"/api/assignments/{assignment_id}", headers=c_headers).json()["state"] == "CONFIRMADA"


def test_contractor_chat_audio_transcribes_to_worker_thread_and_enforces_scoping(tmp_path: Path) -> None:
    async def el_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/speech-to-text":
            return httpx.Response(
                200,
                json={
                    "text": "Lleguen a las seis al portón norte",
                    "language_code": "spa",
                    "language_probability": 0.99,
                    "words": [],
                },
                request=request,
            )
        return httpx.Response(404, request=request)

    app, settings, clock = _build_chat_app(tmp_path, el_handler=el_handler)
    codes = access_codes(SECRET)
    with TestClient(app) as client:
        conn = connect(settings.database_path)
        seed_demo(conn, clock, access_code=SECRET)
        conn.close()

        c_headers = {"X-Demo-Access": codes["C01"]}
        w1_headers = {"X-Demo-Access": codes["W01"]}
        w2_headers = {"X-Demo-Access": codes["W02"]}

        # Contratista sin worker_id -> 422.
        missing_worker = client.post(
            "/api/channel/chat/audio",
            headers={**c_headers, "Content-Type": "audio/mpeg"},
            content=b"MP3-BYTES",
        )
        assert missing_worker.status_code == 422

        # Trabajador no puede subir audio al hilo de otro trabajador -> 403.
        forbidden_worker = client.post(
            "/api/channel/chat/audio?worker_id=W02",
            headers={**w1_headers, "Content-Type": "audio/mpeg"},
            content=b"MP3-BYTES",
        )
        assert forbidden_worker.status_code == 403

        # Revisor es solo lectura -> 403.
        with TestClient(app) as rev_client:
            rev_login = rev_client.post(
                "/api/auth/login",
                json={"username": "revisor", "password": "Demo-Revisor-2026!"},
            )
            assert rev_login.status_code == 200
            rev_audio = rev_client.post(
                "/api/channel/chat/audio?worker_id=W01",
                headers={"Content-Type": "audio/mpeg"},
                content=b"MP3-BYTES",
            )
            assert rev_audio.status_code == 403

        # Contratista sube archivo de audio hacia W01 -> texto legible sin eco pendiente.
        c_audio = client.post(
            "/api/channel/chat/audio?worker_id=W01",
            headers={**c_headers, "Content-Type": "audio/mpeg"},
            content=b"MP3-CONTRACTOR-BYTES",
        )
        assert c_audio.status_code == 200
        body = c_audio.json()
        assert body["worker_id"] == "W01"
        assert body["transcript"] == "Lleguen a las seis al portón norte"
        assert body["has_pending_echo"] is False
        msg = body["messages"][-1]
        assert msg["sender_role"] == "CONTRACTOR"
        assert msg["direction"] == "OUTBOUND"
        assert msg["kind"] == "AUDIO_TRANSCRIPT"
        assert msg["text"] == "[Voz] Lleguen a las seis al portón norte"

        w1_msgs = client.get("/api/channel/chat/messages", headers=w1_headers).json()["messages"]
        assert any(
            m["sender_role"] == "CONTRACTOR"
            and m["kind"] == "AUDIO_TRANSCRIPT"
            and m["text"] == "[Voz] Lleguen a las seis al portón norte"
            for m in w1_msgs
        )

        threads = client.get("/api/channel/chat/threads", headers=c_headers).json()["threads"]
        w1_thread = next(t for t in threads if t["worker_id"] == "W01")
        assert w1_thread["last_message_text"] == "[Voz] Lleguen a las seis al portón norte"
        assert w1_thread["last_sender_role"] == "CONTRACTOR"

        # Audio del contratista hacia W02 (idioma ht) traduce sin sobrescribir la preferencia de W02.
        lang_w2 = client.post(
            "/api/channel/chat/messages",
            headers=w2_headers,
            json={"text": "IDIOMA HT", "language": "ht"},
        )
        assert lang_w2.status_code == 200 and lang_w2.json()["language"] == "ht"

        class _FakeTranslator:
            is_configured = True

            async def translate(self, text: str, *, source_lang: str, target_lang: str):
                from types import SimpleNamespace

                assert source_lang == "es" and target_lang == "ht"
                return SimpleNamespace(
                    status="OK",
                    translated_text="Rive a sizè nan pòtay nò a",
                )

        app.state.translator = _FakeTranslator()
        c_audio_w2 = client.post(
            "/api/channel/chat/audio?worker_id=W02",
            headers={**c_headers, "Content-Type": "audio/ogg"},
            content=b"OGG-CONTRACTOR-BYTES",
        )
        assert c_audio_w2.status_code == 200
        assert c_audio_w2.json()["language"] == "ht"
        w2_audio_msg = c_audio_w2.json()["messages"][-1]
        assert w2_audio_msg["sender_role"] == "CONTRACTOR"
        assert w2_audio_msg["kind"] == "AUDIO_TRANSCRIPT"
        assert (
            w2_audio_msg["text"]
            == "[Voz] Lleguen a las seis al portón norte\n[criollo haitiano: Rive a sizè nan pòtay nò a]"
        )
        assert client.get("/api/channel/chat/messages", headers=w2_headers).json()["language"] == "ht"

