"""Read model de demo: DTO para app/web, sesión D16 y datos del Core sin duplicar verdad."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.fixtures import access_codes, seed_demo
from yunta.main import create_app
from yunta.persistence.migrator import apply_migrations

SECRET = "sintetico" * 3
BASE = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)


def _app(tmp_path: Path, *, channel_mode: str = "simulated"):
    path = tmp_path / "demo.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    seed_demo(conn, FrozenClock(BASE), run_id="run-read-model", access_code=SECRET)
    conn.close()
    settings = Settings(
        database_path=path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
        channel_mode=channel_mode,
    )
    return create_app(settings=settings), access_codes(SECRET)


def test_dashboard_y_trabajador_leen_el_core(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker = {"X-Demo-Access": codes["W01"]}

        offer = client.post(
            "/api/assignments/offer",
            headers=contractor,
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "offer-1"},
        )
        assert offer.status_code == 201, offer.text
        assignment_id = offer.json()["id"]

        accept = client.post(
            f"/api/assignments/{assignment_id}/accept",
            headers=worker,
            json={"terms_version": 1, "explicit_acceptance": True, "idempotency_key": "accept-1"},
        )
        assert accept.status_code == 200, accept.text
        assert accept.json()["state"] == "CONFIRMADA"

        dashboard = client.get("/api/demo/dashboard?date=2027-01-12", headers=contractor)
        assert dashboard.status_code == 200, dashboard.text
        data = dashboard.json()
        assert data["date"] == "2027-01-12"
        assert data["demo_run_id"] == "run-read-model"
        faena_a = next(faena for faena in data["faenas"] if faena["id"] == "A")
        assignment = next(item for item in faena_a["assignments"] if item["id"] == assignment_id)
        assert assignment["state"] == "CONFIRMADA"
        assert assignment["acceptance_receipt_id"]
        assert assignment["acceptance_receipt"]["operational_note"].startswith("Comprobante")
        # La oferta existe, pero todavía no se despachó: preparado no es enviado.
        assert assignment["offer"]["delivery_state"] == "PREPARED"
        assert assignment["offer"]["channel_mode"] == "simulated"
        assert faena_a["confirmed_count"] == 1
        assert faena_a["pay_unit"] == "JOURNEY"
        assert data["summary"]["confirmed_total"] == 1
        assert any(event["type"] == "assignment.confirmed" for event in data["recent_events"])

        dispatched = client.post("/api/jobs/dispatch", headers=contractor)
        assert dispatched.status_code == 200, dispatched.text
        assert dispatched.json()["outbox"]["sent"] >= 1
        dashboard = client.get("/api/demo/dashboard?date=2027-01-12", headers=contractor)
        assignment = next(
            item
            for item in next(f for f in dashboard.json()["faenas"] if f["id"] == "A")[
                "assignments"
            ]
            if item["id"] == assignment_id
        )
        # La oferta quedó obsoleta al aceptarse antes del despacho y debe suprimirse.
        assert assignment["offer"]["delivery_state"] == "PREPARED"

        # Un segundo trabajador confirma; su asignación no debe filtrarse a la vista de W01.
        w03_offer = client.post(
            "/api/assignments/offer",
            headers=contractor,
            json={"faena_id": "A", "worker_id": "W03", "idempotency_key": "offer-w03"},
        )
        assert w03_offer.status_code == 201, w03_offer.text
        w03_accept = client.post(
            f"/api/assignments/{w03_offer.json()['id']}/accept",
            headers={"X-Demo-Access": codes["W03"]},
            json={"terms_version": 1, "explicit_acceptance": True, "idempotency_key": "accept-w03"},
        )
        assert w03_accept.status_code == 200, w03_accept.text
        assert w03_accept.json()["state"] == "CONFIRMADA"

        worker_view = client.get("/api/demo/workers/W01/assignments", headers=worker)
        assert worker_view.status_code == 200, worker_view.text
        body = worker_view.json()
        assert body["worker"]["id"] == "W01"
        assert any(item["id"] == assignment_id for item in body["assignments"])
        assert body["no_travel_notice"]["active"] is False
        assert all(item["worker_id"] == "W01" for item in body["assignments"])
        assert all(
            item["worker_id"] == "W01"
            for faena in body["faenas"]
            for item in faena["assignments"]
        )
        assert all(
            faena["waitlist"] == [] and faena["vacancies"] == []
            for faena in body["faenas"]
        )
        assert "W03" not in json.dumps(body)


def test_channel_mode_refleja_configuracion(tmp_path: Path) -> None:
    app, codes = _app(tmp_path, channel_mode="whatsapp")
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker = {"X-Demo-Access": codes["W01"]}
        offer = client.post(
            "/api/assignments/offer",
            headers=contractor,
            json={"faena_id": "A", "worker_id": "W01", "idempotency_key": "offer-ch"},
        )
        assert offer.status_code == 201, offer.text
        assignment_id = offer.json()["id"]
        accept = client.post(
            f"/api/assignments/{assignment_id}/accept",
            headers=worker,
            json={"terms_version": 1, "explicit_acceptance": True, "idempotency_key": "accept-ch"},
        )
        assert accept.status_code == 200, accept.text

        dashboard = client.get("/api/demo/dashboard", headers=contractor).json()
        assignment = next(
            item
            for faena in dashboard["faenas"]
            for item in faena["assignments"]
            if item["id"] == assignment_id
        )
        assert assignment["offer"]["channel_mode"] == "whatsapp"
        assert all(event["channel_mode"] == "whatsapp" for event in dashboard["recent_events"])

        worker_view = client.get("/api/demo/workers/W01/assignments", headers=worker).json()
        assert worker_view["worker"]["channel_mode"] == "whatsapp"
        assert worker_view["assignments"][0]["offer"]["channel_mode"] == "whatsapp"


def test_lecturas_exigen_sesion_y_rol(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        assert client.get("/api/demo/dashboard").status_code == 401
        assert (
            client.get(
                "/api/demo/dashboard", headers={"X-Demo-Access": codes["W01"]}
            ).status_code
            == 403
        )
        assert (
            client.get(
                "/api/demo/workers/W02/assignments",
                headers={"X-Demo-Access": codes["W01"]},
            ).status_code
            == 403
        )
        # El contratista puede leer cualquier trabajador de su tenant.
        allowed = client.get(
            "/api/demo/workers/W02/assignments",
            headers={"X-Demo-Access": codes["C01"]},
        )
        assert allowed.status_code == 200


def test_dashboard_vacio_y_capacidades(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        headers = {"X-Demo-Access": codes["C01"]}
        dashboard = client.get("/api/demo/dashboard", headers=headers)
        assert dashboard.status_code == 200
        assert len(dashboard.json()["faenas"]) == 2
        assert dashboard.json()["summary"]["confirmed_total"] == 0

        capabilities = client.get("/api/demo/capabilities", headers=headers)
        assert capabilities.status_code == 200
        body = capabilities.json()
        assert body["mode"] == "http"
        assert set(body["capabilities"]) == {
            "core_quotas",
            "whatsapp_channel",
            "sms_fallback",
            "offline_arrivals",
            "voice_extra",
            "future_legal_docs",
        }
