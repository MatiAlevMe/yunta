"""Pruebas de integración E2E de los motores, rutas Core faltantes y SPA en FastAPI."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from conftest import BASE
from yunta import main
from yunta.api.deps import get_clock
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.reset import reset_demo

SECRET = "integration-secret-2026"
C_CODE = f"{SECRET}-C"
W1_CODE = f"{SECRET}-W01"
W2_CODE = f"{SECRET}-W02"
W3_CODE = f"{SECRET}-W03"


@pytest.fixture
def integrated_client(tmp_path, monkeypatch):
    db_path = tmp_path / "demo.sqlite"
    web_dist = tmp_path / "web_dist"
    web_dist.mkdir()
    (web_dist / "index.html").write_text("<!doctype html><html><body>Yunta SPA</body></html>", encoding="utf-8")

    clock = FrozenClock(BASE)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_ACCESS_CODE", SECRET)
    monkeypatch.setenv("DEMO_SEED_IF_EMPTY", "false")
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    monkeypatch.setenv("WEB_DIST", str(web_dist))
    # Aísla la prueba de un `.env` local que habilite proveedores externos.
    monkeypatch.setenv("CROMA_ENABLED", "false")
    monkeypatch.setenv("CROMA_API_KEY", "")

    reset_demo(db_path, clock, demo_mode=True, force=True, access_code=SECRET)

    app = main.create_app()
    app.dependency_overrides[get_clock] = lambda: clock
    with TestClient(app) as client:
        yield client, db_path, clock
    app.dependency_overrides.clear()


def test_ready_session_workers_and_spa_isolation(integrated_client):
    client, _, _ = integrated_client

    # SPA sirve / pero nunca /api/voice/* ni /static/audio/* (C21), ni GET ni POST
    assert client.get("/").status_code == 200
    assert "Yunta SPA" in client.get("/").text
    assert client.get("/api/voice/health").status_code == 404
    assert client.post("/api/voice/transcribe").status_code == 404
    assert client.post("/api/demo/reset").status_code == 404
    assert client.get("/static/audio/demo.mp3").status_code == 404

    ready = client.get("/api/ready")
    assert ready.status_code == 200
    assert ready.json()["conteos"]["workers"] == 9
    assert ready.json()["conteos"]["faenas"] == 2

    salud = client.get("/api/salud")
    assert salud.status_code == 200
    assert salud.json()["motores"]["optimizador"] == "activo_solo_lectura"
    assert salud.json()["motores"]["frontend_spa"] is True

    sess = client.get("/api/session", headers={"X-Demo-Access": C_CODE})
    assert sess.status_code == 200
    assert sess.json()["role"] == "CONTRACTOR"

    caps = client.get("/api/capabilities", headers={"X-Demo-Access": C_CODE})
    assert caps.status_code == 200
    body = caps.json()
    assert body["capabilities"]["optimizer"] is True
    assert body["engines"]["optimizer_f05"]["available"] is True
    assert body["engines"]["what_if_f08_f14"]["available"] is True
    assert body["engines"]["croma_source"]["available"] is False

    workers = client.get("/api/workers", headers={"X-Demo-Access": C_CODE})
    assert workers.status_code == 200
    assert len(workers.json()["workers"]) == 9

    me = client.get("/api/workers/me", headers={"X-Demo-Access": W1_CODE})
    assert me.status_code == 200
    assert me.json()["id"] == "W01"

    forbidden = client.get(
        "/api/workers/me/assignments?worker_id=W02", headers={"X-Demo-Access": W1_CODE}
    )
    assert forbidden.status_code == 403


def test_optimizer_whatif_economics_read_only(integrated_client):
    client, db_path, _ = integrated_client

    prop = client.post(
        "/api/optimization/propose",
        headers={"X-Demo-Access": C_CODE},
        json={"timeout_seconds": 1.5},
    )
    assert prop.status_code == 200
    data = prop.json()
    assert data["mutates_state"] is False
    assert data["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    assert data["coverage"] >= 1
    assert data["option_ids"]

    conn = connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 0
    finally:
        conn.close()

    opt_id = data["option_ids"][0]
    opp = client.post(
        "/api/optimization/opportunity-cost",
        headers={"X-Demo-Access": C_CODE},
        json={"option_id": opt_id, "timeout_seconds": 1.5},
    )
    assert opp.status_code == 200
    assert opp.json()["mutates_state"] is False

    diag = client.post("/api/scenarios/diagnose", headers={"X-Demo-Access": C_CODE})
    assert diag.status_code == 200
    assert diag.json()["mutates_state"] is False

    scen = client.post(
        "/api/scenarios",
        headers={"X-Demo-Access": C_CODE},
        json={
            "scenario_id": "SCN-DEMO-1",
            "interventions": [
                {
                    "id": "INT-BUS",
                    "kind": "ADD_PICKUP",
                    "extra_capacity": [["BUS1", 2]],
                    "cost_minor": 15000,
                    "assumptions": ["Bus extra sintético"],
                }
            ],
        },
    )
    assert scen.status_code == 201
    assert scen.json()["scenario_id"] == "SCN-DEMO-1"
    assert scen.json()["mutates_state"] is False

    fetched = client.get("/api/scenarios/SCN-DEMO-1", headers={"X-Demo-Access": C_CODE})
    assert fetched.status_code == 200
    assert fetched.json()["scenario_id"] == "SCN-DEMO-1"

    econ = client.post(
        "/api/scenarios/SCN-DEMO-1/economics",
        headers={"X-Demo-Access": C_CODE},
        json={
            "currency": "CLP",
            "contribution_per_journey_minor": 35000,
            "incremental_action_cost_minor": 15000,
            "realization_rate_bps": 8000,
            "assumptions_source": "SYNTHETIC",
            "note": "Simulación sintética de retorno",
            "additional_journeys_override": 2,
        },
    )
    assert econ.status_code == 200
    assert econ.json()["status"] == "ESTIMATED"
    assert Decimal(econ.json()["expected_journeys"]) == Decimal("1.6")
    assert Decimal(econ.json()["net_benefit_minor"]) == Decimal("41000")


def test_recovery_arrivals_roster_and_confidence_flow(integrated_client):
    client, db_path, clock = integrated_client

    conn = connect(db_path)
    try:
        demo_meta = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
        epoch = str(demo_meta["demo_run_id"])
    finally:
        conn.close()

    offers = {}
    for wid in ("W01", "W02", "W03", "W04"):
        resp = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": C_CODE},
            json={"faena_id": "A", "worker_id": wid},
        )
        assert resp.status_code == 201
        offers[wid] = resp.json()["id"]

    versions = {}
    for wid, code in (("W01", W1_CODE), ("W02", W2_CODE), ("W03", W3_CODE)):
        acc = client.post(
            f"/api/assignments/{offers[wid]}/accept",
            headers={"X-Demo-Access": code},
            json={"terms_version": 1, "explicit_acceptance": True, "opt_in_waitlist": True},
        )
        assert acc.status_code == 200
        assert acc.json()["state"] == "CONFIRMADA"
        versions[wid] = acc.json()["version"]

    w4_acc = client.post(
        f"/api/assignments/{offers['W04']}/accept",
        headers={"X-Demo-Access": f"{SECRET}-W04"},
        json={"terms_version": 1, "explicit_acceptance": True, "opt_in_waitlist": True},
    )
    assert w4_acc.status_code == 200
    assert w4_acc.json()["state"] == "EN_ESPERA"

    cancel = client.post(
        f"/api/assignments/{offers['W01']}/cancel",
        headers={"X-Demo-Access": W1_CODE},
        json={"reason": "Imprevisto"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["state"] == "CANCELADA"

    plan = client.get("/api/faenas/A/recovery-plan", headers={"X-Demo-Access": C_CODE})
    assert plan.status_code == 200
    assert plan.json()["vacancies"][0]["recommended_worker_id"] == "W04"

    rec = client.post("/api/faenas/A/recover", headers={"X-Demo-Access": C_CODE})
    assert rec.status_code == 200
    assert rec.json()["recovery_results"][0]["worker_id"] == "W04"

    cont = client.get("/api/workers/me/continuity", headers={"X-Demo-Access": W2_CODE})
    assert cont.status_code == 200
    assert cont.json()["worker_id"] == "W02"

    sync = client.post(
        "/api/arrivals/sync",
        headers={"X-Demo-Access": C_CODE},
        json={
            "events": [
                {
                    "local_id": "LOC-W02-1",
                    "assignment_id": offers["W02"],
                    "occurred_at_device": clock.now().isoformat(),
                    "device_timezone": "America/Santiago",
                    "expected_assignment_version": versions["W02"],
                    "demo_run_id": epoch,
                },
                {
                    "local_id": "LOC-OLD-1",
                    "assignment_id": offers["W03"],
                    "occurred_at_device": clock.now().isoformat(),
                    "device_timezone": "America/Santiago",
                    "expected_assignment_version": versions["W03"],
                    "demo_run_id": "run-anterior",
                },
            ]
        },
    )
    assert sync.status_code == 200
    results = sync.json()["results"]
    assert results[0]["status"] == "SYNCED"
    assert results[0]["current_state"] == "ASISTIO"
    assert results[1]["status"] == "CONFLICT"

    roster = client.get("/api/faenas/A/roster.csv", headers={"X-Demo-Access": C_CODE})
    assert roster.status_code == 200
    assert "text/csv" in roster.headers["content-type"]
    assert "Trabajador W02" in roster.text

    proof0 = client.get(f"/api/proof/{offers['W02']}", headers={"X-Demo-Access": C_CODE})
    assert proof0.status_code == 200
    assert proof0.json()["status"] == "ARRIVED"

    clock.advance(timedelta(hours=4))
    co = client.post(
        f"/api/proof/{offers['W02']}/event",
        headers={"X-Demo-Access": C_CODE},
        json={"kind": "CHECKOUT"},
    )
    assert co.status_code == 200
    assert co.json()["status"] == "AWAITING_ACK"
    sver = co.json()["summary_version"]

    ack_w = client.post(
        f"/api/proof/{offers['W02']}/event",
        headers={"X-Demo-Access": W2_CODE},
        json={"kind": "WORKER_ACK", "summary_version": sver},
    )
    assert ack_w.status_code == 200
    ack_c = client.post(
        f"/api/proof/{offers['W02']}/event",
        headers={"X-Demo-Access": C_CODE},
        json={"kind": "CONTRACTOR_ACK", "summary_version": sver},
    )
    assert ack_c.status_code == 200
    assert ack_c.json()["status"] == "VERIFIED_BILATERAL"

    ev = client.post(
        "/api/evidence",
        headers={"X-Demo-Access": C_CODE},
        json={
            "subject_type": "WORKER",
            "subject_id": "W02",
            "kind": "DOCUMENT_REVIEW",
            "status": "EVIDENCIA_REVISADA",
            "purpose": "Inducción de seguridad",
            "summary": "Registro sintético revisado",
            "source_provider": "INTERNO",
            "source_title": "Acta sintética",
            "source_reference": "DOC-SIM-01",
            "valid_from": (clock.now() - timedelta(days=1)).isoformat(),
            "valid_until": (clock.now() + timedelta(days=10)).isoformat(),
        },
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    ev_list = client.get("/api/evidence/WORKER/W02", headers={"X-Demo-Access": W2_CODE})
    assert ev_list.status_code == 200
    assert len(ev_list.json()["expiry_alerts"]) >= 1

    ev_corr = client.post(
        f"/api/evidence/{ev_id}/correct",
        headers={"X-Demo-Access": C_CODE},
        json={"new_summary": "Aclaración de vigencia", "reason": "Revisión humana"},
    )
    assert ev_corr.status_code == 200
    assert ev_corr.json()["version"] == 2

    ev_app = client.post(
        f"/api/evidence/{ev_id}/appeal",
        headers={"X-Demo-Access": W2_CODE},
        json={"reason": "Solicito revisión de fecha"},
    )
    assert ev_app.status_code == 200
    assert "APPEAL_PENDING" in ev_app.json()["limitations"]

    ev_sub = client.post(
        "/api/evaluations",
        headers={"X-Demo-Access": W2_CODE},
        json={
            "assignment_id": offers["W02"],
            "direction": "WORKER_TO_CONTRACTOR",
            "answers": [{"question": "PAGO_A_TIEMPO", "answer": "SI"}],
        },
    )
    assert ev_sub.status_code == 201

    aggs = client.get("/api/evaluations/aggregates/C01", headers={"X-Demo-Access": C_CODE})
    assert aggs.status_code == 200
    assert aggs.json()["aggregates"][0]["n"] == 1
    assert aggs.json()["aggregates"][0]["rate"] is None

    card = client.get("/api/trust-card/WORKER/W02", headers={"X-Demo-Access": W2_CODE})
    assert card.status_code == 200
    assert card.json()["has_global_score"] is False
    proof_claim = next(c for c in card.json()["claims"] if c["code"] == "PROOF_BILATERAL")
    assert proof_claim["status"] == "SUPPORTED"


def test_b130_recovery_falls_back_to_compatible_nonrespondent(integrated_client):
    client, db_path, _ = integrated_client
    conn = connect(db_path)
    try:
        # W05 is synthetic, opted in, available, and becomes compatible with Faena A.
        conn.execute("UPDATE workers SET skills_declared = '[\"PODA\"]' WHERE id = 'W05'")
        conn.commit()
    finally:
        conn.close()

    offers = {}
    for wid in ("W01", "W02", "W03", "W04"):
        response = client.post(
            "/api/assignments/offer",
            headers={"X-Demo-Access": C_CODE},
            json={"faena_id": "A", "worker_id": wid},
        )
        assert response.status_code == 201, response.text
        offers[wid] = response.json()["id"]
        accepted = client.post(
            f"/api/assignments/{offers[wid]}/accept",
            headers={"X-Demo-Access": f"{SECRET}-{wid}"},
            json={"terms_version": 1, "explicit_acceptance": True, "opt_in_waitlist": True},
        )
        assert accepted.status_code == 200, accepted.text

    cancelled = client.post(
        f"/api/assignments/{offers['W01']}/cancel",
        headers={"X-Demo-Access": W1_CODE},
        json={"reason": "Vacante sintética"},
    )
    assert cancelled.status_code == 200, cancelled.text
    first = client.post("/api/faenas/A/recover", headers={"X-Demo-Access": C_CODE})
    assert first.status_code == 200, first.text
    first_offer = first.json()["recovery_results"][0]
    assert first_offer["worker_id"] == "W04"
    conn = connect(db_path)
    try:
        recovery_assignment_id = conn.execute(
            "SELECT assignment_id FROM offers WHERE id = ?", (first_offer["offer_id"],)
        ).fetchone()[0]
    finally:
        conn.close()

    declined = client.post(
        f"/api/assignments/{recovery_assignment_id}/decline",
        headers={"X-Demo-Access": f"{SECRET}-W04"},
        json={"reason": "No acepta la propuesta"},
    )
    assert declined.status_code == 200, declined.text
    second = client.post("/api/faenas/A/recover", headers={"X-Demo-Access": C_CODE})
    assert second.status_code == 200, second.text
    assert second.json()["recovery_results"][0]["worker_id"] == "W05"
