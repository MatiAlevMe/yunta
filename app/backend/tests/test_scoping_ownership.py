"""Aislamiento por actor en la API: un trabajador no ve ni opera datos de otro.

Origen: auditoría cruzada de `verificacion-core` (2026-12-06). `/api/demo/faenas` devolvía todas las
asignaciones a cualquier rol, y Proof y evaluaciones aceptaban la asignación de otra persona. Contrato:
`backend/INTEGRACION_BACKEND.md` («Worker solo sus datos») y ADR 0006 (el actor sale de la sesión).
"""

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


def _app(tmp_path: Path, *, demo_mode: bool = True):
    path = tmp_path / "demo.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    seed_demo(conn, FrozenClock(BASE), run_id="run-scoping", access_code=SECRET)
    conn.close()
    settings = Settings(
        database_path=path,
        demo_mode=demo_mode,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
        channel_mode="simulated",
    )
    return create_app(settings=settings), access_codes(SECRET)


def _offer(client: TestClient, headers: dict[str, str], worker_id: str, key: str) -> str:
    response = client.post(
        "/api/assignments/offer",
        headers=headers,
        json={"faena_id": "A", "worker_id": worker_id, "idempotency_key": key},
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def _accept(client: TestClient, headers: dict[str, str], assignment_id: str, key: str) -> None:
    response = client.post(
        f"/api/assignments/{assignment_id}/accept",
        headers=headers,
        json={"terms_version": 1, "explicit_acceptance": True, "idempotency_key": key},
    )
    assert response.status_code == 200, response.text


def test_trabajador_solo_ve_sus_asignaciones_en_faenas(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker_one = {"X-Demo-Access": codes["W01"]}
        worker_three = {"X-Demo-Access": codes["W03"]}

        first = _offer(client, contractor, "W01", "offer-w01")
        _accept(client, worker_one, first, "accept-w01")
        second = _offer(client, contractor, "W03", "offer-w03")
        _accept(client, worker_three, second, "accept-w03")

        as_worker = client.get("/api/demo/faenas", headers=worker_three)
        assert as_worker.status_code == 200, as_worker.text
        faena = next(item for item in as_worker.json() if item["id"] == "A")
        worker_ids = {item["worker_id"] for item in faena["assignments"]}
        assert worker_ids == {"W03"}, worker_ids
        assert second in {item["id"] for item in faena["assignments"]}
        assert first not in {item["id"] for item in faena["assignments"]}
        # Los agregados de la faena no se acotan: el trabajador sigue viendo cupos disponibles.
        assert faena["confirmed_count"] == 2

        detail = client.get("/api/demo/faenas/A", headers=worker_three)
        assert detail.status_code == 200, detail.text
        assert {item["worker_id"] for item in detail.json()["assignments"]} == {"W03"}

        as_contractor = client.get("/api/demo/faenas", headers=contractor)
        assert as_contractor.status_code == 200, as_contractor.text
        full = next(item for item in as_contractor.json() if item["id"] == "A")
        assert {item["worker_id"] for item in full["assignments"]} == {"W01", "W03"}


def test_trabajador_no_lee_proof_de_otra_persona(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker_one = {"X-Demo-Access": codes["W01"]}
        worker_three = {"X-Demo-Access": codes["W03"]}

        assignment = _offer(client, contractor, "W01", "offer-w01")
        _accept(client, worker_one, assignment, "accept-w01")

        checkin = client.post(
            f"/api/proof/{assignment}/event",
            headers=worker_one,
            json={"kind": "CHECKIN", "client_event_id": "evt-1"},
        )
        assert checkin.status_code == 200, checkin.text

        forbidden = client.get(f"/api/proof/{assignment}", headers=worker_three)
        assert forbidden.status_code == 403, forbidden.text
        forbidden_events = client.get(f"/api/proof/{assignment}/events", headers=worker_three)
        assert forbidden_events.status_code == 403, forbidden_events.text


def test_trabajador_no_evalua_asignacion_ajena(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker_one = {"X-Demo-Access": codes["W01"]}
        worker_three = {"X-Demo-Access": codes["W03"]}

        assignment = _offer(client, contractor, "W01", "offer-w01")
        _accept(client, worker_one, assignment, "accept-w01")

        response = client.post(
            "/api/evaluations",
            headers=worker_three,
            json={
                "assignment_id": assignment,
                "direction": "WORKER_TO_CONTRACTOR",
                "answers": [{"question": "puntualidad", "answer": "buena"}],
            },
        )
        assert response.status_code == 403, response.text


def test_ack_de_trabajador_exige_sesion_de_trabajador(tmp_path: Path) -> None:
    app, codes = _app(tmp_path)
    with TestClient(app) as client:
        contractor = {"X-Demo-Access": codes["C01"]}
        worker_one = {"X-Demo-Access": codes["W01"]}

        assignment = _offer(client, contractor, "W01", "offer-w01")
        _accept(client, worker_one, assignment, "accept-w01")

        # Un contratista no puede firmar el ACK del trabajador: la confianza debe ser bilateral.
        response = client.post(
            f"/api/proof/{assignment}/event",
            headers=contractor,
            json={"kind": "WORKER_ACK"},
        )
        assert response.status_code == 403, response.text


def test_codigo_de_acceso_demo_no_autentica_fuera_de_modo_demo(tmp_path: Path) -> None:
    app, codes = _app(tmp_path, demo_mode=False)
    with TestClient(app) as client:
        response = client.get("/api/demo/faenas", headers={"X-Demo-Access": codes["W01"]})
        assert response.status_code == 403, response.text
