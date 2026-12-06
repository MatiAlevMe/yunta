"""H4 — fixtures, reset protegido, smoke y recorrido E2E (C14, C15, C20)."""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import BASE
from yunta import main
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect
from yunta.demo.reset import ResetRefused, reset_demo
from yunta.demo.smoke import smoke_violations
from yunta.integrations.base import SimulatedChannel
from yunta.contracts.enums import DeliveryState
from yunta.jobs.outbox import dispatch_pending
from yunta.services import arrivals as arrivals_svc
from yunta.services import assignments as cupos
from yunta.services import recovery
from yunta.services.dashboard import dashboard

TENANT = "T01"
BACKEND_DIR = Path(__file__).resolve().parents[1]


def demo_db(tmp_path):
    return tmp_path / "demo.sqlite"


def test_c15_reset_desde_estados_sucios_y_base_no_demo(tmp_path, clock):
    path = demo_db(tmp_path)
    first = reset_demo(path, clock, demo_mode=True, force=True)
    assert first["hash"]
    assert len(first["workers"]) == 9

    conn = connect(path)
    conn.execute(
        "INSERT INTO workers (id, tenant_id, alias, language, profile_version, created_at, updated_at) "
        "VALUES ('W99', 'T01', 'Sucio', 'es-CL', 1, '2026-01-01T00:00:00+00:00', "
        "'2026-01-01T00:00:00+00:00')"
    )
    conn.execute("UPDATE faenas SET capacity = 99 WHERE id = 'A'")
    conn.close()

    second = reset_demo(path, clock, demo_mode=True, force=True)
    assert second["hash"] == first["hash"]
    assert second["run_id"] != first["run_id"]
    assert second["epoch"]["demo_run_id"] == second["run_id"]

    conn = connect(path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM workers").fetchone()[0] == 9
        assert conn.execute("SELECT capacity FROM faenas WHERE id = 'A'").fetchone()[0] == 3
    finally:
        conn.close()

    with pytest.raises(ResetRefused):
        reset_demo(path, clock, demo_mode=False, force=True)
    with pytest.raises(ResetRefused):
        reset_demo(path, clock, demo_mode=True, force=False)
    with pytest.raises(ResetRefused):
        reset_demo(tmp_path / "real.sqlite", clock, demo_mode=True, force=True)


def test_c15_no_hay_ruta_http_de_reset(tmp_path, monkeypatch):
    path = demo_db(tmp_path)
    reset_demo(path, _clock(), demo_mode=True, force=True)
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    with TestClient(main.app) as client:
        assert client.post("/api/demo/reset").status_code == 404
        assert client.get("/api/demo/reset").status_code == 404


def test_c14_llegada_repetida_epoca_anterior_y_duplicado(tmp_path, clock):
    path = demo_db(tmp_path)
    seeded = reset_demo(path, clock, demo_mode=True, force=True)
    conn = connect(path)

    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    cupos.accept(
        conn, clock, assignment_id=assignment["id"], worker_id="W01", tenant_id=TENANT, terms_version=1
    )

    first = arrivals_svc.checkin(
        conn,
        clock,
        tenant_id=TENANT,
        local_id="LOCAL-1",
        assignment_id=assignment["id"],
        actor_id="W01",
        client_occurred_at=clock.now(),
        demo_run_id=seeded["run_id"],
    )
    again = arrivals_svc.checkin(
        conn,
        clock,
        tenant_id=TENANT,
        local_id="LOCAL-1",
        assignment_id=assignment["id"],
        actor_id="W01",
        client_occurred_at=clock.now(),
        demo_run_id=seeded["run_id"],
    )
    assert first["id"] == again["id"]

    with pytest.raises(YuntaError) as exc:
        arrivals_svc.checkin(
            conn,
            clock,
            tenant_id=TENANT,
            local_id="LOCAL-2",
            assignment_id=assignment["id"],
            actor_id="W01",
            client_occurred_at=clock.now(),
            demo_run_id="run-anterior",
        )
    assert exc.value.code is ErrorCode.CONFLICT

    second_assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W02")
    cupos.accept(
        conn,
        clock,
        assignment_id=second_assignment["id"],
        worker_id="W02",
        tenant_id=TENANT,
        terms_version=1,
    )
    with pytest.raises(YuntaError) as exc:
        arrivals_svc.checkin(
            conn,
            clock,
            tenant_id=TENANT,
            local_id="LOCAL-3",
            assignment_id=assignment["id"],
            actor_id="W01",
            client_occurred_at=clock.now(),
            demo_run_id=seeded["run_id"],
        )
    assert exc.value.code is ErrorCode.CONFLICT
    assert conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] == 1


def test_c20_recorrido_vertical_dos_faenas(tmp_path, clock):
    path = demo_db(tmp_path)
    seeded = reset_demo(path, clock, demo_mode=True, force=True)
    conn = connect(path)

    a_assignments = {}
    for worker in ("W01", "W02", "W03", "W04"):
        a_assignments[worker] = cupos.offer(
            conn, clock, tenant_id=TENANT, faena_id="A", worker_id=worker
        )["id"]
    for worker in ("W01", "W02", "W03"):
        cupos.accept(
            conn,
            clock,
            assignment_id=a_assignments[worker],
            worker_id=worker,
            tenant_id=TENANT,
            terms_version=1,
            transport_option_id="TR-A",
        )
    waiting = cupos.accept(
        conn,
        clock,
        assignment_id=a_assignments["W04"],
        worker_id="W04",
        tenant_id=TENANT,
        terms_version=1,
        opt_in_waitlist=True,
    )
    assert waiting["state"] == "EN_ESPERA"

    b_assignments = {}
    for worker in ("W05", "W06", "W07"):
        b_assignments[worker] = cupos.offer(
            conn, clock, tenant_id=TENANT, faena_id="B", worker_id=worker
        )["id"]
    for worker in ("W05", "W06"):
        cupos.accept(
            conn,
            clock,
            assignment_id=b_assignments[worker],
            worker_id=worker,
            tenant_id=TENANT,
            terms_version=1,
            transport_option_id="TR-B",
        )
    no_travel = cupos.accept(
        conn,
        clock,
        assignment_id=b_assignments["W07"],
        worker_id="W07",
        tenant_id=TENANT,
        terms_version=1,
        opt_in_waitlist=True,
    )
    assert no_travel["state"] == "EN_ESPERA"

    cancelled = cupos.cancel(
        conn, clock, assignment_id=a_assignments["W02"], worker_id="W02", tenant_id=TENANT
    )
    assert cancelled["vacancy_id"]
    recovered = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert recovered[0]["worker_id"] == "W04"
    confirmed = cupos.accept(
        conn,
        clock,
        assignment_id=a_assignments["W04"],
        worker_id="W04",
        tenant_id=TENANT,
        terms_version=1,
        transport_option_id="TR-A",
    )
    assert confirmed["state"] == "CONFIRMADA"

    arrivals_svc.checkin(
        conn,
        clock,
        tenant_id=TENANT,
        local_id="LOCAL-A-W01",
        assignment_id=a_assignments["W01"],
        actor_id="W01",
        client_occurred_at=clock.now(),
        demo_run_id=seeded["run_id"],
    )

    channel = SimulatedChannel(DeliveryState.DELIVERED)
    dispatched = dispatch_pending(conn, clock, channel)
    assert dispatched["sent"] >= 1
    assert conn.execute(
        "SELECT COUNT(*) FROM outbox o WHERE o.state IN ('PENDING', 'FAILED') "
        "AND NOT EXISTS (SELECT 1 FROM outbox_suppressions s WHERE s.outbox_id = o.id)"
    ).fetchone()[0] == 0

    panel = {item["faena_id"]: item for item in dashboard(conn, TENANT)["faenas"]}
    assert panel["A"]["confirmed"] == 3
    assert panel["A"]["remaining"] == 0
    assert panel["B"]["confirmed"] == 2
    assert panel["B"]["remaining"] == 0

    assert (
        conn.execute("SELECT COUNT(*) FROM operational_events WHERE type = 'assignment.cancelled'").fetchone()[0]
        == 1
    )
    assert (
        conn.execute("SELECT COUNT(*) FROM operational_events WHERE type = 'recovery.completed'").fetchone()[0]
        == 1
    )
    assert (
        conn.execute("SELECT COUNT(*) FROM operational_events WHERE type = 'proof.checkin'").fetchone()[0]
        == 1
    )
    assert smoke_violations(conn) == []
    conn.close()


def test_smoke_cli_sale_con_codigo_1_si_hay_violacion(tmp_path, clock):
    path = demo_db(tmp_path)
    reset_demo(path, clock, demo_mode=True, force=True)
    env = {**os.environ, "DATABASE_PATH": str(path), "DEMO_MODE": "true", "VERIFY_EGRESS": "false"}

    ok = subprocess.run(
        [sys.executable, "-m", "yunta.demo", "--db", str(path), "smoke"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stderr

    conn = connect(path)
    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    cupos.accept(
        conn, clock, assignment_id=assignment["id"], worker_id="W01", tenant_id=TENANT, terms_version=1
    )
    conn.execute("DROP TRIGGER trg_faenas_capacity_guard")
    conn.execute("UPDATE faenas SET capacity = 0 WHERE id = 'A'")
    conn.close()

    broken = subprocess.run(
        [sys.executable, "-m", "yunta.demo", "--db", str(path), "smoke"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    assert broken.returncode == 1
    assert "I1" in broken.stdout


def _clock():
    from yunta.contracts.clock import FrozenClock

    return FrozenClock(BASE)
