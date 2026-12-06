"""Regresión HTTP de faenas nuevas, Proof criptográfico y proyección operacional."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from passport_llm_helpers import ScriptedLLM
from test_release_qa_gate import _login, _seed_db
from yunta.agents.smart_profile import SmartProfileExtraction
from yunta.api.deps import get_clock
from yunta.contracts.clock import FrozenClock, iso
from yunta.db import connect
from yunta.jobs.outbox import claim_send, pending
from yunta.main import create_app


def _run_app(tmp_path, *, llm=None, **options):
    path = tmp_path / "demo.sqlite"
    settings = replace(_seed_db(path), **options)
    clock = FrozenClock(datetime.now(UTC))
    app = create_app(settings=settings, llm_client=llm)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, path, clock, settings


def _header(settings, suffix):
    return {"X-Demo-Access": f"{settings.demo_access_code}-{suffix}"}


def _ok(response, status=200):
    assert response.status_code == status, response.text
    return response.json()


def _create_faena(client, clock, route, *, skills=()):
    start = clock.now() + timedelta(hours=30)
    return _ok(client.post("/api/faenas", json={
        "title": "Faena nueva de prueba", "location_label": "Zona de prueba", "start_at": iso(start),
        "end_at": iso(start + timedelta(hours=4)), "timezone": "America/Santiago", "capacity": 1,
        "currency": "CLP", "declared_pay_minor": 22000, "pay_unit": "JORNADA", "required_skills": list(skills),
        "transport_options": [route] if route else [],
    }), 201)


def _route(clock, mode="VAN"):
    return {"mode": mode, "pickup_zone": "Zona de recogida QA",
            "departure_at": iso(clock.now() + timedelta(hours=29)), "seats": 1}


def _publish(client, faena):
    return _ok(client.post(f"/api/faenas/{faena['id']}/publish", json={"expected_version": faena["version"]}))


def _offer(client, faena, worker_id, transport_id=None):
    return _ok(client.post("/api/assignments/offer", json={
        "faena_id": faena["id"], "worker_id": worker_id, "transport_option_id": transport_id,
    }), 201)


def _accept(client, headers, assignment, faena, *, wait=True):
    return client.post(f"/api/assignments/{assignment['id']}/accept", headers=headers, json={
        "terms_version": faena["terms_version"], "opt_in_waitlist": wait, "explicit_acceptance": True,
    })


def test_new_faena_dispatch_last_slot_and_recovery_http(tmp_path):
    extraction = SmartProfileExtraction(
        competencies=[{"activity_code": "riego"}],
        ready_for_confirmation=True, summary_for_confirmation="Riego en faenas",
    )
    app, _, clock, settings = _run_app(
        tmp_path, llm=ScriptedLLM((SmartProfileExtraction, extraction)), optimized_waves_enabled=True
    )
    with TestClient(app) as contractor, TestClient(app) as workers:
        _login(contractor, "contratista")
        worker_headers = [_header(settings, worker) for worker in ("W01", "W02")]
        for headers in worker_headers:
            turn = _ok(workers.post("/api/agents/profile/interview", headers=headers,
                                    json={"message": "Tengo experiencia en riego"}))
            _ok(workers.post(f"/api/agents/profile/interview/{turn['session_id']}/confirm",
                             headers=headers, json={"confirm": True}))
            passport = _ok(workers.get("/api/passport/me", headers=headers))
            assert any(item["activity_code"] == "riego" for item in passport["competencies"])

        initial = _route(clock)
        faena = _publish(contractor, _create_faena(contractor, clock, initial, skills=("riego",)))
        path = f"/api/faenas/{faena['id']}"
        old_transport = faena["transport_options"][0]["id"]
        stale = _offer(contractor, faena, "W01", old_transport)
        revised = {**initial, "pickup_zone": "Punto corregido QA"}
        self_route = {**initial, "mode": "SELF", "pickup_zone": "Acceso de la faena"}
        assert contractor.patch(path, json={"expected_version": 1, "transport_options": [revised]}).status_code == 409
        invalid_departure = {**revised, "departure_at": faena["end_at"]}
        assert contractor.patch(path, json={"expected_version": faena["version"],
                                            "transport_options": [invalid_departure]}).status_code == 422
        changed = _ok(contractor.patch(path, json={
            "expected_version": faena["version"], "transport_options": [revised, self_route],
        }))
        assert changed["terms_version"] == faena["terms_version"] + 1
        assert changed["terms_hash"] != faena["terms_hash"]
        assert _accept(workers, worker_headers[0], stale, faena).status_code == 409
        options = {item["mode"]: item["id"] for item in changed["transport_options"]}
        assert old_transport not in options.values()
        for unsuitable in (old_transport, options["SELF"]):
            assert contractor.post("/api/assignments/offer", json={
                "faena_id": faena["id"], "worker_id": "W01", "transport_option_id": unsuitable,
            }).status_code == 422

        plan = _ok(contractor.post("/api/optimization/propose", json={}))
        selected = next(item for item in plan["proposals"] if item["faena_id"] == faena["id"])
        assert selected["transport_option_id"] == options["VAN"]
        assert len({item["faena_id"] for item in plan["proposals"]}) >= 2
        dispatched = _ok(contractor.post("/api/optimization/proposals/dispatch", json={
            "approve": True, "expected_snapshot_hash": plan["snapshot_hash"], "option_ids": [selected["option_id"]],
        }))["dispatched"][0]
        by_worker = {selected["worker_id"]: {"id": dispatched["assignment_id"]}}
        other = next(worker for worker in ("W01", "W02") if worker not in by_worker)
        by_worker[other] = _offer(contractor, changed, other, options["VAN"])
        other_headers = _header(settings, other)
        other_path = f"/api/assignments/{by_worker[other]['id']}"
        assert workers.post(f"{other_path}/accept", headers=other_headers, json={
            "terms_version": changed["terms_version"], "expected_version": 99,
        }).status_code == 409
        assert workers.post(f"{other_path}/decline", headers=other_headers, json={
            "expected_version": 99,
        }).status_code == 409
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(
                lambda pair: _ok(_accept(workers, _header(settings, pair[0]), pair[1], changed)), by_worker.items()
            ))
        assert sorted(item["state"] for item in results) == ["CONFIRMADA", "EN_ESPERA"]
        winner = next(item for item in results if item["state"] == "CONFIRMADA")
        waiting = next(item for item in results if item["state"] == "EN_ESPERA")
        assert contractor.patch(path, json={
            "expected_version": changed["version"], "transport_options": []
        }).json()["error"]["code"] == "TERMS_CHANGED"

        assert workers.post(f"/api/assignments/{winner['id']}/cancel",
                            headers=_header(settings, winner["worker_id"]),
                            json={"expected_version": 99}).status_code == 409
        cancel = _ok(workers.post(f"/api/assignments/{winner['id']}/cancel",
                                 headers=_header(settings, winner["worker_id"]), json={}))
        assert cancel["vacancy_id"]
        clock.advance(timedelta(seconds=20))
        recovery_plan = _ok(contractor.get(f"{path}/recovery-plan", params={"include_diagnostic": False}))
        assert recovery_plan["vacancies"][0]["recommended_worker_id"] == waiting["worker_id"]
        cycle = _ok(contractor.post("/api/jobs/run-cycle"))
        assert any(item["state"] == "OFFERED" for item in cycle["recovered_vacancies"])
        assert _ok(_accept(workers, _header(settings, waiting["worker_id"]), waiting, changed))["state"] == "CONFIRMADA"

        day = datetime.fromisoformat(changed["start_at"]).astimezone(ZoneInfo("America/Santiago")).date()
        dashboard = _ok(contractor.get("/api/dashboard", params={"date": str(day)}))
        item = next(item for item in dashboard["faenas"] if item["faena_id"] == faena["id"])
        assert dashboard["provenance"] == "synthetic"
        assert dashboard["what_if"]["provenance"] == "projection"
        assert item["coverage"] == {"requested": 1, "confirmed": 1, "deficit": 0, "rate": 1}
        assert item["recovery"]["recovered"] == 1 and item["recovery"]["mean_seconds"] == 20
        assert item["cancellations"] == 1
        assert next(option for option in item["transport_constraints"] if option["mode"] == "VAN")["seats_available"] == 0
        assert "text/csv" in contractor.get(f"{path}/roster.csv").headers["content-type"]


def test_proof_challenge_security_and_passport_http(tmp_path):
    app, path, clock, settings = _run_app(
        tmp_path, proof_challenge_secret="synthetic-proof-key-for-tests-only", proof_challenge_required=True,
        proof_challenge_ttl_seconds=60,
    )
    with TestClient(app) as contractor, TestClient(app) as workers:
        _login(contractor, "contratista")
        w1, w2 = (_header(settings, who) for who in ("W01", "W02"))
        faena = _publish(contractor, _create_faena(contractor, clock, None))
        first = _offer(contractor, faena, "W01")
        second = _offer(contractor, faena, "W02")
        issue_path = f"/api/proof/{first['id']}/challenges"
        proof_path = f"/api/proof/{first['id']}"
        assert contractor.post(issue_path, json={"kind": "CHECKIN"}).status_code == 409
        accepted = _ok(_accept(workers, w1, first, faena))
        assert contractor.post(issue_path, json={"kind": "CHECKIN"}).status_code == 409
        clock.set(datetime.fromisoformat(faena["start_at"]) - timedelta(minutes=10))

        proof_id = "pending-capture-qa"
        epoch = _ok(contractor.get("/api/demo/dashboard"))["demo_run_id"]
        pending = _ok(workers.post("/api/arrivals/sync", headers=w1, json={"events": [{
            "local_id": proof_id, "assignment_id": first["id"], "occurred_at_device": iso(clock.now()),
            "device_timezone": "America/Santiago", "expected_assignment_version": accepted["version"],
            "demo_run_id": epoch,
        }]}))["results"][0]
        assert pending["proof_status"] == "PENDING_VALIDATION"
        assert pending["current_state"] == "CONFIRMADA"
        queued = _ok(workers.post("/api/sync/proof-events", headers=w1, json={"events": [{
            "client_event_id": proof_id, "assignment_id": first["id"], "event_type": "CHECKIN",
            "occurred_at_device": iso(clock.now()), "demo_run_id": epoch, "payload_version": 1,
        }]}))["results"][0]
        assert queued["status"] == "CONFLICT" and queued["proof_status"] == "PENDING_VALIDATION"
        assert contractor.post(f"{proof_path}/code", json={"worker_id": "W01"}).status_code == 409
        assert contractor.post(f"{proof_path}/event", json={"kind": "CHECKIN"}).status_code == 409
        assert workers.post(issue_path, headers=w1, json={"kind": "CHECKIN"}).status_code == 403
        assert contractor.post(issue_path, headers={"Origin": "https://untrusted.invalid"},
                               json={"kind": "CHECKIN"}).status_code == 403

        def issue(kind="CHECKIN"):
            response = contractor.post(issue_path, json={"kind": kind})
            assert response.headers.get("Cache-Control") == "no-store"
            return _ok(response, 201)

        def validate(challenge, headers=w1, *, method="QR", credential=None, kind=None, endpoint=issue_path):
            default = challenge["qr_payload"] if method == "QR" else challenge["manual_code"]
            return workers.post(f"{endpoint}/{challenge['challenge_id']}/validate", headers=headers, json={
                "kind": kind or challenge["kind"], "method": method, "credential": default if credential is None else credential,
            })

        expired = issue()
        clock.advance(timedelta(seconds=60))
        assert validate(expired).status_code == 409
        revoked = issue()
        revoke_path = f"{issue_path}/{revoked['challenge_id']}/revoke"
        assert workers.post(revoke_path, headers=w1).status_code == 403
        assert _ok(contractor.post(revoke_path))["status"] == "REVOKED"
        assert validate(revoked).status_code == 409
        challenge = issue()
        assert validate(challenge, w2).status_code == 403
        assert validate(challenge, kind="CHECKOUT").status_code == 404
        assert validate(challenge, w2, endpoint=f"/api/proof/{second['id']}/challenges").status_code == 404

        foreign = _header(settings, "FOREIGN")
        conn = connect(path)
        try:
            conn.execute("INSERT INTO tenants (id, display_name, country_pack, timezone, created_at) "
                         "VALUES ('T-OTHER', 'Tenant de prueba', 'cl', 'UTC', ?)", (iso(clock.now()),))
            conn.execute("INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
                         "VALUES (?, 'T-OTHER', 'WORKER', 'W01', 'WORKER', ?, ?)",
                         (foreign["X-Demo-Access"], iso(clock.now() + timedelta(days=1)), iso(clock.now())))
            row = conn.execute("SELECT code_hash, manual_hash FROM proof_codes WHERE id = ?",
                               (challenge["challenge_id"],)).fetchone()
            assert all(len(value) == 64 for value in row)
            assert challenge["manual_code"] != row["manual_hash"]
        finally:
            conn.close()
        assert validate(challenge, foreign).status_code == 404
        assert validate(challenge, credential="invalid").status_code == 422
        for _ in range(5):
            assert validate(challenge, method="MANUAL", credential="incorrect").status_code == 422
        assert validate(challenge, method="MANUAL").status_code == 429
        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(lambda _: validate(challenge).status_code, range(2)))
        assert sorted(statuses) == [200, 409]
        assert validate(challenge).status_code == 409

        assert contractor.post(issue_path, json={"kind": "CHECKOUT"}).status_code == 409
        clock.set(datetime.fromisoformat(faena["end_at"]))
        checkout = issue("CHECKOUT")
        confirmed = _ok(validate(checkout, method="MANUAL"))
        version = confirmed["proof"]["summary_version"]
        assert confirmed["proof"]["status"] == "AWAITING_ACK"
        _ok(contractor.post(f"{proof_path}/event", json={"kind": "CONTRACTOR_ACK", "summary_version": version}))
        _ok(workers.post(f"{proof_path}/event", headers=w1, json={"kind": "WORKER_ACK", "summary_version": version}))
        summary = _ok(contractor.get(proof_path))
        assert summary["status"] == "VERIFIED_BILATERAL"
        assert set(summary["cryptographic_checks"]) == {"CHECKIN", "CHECKOUT"}
        passport = _ok(workers.get("/api/passport/me", headers=w1))
        assert passport["labor_history"]["indicators"]["bilaterally_verified_shifts"] >= 1
        assert len([row for row in _ok(contractor.get("/api/arrivals"))["arrivals"]
                    if row["assignment_id"] == first["id"]]) == 1

    restarted = create_app(settings=settings)
    restarted.dependency_overrides[get_clock] = lambda: clock
    with TestClient(restarted) as client:
        _login(client, "contratista")
        assert _ok(client.get(proof_path))["status"] == "VERIFIED_BILATERAL"
        assert _ok(client.get("/api/ready"))["migraciones"]["ultima"] == 13


def test_outbox_claim_survives_competing_dispatch_and_restart(tmp_path):
    app, path, clock, _ = _run_app(tmp_path)
    with TestClient(app) as client:
        _login(client, "contratista")
        faena = _publish(client, _create_faena(client, clock, None))
        _offer(client, faena, "W01")
        conn = connect(path)
        try:
            item = pending(conn, clock.now(), tenant_id="T01", limit=1)[0]
            assert not pending(conn, clock.now(), tenant_id="T-OTHER", limit=5)
        finally:
            conn.close()

    def take(_):
        conn = connect(path)
        try:
            return claim_send(conn, clock, item["id"])
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(take, range(2))) == [False, True]
    conn = connect(path)
    try:
        stored = conn.execute("SELECT state, attempts FROM outbox WHERE id = ?", (item["id"],)).fetchone()
        assert tuple(stored) == ("UNKNOWN", 1)
        assert item["id"] not in {row["id"] for row in pending(conn, clock.now(), limit=50)}
    finally:
        conn.close()


def test_readiness_blocks_required_proof_without_secret(tmp_path):
    app, _, _, _ = _run_app(tmp_path, proof_challenge_required=True)
    with TestClient(app) as client:
        assert client.get("/api/ready").status_code == 503
        assert client.get("/api/salud").status_code == 200
