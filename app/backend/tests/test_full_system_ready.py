"""Suite integral de preparación productiva: F02–F16, Croma auténtico, agentes y What-If aplicado."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from conftest import BASE
from yunta import main
from yunta.api.deps import get_clock
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock
from yunta.contracts.errors import YuntaError
from yunta.db import connect
from yunta.demo.reset import reset_demo
from yunta.engines.confidence_adapter import CromaSourceAdapter
from yunta.engines.optimizer_adapter import YoeOptimizerAdapter
from yunta.agents.llm_client import LLMCallResult
from yunta.agents.smart_enrichment import SmartEnrichmentDeltaExplanation, SmartEnrichmentPlanLLM
from yunta.agents.smart_filter import SmartFilterExtraction
from yunta.agents.smart_profile import SmartProfileExtraction

SECRET = "full-ready-secret-2026"
C_HEAD = {"X-Demo-Access": f"{SECRET}-C"}
W1_HEAD = {"X-Demo-Access": f"{SECRET}-W01"}
W2_HEAD = {"X-Demo-Access": f"{SECRET}-W02"}
W3_HEAD = {"X-Demo-Access": f"{SECRET}-W03"}
W4_HEAD = {"X-Demo-Access": f"{SECRET}-W04"}


def _build_client(
    tmp_path,
    monkeypatch,
    *,
    optimized_waves: bool = False,
    what_if_apply: bool = False,
    croma_enabled: bool = False,
    croma_key: str = "",
    llm_fixture: bool = False,
):
    db_path = tmp_path / "demo.sqlite"
    clock = FrozenClock(BASE)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_ACCESS_CODE", SECRET)
    monkeypatch.setenv("DEMO_SEED_IF_EMPTY", "false")
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    monkeypatch.setenv("OPTIMIZED_WAVES_ENABLED", "true" if optimized_waves else "false")
    monkeypatch.setenv("WHAT_IF_APPLY_ENABLED", "true" if what_if_apply else "false")
    monkeypatch.setenv("CROMA_ENABLED", "true" if croma_enabled else "false")
    monkeypatch.setenv("CROMA_API_KEY", croma_key)

    reset_demo(db_path, clock, demo_mode=True, force=True, access_code=SECRET)
    llm_client = None
    if llm_fixture:
        class FixtureLLM:
            def available(self):
                return True

            def complete_structured(self, *, response_model, **_kwargs):
                if response_model is SmartProfileExtraction:
                    parsed = response_model(
                        competencies=[{"activity_code": "poda"}, {"activity_code": "cosecha"}],
                        transport={"modes": ["BUS"], "needs_pickup": True},
                        availability_status="AVAILABLE",
                        ready_for_confirmation=True,
                        summary_for_confirmation="Poda y cosecha, bus y disponibilidad declarada.",
                    )
                elif response_model is SmartFilterExtraction:
                    parsed = response_model(required_skills=["poda"], capacity=2, wage_clp=25000)
                elif response_model is SmartEnrichmentPlanLLM:
                    parsed = response_model(questions=[])
                elif response_model is SmartEnrichmentDeltaExplanation:
                    parsed = response_model(explanation="Cambios aplicados al pasaporte y reoptimización ejecutada.")
                else:
                    parsed = response_model()
                return LLMCallResult(
                    parsed=parsed, raw_content=parsed.model_dump_json(), tool_calls=[],
                    prompt_version="fixture.v1", provider="fixture", model="fixture",
                    input_tokens=1, output_tokens=1, latency_ms=0, cost_usd="0", trace_id="LLM-FIXTURE",
                )

        llm_client = FixtureLLM()
    app = main.create_app(llm_client=llm_client)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, db_path, clock


def test_yoe_optimizer_adapter_runs_solver_instead_of_echo(tmp_path):
    clock = FrozenClock(BASE)
    db_path = tmp_path / "demo.sqlite"
    reset_demo(db_path, clock, demo_mode=True, force=True, access_code=SECRET)
    adapter = YoeOptimizerAdapter()

    # No acepta un dict arbitrario con `proposals` pre-llenadas para devolverlo sin resolver
    with pytest.raises(Exception):
        adapter.propose({"proposals": [{"option_id": "FAKE-1"}], "snapshot_hash": "fake"})

    conn = connect(db_path)
    try:
        res = adapter.propose({"conn": conn, "clock": clock, "tenant_id": "T01"})
        assert res["solver_status"] in {"OPTIMAL", "FEASIBLE"}
        assert res["mutates_state"] is False
        assert res["coverage"] >= 1
        assert res["proposals"]
    finally:
        conn.close()


def test_optimized_dispatch_flags_and_fifo_fallback(tmp_path, monkeypatch):
    app, _, _ = _build_client(tmp_path, monkeypatch, optimized_waves=False)
    with TestClient(app) as client:
        prop = client.post("/api/optimization/propose", headers=C_HEAD, json={}).json()

        denied = client.post(
            "/api/optimization/proposals/dispatch",
            headers=C_HEAD,
            json={
                "expected_snapshot_hash": prop["snapshot_hash"],
                "approve": True,
                "fallback_to_fifo": False,
            },
        )
        assert denied.status_code == 403

        fifo = client.post(
            "/api/optimization/proposals/dispatch",
            headers=C_HEAD,
            json={
                "expected_snapshot_hash": prop["snapshot_hash"],
                "approve": True,
                "fallback_to_fifo": True,
                "idempotency_key": "fifo-fb-1",
            },
        )
        assert fifo.status_code == 200, fifo.text
        assert fifo.json()["mode"] == "FIFO_COMPATIBLE_FALLBACK"
        assert fifo.json()["dispatched"]
        assert all(d["state"] == "OFERTA_ENVIADA" for d in fifo.json()["dispatched"])

    app_on, _, _ = _build_client(tmp_path / "on", monkeypatch, optimized_waves=True)
    with TestClient(app_on) as client:
        prop = client.post("/api/optimization/propose", headers=C_HEAD, json={}).json()
        stale = client.post(
            "/api/optimization/proposals/dispatch",
            headers=C_HEAD,
            json={"expected_snapshot_hash": "hash-obsoleto", "approve": True},
        )
        assert stale.status_code == 409

        ok = client.post(
            "/api/optimization/proposals/dispatch",
            headers=C_HEAD,
            json={
                "expected_snapshot_hash": prop["snapshot_hash"],
                "approve": True,
                "option_ids": prop["option_ids"][:2],
                "idempotency_key": "opt-wave-1",
            },
        )
        assert ok.status_code == 200, ok.text
        assert ok.json()["mode"] == "OPTIMIZED_WAVES"
        assert len(ok.json()["dispatched"]) == 2
        assert all(d["state"] == "OFERTA_ENVIADA" for d in ok.json()["dispatched"])


def test_smart_recovery_full_cycle_and_background_maintenance(tmp_path, monkeypatch):
    app, db_path, clock = _build_client(tmp_path, monkeypatch)
    with TestClient(app) as client:
        batch = client.post(
            "/api/assignments/offer-batch",
            headers=C_HEAD,
            json={"faena_id": "A", "worker_ids": ["W01", "W02", "W03", "W04"], "idempotency_key": "b-1"},
        )
        assert batch.status_code == 201, batch.text
        by_worker = {d["worker_id"]: d["assignment_id"] for d in batch.json()["dispatched"]}

        for wid, head in (("W01", W1_HEAD), ("W02", W2_HEAD), ("W03", W3_HEAD)):
            acc = client.post(
                f"/api/assignments/{by_worker[wid]}/accept",
                headers=head,
                json={"terms_version": 1, "explicit_acceptance": True},
            )
            assert acc.status_code == 200
            assert acc.json()["state"] == "CONFIRMADA"

        wl = client.post(
            f"/api/assignments/{by_worker['W04']}/accept",
            headers=W4_HEAD,
            json={"terms_version": 1, "explicit_acceptance": True, "opt_in_waitlist": True},
        )
        assert wl.status_code == 200
        assert wl.json()["state"] == "EN_ESPERA"

        # Cancelación abre vacante; endpoint autónomo de mantenimiento envía oferta única y drena outbox
        cancel = client.post(
            f"/api/assignments/{by_worker['W01']}/cancel",
            headers=W1_HEAD,
            json={"reason": "Fuerza mayor"},
        )
        assert cancel.status_code == 200

        cycle_resp = client.post("/api/jobs/run-cycle", headers=C_HEAD)
        assert cycle_resp.status_code == 200, cycle_resp.text
        cycle = cycle_resp.json()
        assert cycle["recovered_vacancies"][0]["state"] == "OFFERED"
        assert cycle["recovered_vacancies"][0]["worker_id"] == "W04"
        assert cycle["outbox"]["sent"] >= 1

        accept_rec = client.post(
            f"/api/assignments/{by_worker['W04']}/accept",
            headers=W4_HEAD,
            json={"terms_version": 1, "explicit_acceptance": True},
        )
        assert accept_rec.status_code == 200
        assert accept_rec.json()["state"] == "CONFIRMADA"


def test_what_if_compare_sensitivity_and_governed_apply(tmp_path, monkeypatch):
    app, db_path, _ = _build_client(tmp_path, monkeypatch, what_if_apply=True)
    with TestClient(app) as client:
        # Confirmar W01 en A para verificar que apply jamás altera cupos confirmados
        off = client.post("/api/assignments/offer", headers=C_HEAD, json={"faena_id": "A", "worker_id": "W01"})
        asg_id = off.json()["id"]
        client.post(
            f"/api/assignments/{asg_id}/accept",
            headers=W1_HEAD,
            json={"terms_version": 1, "explicit_acceptance": True},
        )

        comp = client.post(
            "/api/scenarios/compare",
            headers=C_HEAD,
            json={
                "alternatives": [
                    {"id": "ALT-2", "kind": "ADD_PICKUP", "extra_capacity": [["BUS1", 2]], "cost_minor": 12000},
                    {"id": "ALT-4", "kind": "ADD_PICKUP", "extra_capacity": [["BUS1", 4]], "cost_minor": 24000},
                ]
            },
        )
        assert comp.status_code == 200, comp.text
        assert len(comp.json()["comparisons"]) == 2

        scen = client.post(
            "/api/scenarios",
            headers=C_HEAD,
            json={
                "scenario_id": "SCN-READY",
                "interventions": [
                    {
                        "id": "INT-1",
                        "kind": "ADD_PICKUP",
                        "extra_capacity": [["BUS1", 2]],
                        "candidates": [{"worker_id": "W04", "faena_id": "A", "resources": [["BUS1", 1]]}],
                        "cost_minor": 15000,
                        "assumptions": ["Van extra"],
                    }
                ],
            },
        )
        assert scen.status_code == 201
        base_hash = scen.json()["base_snapshot_hash"]

        econ = client.post(
            "/api/scenarios/SCN-READY/economics",
            headers=C_HEAD,
            json={
                "currency": "CLP",
                "contribution_per_journey_minor": 25000,
                "incremental_action_cost_minor": 15000,
                "realization_rate_bps": 8000,
                "assumptions_source": "SYNTHETIC",
                "note": "Sensibilidad exacta",
                "additional_journeys_override": 2,
            },
        )
        assert econ.status_code == 200
        sens = econ.json()["realization_sensitivity"]
        assert [row["realization_rate_bps"] for row in sens] == [5000, 6500, 8000, 9500, 10000]
        assert Decimal(sens[-1]["expected_journeys"]) == Decimal("2.0000")

        no_approve = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": False,
                "expected_version": 2,
                "expected_snapshot_hash": base_hash,
                "idempotency_key": "apply-1",
            },
        )
        assert no_approve.status_code == 422

        stale = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": True,
                "expected_version": 2,
                "expected_snapshot_hash": "hash-viejo",
                "idempotency_key": "apply-stale",
            },
        )
        assert stale.status_code == 409

        failed_dispatch = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": True,
                "expected_version": 2,
                "expected_snapshot_hash": base_hash,
                "idempotency_key": "apply-1",
                "dispatch_offers": True,
                "fallback_to_fifo": False,
            },
        )
        assert failed_dispatch.status_code == 403, failed_dispatch.text
        # Si el despacho rechazado dejó cambios parciales, este mismo snapshot ya no sirve.
        applied = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": True,
                "expected_version": 2,
                "expected_snapshot_hash": base_hash,
                "idempotency_key": "apply-1",
            },
        )
        assert applied.status_code == 200, applied.text
        assert applied.json()["mutates_state"] is True
        assert applied.json()["reoptimized"]["coverage"] >= 1

        replay = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": True,
                "expected_version": 2,
                "expected_snapshot_hash": base_hash,
                "idempotency_key": "apply-1",
            },
        )
        assert replay.status_code == 200
        assert replay.json()["idempotent_replay"] is True
        assert replay.json()["reoptimized"] == applied.json()["reoptimized"]
        conflict = client.post(
            "/api/scenarios/SCN-READY/apply",
            headers=C_HEAD,
            json={
                "approve": True,
                "expected_version": 2,
                "expected_snapshot_hash": base_hash,
                "idempotency_key": "apply-1",
                "dispatch_offers": True,
            },
        )
        assert conflict.status_code == 409, conflict.text

        # Confirmación de W01 permanece intacta
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT state, acceptance_receipt_id FROM assignments WHERE id = ?", (asg_id,)).fetchone()
            assert row["state"] == "CONFIRMADA"
            assert row["acceptance_receipt_id"] is not None
        finally:
            conn.close()


def test_croma_authentic_adapter_pii_guard_and_degraded_modes(tmp_path):
    settings = Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        croma_enabled=True,
        croma_api_key="test-key-synthetic",
        croma_base_url="https://api.croma.run",
    )

    def _ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/cl/leychile/articles-search/v1"
        assert request.headers["Authorization"] == "Bearer test-key-synthetic"
        return httpx.Response(
            200,
            headers={"x-request-id": "req-croma-1"},
            json={
                "results": [
                    {
                        "id": "art-88",
                        "norm_number": "18620",
                        "article_number": "88",
                        "norm_title": "Código del Trabajo",
                        "text": "Duración de jornada ordinaria agrícola sujeta a condiciones climáticas.",
                        "version_date": "2026-01-01T00:00:00+00:00",
                    }
                ]
            },
        )

    adapter_ok = CromaSourceAdapter(settings, transport=httpx.MockTransport(_ok_handler))
    res = adapter_ok.query_normative("jornada agricola")
    assert res["status"] == "OK"
    assert res["references"][0]["title"] == "Código del Trabajo"
    assert res["references"][0]["source"]["provider"] == "CROMA"

    # Bloqueo local de PII sin tocar red
    with pytest.raises(YuntaError) as exc_info:
        adapter_ok.query_normative("revisar rut 12.345.678-9")
    assert exc_info.value.details["reason_code"] == "PII_BLOCKED"

    # 429 rate-limit y 401 degradados honestamente
    adapter_429 = CromaSourceAdapter(
        settings,
        transport=httpx.MockTransport(lambda _: httpx.Response(429, json={"error": "rate"})),
    )
    assert adapter_429.query_normative("descanso")["status"] == "RATE_LIMITED"

    adapter_401 = CromaSourceAdapter(
        settings,
        transport=httpx.MockTransport(lambda _: httpx.Response(401, json={"error": "unauthorized"})),
    )
    assert adapter_401.query_normative("descanso")["status"] == "UNAVAILABLE"


def test_proof_correction_csv_sanitization_agents_and_simulation_endpoints(tmp_path, monkeypatch):
    app, _, _ = _build_client(tmp_path, monkeypatch, llm_fixture=True)
    with TestClient(app) as client:
        # 1. Agentes F03 Smart Profile (sin guardar antes de confirmar)
        turn = client.post(
            "/api/agents/profile/interview",
            headers=W1_HEAD,
            json={
                "message": "Se podar y cosechar fruta, uso bus y estoy disponible toda la semana",
                "language": "es",
            },
        )
        assert turn.status_code == 200, turn.text
        assert turn.json()["mutates_worker_profile"] is False
        assert turn.json()["status"] == "AWAITING_CONFIRMATION"
        sess_id = turn.json()["session_id"]

        before_me = client.get("/api/workers/me", headers=W1_HEAD).json()
        conf = client.post(
            f"/api/agents/profile/interview/{sess_id}/confirm",
            headers=W1_HEAD,
            json={"confirm": True},
        )
        assert conf.status_code == 200, conf.text
        assert conf.json()["profile_version"] == before_me["profile_version"] + 1
        assert "poda" in conf.json()["skills_declared"]

        # 2. Smart Filter NL + catálogo + Smart Enrichment
        cat = client.get("/api/skills/catalog", headers=C_HEAD)
        assert cat.status_code == 200
        assert any(item["code"] == "cosecha" for item in cat.json()["catalog"])

        flt = client.post(
            "/api/agents/filter/parse",
            headers=C_HEAD,
            json={"query": "Necesito 2 personas para poda con bus a $25000", "language": "es"},
        )
        assert flt.status_code == 200
        assert "poda" in flt.json()["extracted"]["required_skills"]
        assert flt.json()["extracted"]["capacity"] == 2

        enr = client.post("/api/agents/enrichment/plan", headers=C_HEAD, json={})
        assert enr.status_code == 200
        plan_id = enr.json()["plan_id"]
        enr_ans = client.post(
            f"/api/agents/enrichment/{plan_id}/answer",
            headers=C_HEAD,
            json={"worker_id": "W02", "approve": True, "skills_add": ["poda"], "transport_add": ["BUS"]},
        )
        assert enr_ans.status_code == 200
        assert enr_ans.json()["status"] == "REOPTIMIZED"

        # 3. Proof lifecycle completo + corrección versionada + CSV sin inyección de fórmulas
        off = client.post("/api/assignments/offer", headers=C_HEAD, json={"faena_id": "A", "worker_id": "W01"})
        asg_id = off.json()["id"]
        client.post(f"/api/assignments/{asg_id}/accept", headers=W1_HEAD, json={"terms_version": 1})
        client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
        p2 = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT"})
        assert p2.status_code == 200
        sver = p2.json()["summary_version"]
        corr = client.post(f"/api/proof/{asg_id}/correct", headers=C_HEAD, json={"reason": "Ajuste hora"})
        assert corr.status_code == 200
        assert corr.json()["summary_version"] == sver + 1
        assert corr.json()["worker_ack"] is False

        evts = client.get(f"/api/proof/{asg_id}/events", headers=C_HEAD)
        assert evts.status_code == 200
        assert len(evts.json()["events"]) >= 3

        # Faena con fórmula potencial en título -> neutralizada con apóstrofe en CSV
        faena_formula = client.post(
            "/api/faenas",
            headers=C_HEAD,
            json={
                "title": "=CMD|' /C calc'!A0",
                "location_label": "Curicó",
                "start_at": (BASE + timedelta(days=5)).isoformat(),
                "end_at": (BASE + timedelta(days=5, hours=8)).isoformat(),
                "timezone": "America/Santiago",
                "capacity": 2,
                "currency": "CLP",
                "declared_pay_minor": 20000,
                "pay_unit": "JORNADA",
                "required_skills": ["cosecha"],
            },
        )
        assert faena_formula.status_code == 201, faena_formula.text
        fid = faena_formula.json()["id"]
        pub = client.post(
            f"/api/faenas/{fid}/publish",
            headers=C_HEAD,
            json={"expected_version": faena_formula.json()["version"]},
        )
        assert pub.status_code == 200, pub.text
        client.post("/api/assignments/offer", headers=C_HEAD, json={"faena_id": fid, "worker_id": "W01"})
        csv_resp = client.get(f"/api/faenas/{fid}/roster.csv", headers=C_HEAD)
        assert csv_resp.status_code == 200
        assert "'=CMD" in csv_resp.text

        # 4. Simulación F15 HTTP
        sim_latest = client.get("/api/simulation/latest", headers=C_HEAD)
        assert sim_latest.status_code == 200
        assert sim_latest.json()["summary"]["policy_summary"]["B2_yunta"]["coverage_rate"] > 0.6

        sim_run = client.post(
            "/api/simulation/run",
            headers=C_HEAD,
            json={"replicates": 4, "seed": 20261206, "scenarios": ["demo_2x10", "cancellations_high"]},
        )
        assert sim_run.status_code == 200
        assert all(
            st["invariant_violations"] == 0
            for st in sim_run.json()["summary"]["policy_summary"].values()
        )


def test_cookie_auth_csrf_origin_guard_and_login_rate_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "demo.sqlite"))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_ACCESS_CODE", SECRET)
    monkeypatch.setenv("DEMO_PASSWORD_CONTRATISTA", "pw-contratista-ok")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_MAX", "3")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")

    clock = FrozenClock(BASE)
    reset_demo(
        tmp_path / "demo.sqlite",
        clock,
        demo_mode=True,
        force=True,
        access_code=SECRET,
        passwords={"contratista": "pw-contratista-ok"},
    )
    app = main.create_app()
    with TestClient(app) as client:
        # 1. CSRF Origin mismatch bloqueado en mutación API (403)
        csrf = client.post(
            "/api/auth/login",
            headers={"Origin": "https://evil.example", "Host": "testserver"},
            json={"username": "contratista", "password": "pw-contratista-ok"},
        )
        assert csrf.status_code == 403

        # 2. Login exitoso por cookie y verificación en /api/auth/me
        ok = client.post(
            "/api/auth/login",
            json={"username": "contratista", "password": "pw-contratista-ok"},
        )
        assert ok.status_code == 200
        assert ok.json()["user"]["role"] == "CONTRACTOR"
        me = client.get("/api/auth/me")
        assert me.status_code == 200 and me.json()["role"] == "CONTRACTOR"

        # 3. Rate limit en intentos fallidos consecutivos (3 fallos -> 4to devuelve 429)
        client.post("/api/auth/logout")
        for _ in range(3):
            bad = client.post("/api/auth/login", json={"username": "contratista", "password": "wrong"})
            assert bad.status_code == 401
        limited = client.post("/api/auth/login", json={"username": "contratista", "password": "wrong"})
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
