"""T4/T5: mutaciones de demo y sincronización de llegadas por HTTP."""

from __future__ import annotations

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
RUN_ID = "run-mutations"


def _app(tmp_path: Path):
    path = tmp_path / "demo.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    seed_demo(conn, FrozenClock(BASE), run_id=RUN_ID, access_code=SECRET)
    conn.close()
    settings = Settings(
        database_path=path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
    )
    return create_app(settings=settings), access_codes(SECRET), path


def _headers(codes: dict[str, str], actor: str) -> dict[str, str]:
    return {"X-Demo-Access": codes[actor]}


def _offer_and_accept(
    client: TestClient,
    codes: dict[str, str],
    *,
    worker_id: str,
    faena_id: str = "A",
    opt_in_waitlist: bool = False,
    key: str | None = None,
) -> tuple[dict, dict]:
    contractor = _headers(codes, "C01")
    worker = _headers(codes, worker_id)
    suffix = key or worker_id
    offer = client.post(
        "/api/assignments/offer",
        headers=contractor,
        json={
            "faena_id": faena_id,
            "worker_id": worker_id,
            "idempotency_key": f"offer-{suffix}",
        },
    )
    assert offer.status_code == 201, offer.text
    assignment = offer.json()
    accept = client.post(
        f"/api/demo/assignments/{assignment['id']}/accept",
        headers=worker,
        json={
            "terms_version": 1,
            "expected_version": assignment["version"],
            "explicit_acceptance": True,
            "opt_in_waitlist": opt_in_waitlist,
            "idempotency_key": f"accept-{suffix}",
        },
    )
    assert accept.status_code == 200, accept.text
    return assignment, accept.json()


def test_t4_aceptacion_dto_cancelacion_contratista_y_recuperacion(tmp_path: Path) -> None:
    app, codes, _ = _app(tmp_path)
    with TestClient(app) as client:
        confirmed = {}
        for worker_id in ("W01", "W02", "W03"):
            _, record = _offer_and_accept(client, codes, worker_id=worker_id)
            confirmed[worker_id] = record
            assert record["state"] == "CONFIRMADA"
            assert record["faena_code"] == "A"
            assert record["worker_alias"] == f"Trabajador {worker_id}"
            assert record["acceptance_receipt_id"]
            assert record["acceptance_receipt"]["operational_note"].startswith("Comprobante")

        _, waiting = _offer_and_accept(
            client, codes, worker_id="W04", opt_in_waitlist=True
        )
        assert waiting["state"] == "EN_ESPERA"

        target = confirmed["W01"]
        cancel = client.post(
            f"/api/demo/assignments/{target['id']}/cancel",
            headers=_headers(codes, "C01"),
            json={
                "expected_version": target["version"],
                "actor_role": "CONTRACTOR",
                "reason": "Cambio de turno del contratista",
                "idempotency_key": "cancel-contractor-1",
            },
        )
        assert cancel.status_code == 200, cancel.text
        cancelled = cancel.json()
        assert cancelled["state"] == "CANCELADA"
        assert cancelled["worker_alias"] == "Trabajador W01"

        faena = client.get("/api/demo/faenas/A", headers=_headers(codes, "C01"))
        assert faena.status_code == 200, faena.text
        version = faena.json()["version"]
        recover = client.post(
            "/api/demo/faenas/A/recover",
            headers=_headers(codes, "C01"),
            json={"expected_faena_version": version, "idempotency_key": "recover-1"},
        )
        assert recover.status_code == 200, recover.text
        recovered = recover.json()
        assert any(item["state"] == "OFFERED" for item in recovered["vacancies"])
        offered = [
            item
            for item in recovered["assignments"]
            if item["worker_id"] == "W04" and item["state"] == "OFERTA_ENVIADA"
        ]
        assert offered


def test_t4_rechazo_con_version_y_confirmacion_explicita(tmp_path: Path) -> None:
    app, codes, _ = _app(tmp_path)
    with TestClient(app) as client:
        _, record = _offer_and_accept(client, codes, worker_id="W01")

        missing_confirmation = client.post(
            f"/api/demo/assignments/{record['id']}/cancel",
            headers=_headers(codes, "W01"),
            json={
                "expected_version": record["version"],
                "actor_role": "WORKER",
                "reason": "Cancelación",
                "idempotency_key": "cancel-sin-texto",
            },
        )
        assert missing_confirmation.status_code == 422

        missing_reason = client.post(
            f"/api/demo/assignments/{record['id']}/cancel",
            headers=_headers(codes, "C01"),
            json={
                "expected_version": record["version"],
                "actor_role": "CONTRACTOR",
                "idempotency_key": "cancel-sin-motivo",
            },
        )
        assert missing_reason.status_code == 422

        offer = client.post(
            "/api/assignments/offer",
            headers=_headers(codes, "C01"),
            json={
                "faena_id": "A",
                "worker_id": "W02",
                "idempotency_key": "offer-w02-decline",
            },
        )
        assert offer.status_code == 201, offer.text
        assignment = offer.json()
        decline = client.post(
            f"/api/demo/assignments/{assignment['id']}/decline",
            headers=_headers(codes, "W02"),
            json={
                "expected_version": assignment["version"],
                "reason": "No disponible",
                "idempotency_key": "decline-1",
            },
        )
        assert decline.status_code == 200, decline.text
        assert decline.json()["state"] == "RECHAZADA"


def test_t5_sincronizacion_idempotente_y_conflicto_por_asignacion(
    tmp_path: Path,
) -> None:
    app, codes, database = _app(tmp_path)
    with TestClient(app) as client:
        assignment, accepted = _offer_and_accept(client, codes, worker_id="W01")
        contractor = _headers(codes, "C01")
        event = {
            "local_id": "local-1",
            "assignment_id": assignment["id"],
            "occurred_at_device": BASE.isoformat(),
            "device_timezone": "America/Santiago",
            "expected_assignment_version": accepted["version"],
            "demo_run_id": RUN_ID,
        }
        missing = {
            **event,
            "local_id": "local-missing",
            "assignment_id": "A-INEXISTENTE",
        }
        response = client.post(
            "/api/arrivals/sync",
            headers=contractor,
            json={"events": [event, missing]},
        )
        assert response.status_code == 200, response.text
        results = response.json()["results"]
        assert results[0]["status"] == "SYNCED"
        assert results[0]["current_state"] == "ASISTIO"
        assert results[1]["status"] == "FAILED"

        replay = client.post(
            "/api/arrivals/sync", headers=contractor, json={"events": [event]}
        )
        assert replay.status_code == 200
        assert replay.json()["results"][0]["status"] == "SYNCED"

        other_local_id = {**event, "local_id": "local-2"}
        duplicated = client.post(
            "/api/arrivals/sync",
            headers=contractor,
            json={"events": [other_local_id]},
        )
        assert duplicated.status_code == 200
        assert duplicated.json()["results"][0]["status"] == "CONFLICT"

    conn = connect(database)
    try:
        assert conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] == 1
    finally:
        conn.close()
