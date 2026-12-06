"""Pruebas complementarias E2E HTTP: aislamiento multi-tenant, capacidades, SPA y guardas D13/D23."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from yunta.api.deps import get_clock
from yunta.api.openapi import operation_ids
from yunta.config import Settings
from yunta.contracts.clock import FrozenClock, iso
from yunta.db import connect
from yunta.demo.fixtures import access_codes, seed_demo
from yunta.demo.smoke import smoke_violations
from yunta.main import create_app
from yunta.persistence.migrator import apply_migrations

SECRET = "sintetico" * 3
BASE = datetime(2027, 1, 10, 12, 0, tzinfo=UTC)


def _setup_app(tmp_path: Path, *, run_id: str = "run-e2e-http", with_web_dist: bool = False):
    path = tmp_path / "demo.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    clock = FrozenClock(BASE)
    seed_demo(conn, clock, run_id=run_id, access_code=SECRET)
    conn.execute(
        "INSERT INTO tenants (id, display_name, country_pack, timezone, demo_mode, created_at) "
        "VALUES ('T02', 'Otro Tenant', 'cl', 'America/Santiago', 1, ?)",
        (iso(BASE),),
    )
    conn.execute(
        "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
        "VALUES ('FOREIGN-C', 'T02', 'CONTRACTOR', 'C02', 'CONTRACTOR', ?, ?)",
        (iso(BASE + timedelta(days=30)), iso(BASE)),
    )
    conn.close()

    web_dist = None
    if with_web_dist:
        web_dist = tmp_path / "web"
        web_dist.mkdir()
        (web_dist / "index.html").write_text("<!doctype html><html><body>Yunta SPA</body></html>", encoding="utf-8")

    settings = Settings(
        database_path=path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
        web_dist=web_dist,
    )
    app = create_app(settings=settings)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, path, access_codes(SECRET)


def test_cancelacion_contratista_roles_y_recuperacion_completa(tmp_path: Path) -> None:
    app, db_path, codes = _setup_app(tmp_path)
    contractor = {"X-Demo-Access": codes["C01"]}
    foreign = {"X-Demo-Access": "FOREIGN-C"}
    w1 = {"X-Demo-Access": codes["W01"]}
    w2 = {"X-Demo-Access": codes["W02"]}
    w3 = {"X-Demo-Access": codes["W03"]}
    w4 = {"X-Demo-Access": codes["W04"]}

    with TestClient(app) as client:
        ids: dict[str, str] = {}
        for wid, hdr in (("W01", w1), ("W02", w2), ("W03", w3), ("W04", w4)):
            offer = client.post(
                "/api/assignments/offer",
                headers=contractor,
                json={"faena_id": "A", "worker_id": wid, "idempotency_key": f"off-{wid}"},
            )
            assert offer.status_code == 201, offer.text
            ids[wid] = offer.json()["id"]
            acc = client.post(
                f"/api/demo/assignments/{ids[wid]}/accept",
                headers=hdr,
                json={
                    "terms_version": 1,
                    "expected_version": 1,
                    "explicit_acceptance": True,
                    "opt_in_waitlist": True,
                    "transport_option_id": "TR-A",
                    "idempotency_key": f"acc-{wid}",
                },
            )
            assert acc.status_code == 200, acc.text

        # Un trabajador no puede cancelar con actor_role=CONTRACTOR (403); tenant ajeno -> 404.
        assert (
            client.post(
                f"/api/demo/assignments/{ids['W02']}/cancel",
                headers=w1,
                json={"expected_version": 2, "actor_role": "CONTRACTOR", "reason": "No autorizado"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/demo/assignments/{ids['W02']}/cancel",
                headers=foreign,
                json={"expected_version": 2, "actor_role": "CONTRACTOR", "reason": "Tenant ajeno"},
            ).status_code
            == 404
        )

        # Contratista cancela W02, dispara recuperación y W04 confirma reemplazo.
        cancelled = client.post(
            f"/api/demo/assignments/{ids['W02']}/cancel",
            headers=contractor,
            json={
                "expected_version": 2,
                "actor_role": "CONTRACTOR",
                "reason": "Baja operativa",
                "idempotency_key": "can-w02",
            },
        )
        assert cancelled.status_code == 200 and cancelled.json()["state"] == "CANCELADA"

        faena_v = client.get("/api/demo/faenas/A", headers=contractor).json()["version"]
        rec = client.post(
            "/api/demo/faenas/A/recover",
            headers=contractor,
            json={"expected_faena_version": faena_v, "idempotency_key": "rec-a"},
        )
        assert rec.status_code == 200

        w04_view = client.get("/api/demo/workers/W04/assignments", headers=w4).json()
        w04_asg = next(a for a in w04_view["assignments"] if a["id"] == ids["W04"])
        assert w04_asg["state"] == "OFERTA_ENVIADA"

        confirmed = client.post(
            f"/api/demo/assignments/{ids['W04']}/accept",
            headers=w4,
            json={
                "terms_version": 1,
                "expected_version": w04_asg["version"],
                "explicit_acceptance": True,
                "transport_option_id": "TR-A",
                "idempotency_key": "acc-w04-rec",
            },
        )
        assert confirmed.status_code == 200 and confirmed.json()["state"] == "CONFIRMADA"

    conn = connect(db_path)
    try:
        assert smoke_violations(conn) == []
    finally:
        conn.close()


def test_sync_arrivals_aislamiento_multitenant_epoca_y_cancelada(tmp_path: Path) -> None:
    app, db_path, codes = _setup_app(tmp_path, run_id="run-t5-server")
    contractor = {"X-Demo-Access": codes["C01"]}
    foreign = {"X-Demo-Access": "FOREIGN-C"}
    w1 = {"X-Demo-Access": codes["W01"]}

    with TestClient(app) as client:
        # Sin sesión -> 401.
        assert (
            client.post(
                "/api/arrivals/sync",
                json={
                    "events": [
                        {
                            "local_id": "no-auth",
                            "assignment_id": "A-1",
                            "occurred_at_device": iso(BASE),
                            "device_timezone": "America/Santiago",
                            "expected_assignment_version": 1,
                            "demo_run_id": "run-t5-server",
                        }
                    ]
                },
            ).status_code
            == 401
        )

        # Ofertar, confirmar y cancelar W01.
        offer = client.post(
            "/api/assignments/offer",
            headers=contractor,
            json={"faena_id": "A", "worker_id": "W01"},
        ).json()
        acc = client.post(
            f"/api/demo/assignments/{offer['id']}/accept",
            headers=w1,
            json={"terms_version": 1, "expected_version": 1, "explicit_acceptance": True},
        ).json()
        client.post(
            f"/api/demo/assignments/{offer['id']}/cancel",
            headers=contractor,
            json={"expected_version": acc["version"], "actor_role": "CONTRACTOR", "reason": "Cancelada offline"},
        )

        # Llegada sobre asignación cancelada -> CONFLICT y no sobrescribe; época vieja -> CONFLICT con demo_run_id servidor.
        res = client.post(
            "/api/arrivals/sync",
            headers=contractor,
            json={
                "events": [
                    {
                        "local_id": "loc-cancelled",
                        "assignment_id": offer["id"],
                        "occurred_at_device": iso(BASE),
                        "device_timezone": "America/Santiago",
                        "expected_assignment_version": acc["version"],
                        "demo_run_id": "run-t5-server",
                    },
                    {
                        "local_id": "loc-old-epoch",
                        "assignment_id": offer["id"],
                        "occurred_at_device": iso(BASE),
                        "device_timezone": "America/Santiago",
                        "expected_assignment_version": acc["version"],
                        "demo_run_id": "run-anterior",
                    },
                ]
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["demo_run_id"] == "run-t5-server"
        by_id = {item["local_id"]: item for item in body["results"]}
        assert by_id["loc-cancelled"]["status"] == "CONFLICT"
        assert by_id["loc-cancelled"]["current_state"] == "CANCELADA"
        assert by_id["loc-old-epoch"]["status"] == "CONFLICT"

        # Tenant ajeno no filtra estado ni versión de la asignación.
        leak_check = client.post(
            "/api/arrivals/sync",
            headers=foreign,
            json={
                "events": [
                    {
                        "local_id": "loc-foreign",
                        "assignment_id": offer["id"],
                        "occurred_at_device": iso(BASE),
                        "device_timezone": "America/Santiago",
                        "expected_assignment_version": 1,
                        "demo_run_id": "run-t5-server",
                    }
                ]
            },
        )
        assert leak_check.status_code == 200
        item = leak_check.json()["results"][0]
        assert item["status"] == "FAILED"
        assert item["current_state"] is None
        assert item["current_version"] is None

    conn = connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] == 0
        assert conn.execute("SELECT state FROM assignments WHERE id = ?", (offer["id"],)).fetchone()[0] == "CANCELADA"
    finally:
        conn.close()


def test_capacidades_openapi_y_guardas_spa_d13_d23(tmp_path: Path) -> None:
    app, _, codes = _setup_app(tmp_path, with_web_dist=True)
    contractor = {"X-Demo-Access": codes["C01"]}

    with TestClient(app) as client:
        schema = client.get("/openapi.json").json()
        ids = operation_ids(schema)
        assert len(ids) == len(set(ids))

        caps = client.get("/api/demo/capabilities", headers=contractor).json()
        assert caps["capabilities"]["offline_arrivals"]["status"] == "LIVE_UNVERIFIED"
        assert caps["capabilities"]["offline_arrivals"]["mode"] == "sqlite-sync-http"

        assert client.get("/").status_code == 200
        assert client.get("/api/voice/health").status_code == 404
        assert client.get("/static/audio/demo.mp3").status_code == 404
        assert client.get("/api/demo/reset").status_code == 404
        assert client.post("/api/demo/reset").status_code == 404
