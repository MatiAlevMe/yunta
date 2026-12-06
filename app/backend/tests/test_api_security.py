"""C12 — auth demo, tenant, rol, actor falso y rutas de voz ausentes (C21)."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import BASE, seed_tenant
from yunta import main
from yunta.api.deps import get_clock
from yunta.contracts.clock import FrozenClock, iso
from yunta.db import connect
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc

TENANT = "T01"
START = BASE + timedelta(days=2)
CLOCK = FrozenClock(BASE)


@pytest.fixture
def api(tmp_path, monkeypatch):
    path = tmp_path / "api.sqlite"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    main.app.dependency_overrides[get_clock] = lambda: CLOCK
    with TestClient(main.app) as client:
        conn = connect(path)
        seed_tenant(conn)
        seed_tenant(conn, tenant_id="T02")
        from yunta.services import workers as workers_svc

        workers_svc.create_worker(conn, CLOCK, tenant_id=TENANT, alias="W01", opt_in=True, worker_id="W01")
        draft = faenas_svc.create_faena(
            conn,
            CLOCK,
            tenant_id=TENANT,
            contractor_id="C01",
            title="Faena A",
            location_label="Lugar",
            start_at=START,
            end_at=START + timedelta(hours=4),
            timezone="America/Santiago",
            capacity=1,
            currency="CLP",
            declared_pay_minor=2_500_000,
            pay_unit="JORNADA",
            faena_id="A",
        )
        faenas_svc.publish_faena(
            conn, CLOCK, faena_id="A", tenant_id=TENANT, expected_version=draft["version"]
        )
        assignment = cupos.offer(conn, CLOCK, tenant_id=TENANT, faena_id="A", worker_id="W01")

        for token, tenant, actor_type, actor, role, expires in (
            ("TOKEN-C", "T01", "CONTRACTOR", "C01", "CONTRACTOR", BASE + timedelta(days=1)),
            ("TOKEN-W", "T01", "WORKER", "W01", "WORKER", BASE + timedelta(days=1)),
            ("TOKEN-X", "T02", "CONTRACTOR", "C02", "CONTRACTOR", BASE + timedelta(days=1)),
            ("TOKEN-EXP", "T01", "WORKER", "W01", "WORKER", BASE - timedelta(seconds=1)),
        ):
            conn.execute(
                "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (token, tenant, actor_type, actor, role, iso(expires), iso(BASE)),
            )

        yield client, conn, assignment
        conn.close()
    main.app.dependency_overrides.clear()


def test_c12_sin_codigo_devuelve_401(api):
    client, _, _ = api
    response = client.get("/api/dashboard")
    assert response.status_code == 401


def test_c12_sesion_expirada_devuelve_401(api):
    client, _, _ = api
    response = client.get("/api/dashboard", headers={"X-Demo-Access": "TOKEN-EXP"})
    assert response.status_code == 401


def test_c12_rol_sin_permiso_devuelve_403(api):
    client, _, _ = api
    response = client.get("/api/dashboard", headers={"X-Demo-Access": "TOKEN-W"})
    assert response.status_code == 403


def test_c12_tenant_ajeno_no_filtra_datos(api):
    client, _, _ = api
    response = client.get("/api/faenas/A", headers={"X-Demo-Access": "TOKEN-X"})
    assert response.status_code == 404
    assert "Faena A" not in response.text


def test_c12_actor_en_payload_es_rechazado(api):
    client, _, assignment = api
    response = client.post(
        f"/api/assignments/{assignment['id']}/accept",
        headers={"X-Demo-Access": "TOKEN-W"},
        json={"terms_version": 1, "worker_id": "W02"},
    )
    assert response.status_code == 422
    assert "worker_id" not in response.text or "extra" in response.text


def test_c12_aceptacion_valida_y_idempotente(api):
    client, conn, assignment = api
    payload = {"terms_version": 1, "idempotency_key": "api-accept"}
    first = client.post(
        f"/api/assignments/{assignment['id']}/accept",
        headers={"X-Demo-Access": "TOKEN-W"},
        json=payload,
    )
    assert first.status_code == 200
    assert first.json()["state"] == "CONFIRMADA"

    second = client.post(
        f"/api/assignments/{assignment['id']}/accept",
        headers={"X-Demo-Access": "TOKEN-W"},
        json=payload,
    )
    assert second.status_code == 200
    assert second.json()["receipt"]["id"] == first.json()["receipt"]["id"]
    assert conn.execute("SELECT COUNT(*) FROM acceptance_receipts").fetchone()[0] == 1


def test_c21_voz_y_static_audio_no_estan_montados(api):
    client, _, _ = api
    assert client.get("/api/voice/salud").status_code == 404
    assert client.get("/api/voice/tts").status_code == 404
    assert client.get("/static/audio/demo.mp3").status_code == 404
