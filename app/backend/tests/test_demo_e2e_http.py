"""Pruebas E2E HTTP de T4 (mutaciones alineadas y recuperación) y T5 (llegadas offline)."""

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


def _setup_app(tmp_path: Path, run_id: str = "run-e2e-http"):
    path = tmp_path / "demo.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    clock = FrozenClock(BASE)
    seed_demo(conn, clock, run_id=run_id, access_code=SECRET)
    # Segundo tenant aislado para comprobar 404 en mutaciones cruzadas.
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

    settings = Settings(
        database_path=path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://example.invalid/",
        egress_timeout_s=1.0,
        demo_access_code=SECRET,
        demo_seed_if_empty=False,
    )
    app = create_app(settings=settings)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, path, access_codes(SECRET)


def test_t4_flujo_completo_mutaciones_cancelacion_contratista_y_recuperacion(tmp_path: Path) -> None:
    app, db_path, codes = _setup_app(tmp_path)
    contractor = {"X-Demo-Access": codes["C01"]}
    foreign = {"X-Demo-Access": "FOREIGN-C"}
    worker_headers = {wid: {"X-Demo-Access": codes[wid]} for wid in ("W01", "W02", "W03", "W04")}

    with TestClient(app) as client:
        # 1. Ofertar a W01..W04 en Faena A (capacidad 3).
        assignment_ids: dict[str, str] = {}
        for wid in ("W01", "W02", "W03", "W04"):
            res = client.post(
                "/api/assignments/offer",
                headers=contractor,
                json={"faena_id": "A", "worker_id": wid, "idempotency_key": f"offer-{wid}"},
            )
            assert res.status_code == 201, res.text
            assignment_ids[wid] = res.json()["id"]

        # C12: rechazar campos de actor inyectados en accept y cancel.
        bad_accept = client.post(
            f"/api/assignments/{assignment_ids['W01']}/accept",
            headers=worker_headers["W01"],
            json={"terms_version": 1, "worker_id": "W02"},
        )
        assert bad_accept.status_code == 422

        # Conflicto 409 por expected_version desactualizada.
        stale_accept = client.post(
            f"/api/assignments/{assignment_ids['W01']}/accept",
            headers=worker_headers["W01"],
            json={
                "terms_version": 1,
                "expected_version": 99,
                "explicit_acceptance": True,
                "idempotency_key": "stale-accept",
            },
        )
        assert stale_accept.status_code == 409

        # W01..W03 confirman con transporte TR-A; W01 prueba replay idempotente.
        for wid in ("W01", "W02", "W03"):
            payload = {
                "terms_version": 1,
                "expected_version": 1,
                "explicit_acceptance": True,
                "opt_in_waitlist": True,
                "transport_option_id": "TR-A",
                "idempotency_key": f"accept-{wid}",
            }
            first = client.post(
                f"/api/assignments/{assignment_ids[wid]}/accept",
                headers=worker_headers[wid],
                json=payload,
            )
            assert first.status_code == 200, first.text
            assert first.json()["state"] == "CONFIRMADA"
            assert first.json()["transport_option_id"] == "TR-A"
            assert first.json()["receipt"]["id"]

            replay = client.post(
                f"/api/assignments/{assignment_ids[wid]}/accept",
                headers=worker_headers[wid],
                json=payload,
            )
            assert replay.status_code == 200
            assert replay.json()["receipt"]["id"] == first.json()["receipt"]["id"]

        # W04 intenta aceptar sin cupo con opt_in_waitlist=True -> EN_ESPERA.
        waiting = client.post(
            f"/api/assignments/{assignment_ids['W04']}/accept",
            headers=worker_headers["W04"],
            json={
                "terms_version": 1,
                "expected_version": 1,
                "explicit_acceptance": True,
                "opt_in_waitlist": True,
                "idempotency_key": "accept-W04-wait",
            },
        )
        assert waiting.status_code == 200, waiting.text
        assert waiting.json()["state"] == "EN_ESPERA"

        # 2. Validaciones estrictas de cancelación por contratista y trabajador.
        bad_actor_field = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=contractor,
            json={"reason": "Baja operativa", "actor_role": "CONTRACTOR", "explicit_confirmation": True},
        )
        assert bad_actor_field.status_code == 422

        missing_reason = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=contractor,
            json={"reason": "", "explicit_confirmation": True},
        )
        assert missing_reason.status_code == 422

        missing_confirm = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=contractor,
            json={"reason": "Reasignación de cuadrilla"},
        )
        assert missing_confirm.status_code == 422

        foreign_cancel = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=foreign,
            json={"reason": "Intento externo", "explicit_confirmation": True},
        )
        assert foreign_cancel.status_code == 404

        other_worker_cancel = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=worker_headers["W01"],
            json={"reason": "Ajeno", "explicit_confirmation": "SI CANCELO"},
        )
        assert other_worker_cancel.status_code == 403

        worker_without_phrase = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=worker_headers["W02"],
            json={"reason": "No puedo asistir"},
        )
        assert worker_without_phrase.status_code == 422

        # Contratista cancela W02 con motivo, confirmación explícita y versión esperada.
        cancel_payload = {
            "expected_version": 2,
            "reason": "Baja operativa informada",
            "explicit_confirmation": True,
            "idempotency_key": "cancel-W02",
        }
        cancelled = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=contractor,
            json=cancel_payload,
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["state"] == "CANCELADA"
        assert cancelled.json()["vacancy_id"]

        # Replay idempotente de cancelación devuelve el mismo resultado.
        cancel_replay = client.post(
            f"/api/assignments/{assignment_ids['W02']}/cancel",
            headers=contractor,
            json=cancel_payload,
        )
        assert cancel_replay.status_code == 200
        assert cancel_replay.json()["vacancy_id"] == cancelled.json()["vacancy_id"]

        # 3. Recuperación de vacante vía HTTP.
        assert (
            client.post(
                "/api/faenas/A/recover",
                headers=worker_headers["W01"],
                json={"expected_faena_version": 2, "idempotency_key": "rec-forbidden"},
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/faenas/A/recover",
                headers=contractor,
                json={"expected_faena_version": 99, "idempotency_key": "rec-stale"},
            ).status_code
            == 409
        )

        rec_payload = {"expected_faena_version": 2, "idempotency_key": "rec-A-1"}
        recovered = client.post("/api/faenas/A/recover", headers=contractor, json=rec_payload)
        assert recovered.status_code == 200, recovered.text
        rec_body = recovered.json()
        assert rec_body["id"] == "A"
        assert rec_body["recovery_results"][0]["state"] == "OFFERED"
        assert rec_body["recovery_results"][0]["worker_id"] == "W04"
        # No autoconfirma: sigue con 2 confirmados hasta que W04 acepte explícitamente.
        assert rec_body["confirmed_count"] == 2

        # Replay idempotente de recover y conflicto si cambia payload con la misma clave.
        rec_replay = client.post("/api/faenas/A/recover", headers=contractor, json=rec_payload)
        assert rec_replay.status_code == 200
        assert (
            rec_replay.json()["recovery_results"][0]["offer_id"]
            == rec_body["recovery_results"][0]["offer_id"]
        )
        rec_conflict = client.post(
            "/api/faenas/A/recover",
            headers=contractor,
            json={"expected_faena_version": 3, "idempotency_key": "rec-A-1"},
        )
        assert rec_conflict.status_code == 409

        # W04 acepta la oferta de recuperación -> vacante FILLED, 3 confirmados.
        w04_state = client.get(f"/api/assignments/{assignment_ids['W04']}", headers=worker_headers["W04"]).json()
        assert w04_state["state"] == "OFERTA_ENVIADA"
        confirmed_w04 = client.post(
            f"/api/assignments/{assignment_ids['W04']}/accept",
            headers=worker_headers["W04"],
            json={
                "terms_version": 1,
                "expected_version": w04_state["version"],
                "explicit_acceptance": True,
                "transport_option_id": "TR-A",
                "idempotency_key": "accept-W04-recovery",
            },
        )
        assert confirmed_w04.status_code == 200, confirmed_w04.text
        assert confirmed_w04.json()["state"] == "CONFIRMADA"

        # Dashboard coincide con SQLite y sin violaciones de invariantes.
        dash = client.get("/api/demo/dashboard", headers=contractor).json()
        faena_a = next(f for f in dash["faenas"] if f["id"] == "A")
        assert faena_a["confirmed_count"] == 3
        assert faena_a["recovered_vacancies_count"] == 1
        assert faena_a["cancellations_count"] == 1

    conn = connect(db_path)
    try:
        assert smoke_violations(conn) == []
    finally:
        conn.close()


def test_t4_worker_cancel_decline_y_join_waitlist(tmp_path: Path) -> None:
    app, _, codes = _setup_app(tmp_path)
    contractor = {"X-Demo-Access": codes["C01"]}
    w5 = {"X-Demo-Access": codes["W05"]}
    w6 = {"X-Demo-Access": codes["W06"]}
    w7 = {"X-Demo-Access": codes["W07"]}

    with TestClient(app) as client:
        a5 = client.post("/api/assignments/offer", headers=contractor, json={"faena_id": "B", "worker_id": "W05"}).json()
        a6 = client.post("/api/assignments/offer", headers=contractor, json={"faena_id": "B", "worker_id": "W06"}).json()
        a7 = client.post("/api/assignments/offer", headers=contractor, json={"faena_id": "B", "worker_id": "W07"}).json()

        # W05 rechaza con expected_version e idempotencia.
        dec_payload = {"expected_version": 1, "reason": "No disponible", "idempotency_key": "dec-5"}
        dec = client.post(f"/api/assignments/{a5['id']}/decline", headers=w5, json=dec_payload)
        assert dec.status_code == 200
        assert dec.json()["state"] == "RECHAZADA"
        assert client.post(f"/api/assignments/{a5['id']}/decline", headers=w5, json=dec_payload).status_code == 200

        # W06 acepta y luego cancela como trabajador con frase explícita D4 "SI CANCELO".
        acc6 = client.post(
            f"/api/assignments/{a6['id']}/accept",
            headers=w6,
            json={"terms_version": 1, "expected_version": 1, "explicit_acceptance": True},
        )
        assert acc6.status_code == 200
        cancel6 = client.post(
            f"/api/assignments/{a6['id']}/cancel",
            headers=w6,
            json={
                "expected_version": acc6.json()["version"],
                "reason": "Imprevisto familiar",
                "explicit_confirmation": "SI CANCELO",
                "idempotency_key": "w6-cancel",
            },
        )
        assert cancel6.status_code == 200
        assert cancel6.json()["state"] == "CANCELADA"

        # W07 ingresa explícitamente a lista de espera vía /waitlist.
        wl = client.post(
            f"/api/assignments/{a7['id']}/waitlist",
            headers=w7,
            json={"expected_version": 1, "idempotency_key": "wl-7"},
        )
        assert wl.status_code == 200, wl.text
        assert wl.json()["state"] == "EN_ESPERA"


def test_t5_arrivals_sync_lote_idempotencia_y_conflictos(tmp_path: Path) -> None:
    app, db_path, codes = _setup_app(tmp_path, run_id="run-t5")
    contractor = {"X-Demo-Access": codes["C01"]}
    w1 = {"X-Demo-Access": codes["W01"]}
    w2 = {"X-Demo-Access": codes["W02"]}

    with TestClient(app) as client:
        # Sin sesión -> 401.
        assert (
            client.post(
                "/api/arrivals/sync",
                json={
                    "events": [
                        {
                            "local_id": "L-NOAUTH",
                            "assignment_id": "A-1",
                            "client_occurred_at": iso(BASE),
                            "demo_run_id": "run-t5",
                        }
                    ]
                },
            ).status_code
            == 401
        )

        # Preparar W01 confirmada y W02 confirmada -> luego cancelada.
        a1 = client.post("/api/assignments/offer", headers=contractor, json={"faena_id": "A", "worker_id": "W01"}).json()
        a2 = client.post("/api/assignments/offer", headers=contractor, json={"faena_id": "A", "worker_id": "W02"}).json()
        acc1 = client.post(
            f"/api/assignments/{a1['id']}/accept",
            headers=w1,
            json={"terms_version": 1, "expected_version": 1, "explicit_acceptance": True},
        ).json()
        acc2 = client.post(
            f"/api/assignments/{a2['id']}/accept",
            headers=w2,
            json={"terms_version": 1, "expected_version": 1, "explicit_acceptance": True},
        ).json()
        client.post(
            f"/api/assignments/{a2['id']}/cancel",
            headers=contractor,
            json={"expected_version": acc2["version"], "reason": "Cancelada offline", "explicit_confirmation": True},
        )

        # Lote mixto: válida (W01), cancelada (W02 -> CONFLICT), época vieja (CONFLICT), inexistente (FAILED).
        batch = client.post(
            "/api/arrivals/sync",
            headers=contractor,
            json={
                "events": [
                    {
                        "local_id": "LOCAL-W01-1",
                        "assignment_id": a1["id"],
                        "client_occurred_at": iso(BASE + timedelta(minutes=5)),
                        "demo_run_id": "run-t5",
                        "expected_assignment_version": acc1["version"],
                    },
                    {
                        "local_id": "LOCAL-W02-CANCELLED",
                        "assignment_id": a2["id"],
                        "client_occurred_at": iso(BASE + timedelta(minutes=6)),
                        "demo_run_id": "run-t5",
                    },
                    {
                        "local_id": "LOCAL-OLD-EPOCH",
                        "assignment_id": a1["id"],
                        "client_occurred_at": iso(BASE + timedelta(minutes=7)),
                        "demo_run_id": "run-anterior",
                    },
                    {
                        "local_id": "LOCAL-MISSING",
                        "assignment_id": "A-INEXISTENTE",
                        "client_occurred_at": iso(BASE + timedelta(minutes=8)),
                        "demo_run_id": "run-t5",
                    },
                ]
            },
        )
        assert batch.status_code == 200, batch.text
        by_local = {item["local_id"]: item for item in batch.json()["results"]}
        assert by_local["LOCAL-W01-1"]["status"] == "SYNCED"
        assert by_local["LOCAL-W01-1"]["current_state"] == "ASISTIO"
        assert by_local["LOCAL-W01-1"]["server_recorded_at"] is not None

        assert by_local["LOCAL-W02-CANCELLED"]["status"] == "CONFLICT"
        assert by_local["LOCAL-W02-CANCELLED"]["current_state"] == "CANCELADA"

        assert by_local["LOCAL-OLD-EPOCH"]["status"] == "CONFLICT"
        assert by_local["LOCAL-MISSING"]["status"] == "FAILED"

        # Replay idempotente mismo local_id -> SYNCED; nuevo local_id para W01 -> CONFLICT.
        replay = client.post(
            "/api/arrivals/sync",
            headers=contractor,
            json={
                "events": [
                    {
                        "local_id": "LOCAL-W01-1",
                        "assignment_id": a1["id"],
                        "client_occurred_at": iso(BASE + timedelta(minutes=5)),
                        "demo_run_id": "run-t5",
                    },
                    {
                        "local_id": "LOCAL-W01-DUPLICATE",
                        "assignment_id": a1["id"],
                        "client_occurred_at": iso(BASE + timedelta(minutes=9)),
                        "demo_run_id": "run-t5",
                    },
                ]
            },
        )
        assert replay.status_code == 200
        replay_by_local = {item["local_id"]: item for item in replay.json()["results"]}
        assert replay_by_local["LOCAL-W01-1"]["status"] == "SYNCED"
        assert replay_by_local["LOCAL-W01-DUPLICATE"]["status"] == "CONFLICT"

        # Dashboard refleja 1 llegada sincronizada y W02 sigue CANCELADA.
        dash = client.get("/api/demo/dashboard", headers=contractor).json()
        assert dash["summary"]["arrivals_synced_total"] == 1

    conn = connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] == 1
        assert conn.execute("SELECT state FROM assignments WHERE id = ?", (a2["id"],)).fetchone()[0] == "CANCELADA"
    finally:
        conn.close()


def test_openapi_capacidades_y_guardas_d13_d23(tmp_path: Path) -> None:
    app, _, codes = _setup_app(tmp_path)
    contractor = {"X-Demo-Access": codes["C01"]}

    with TestClient(app) as client:
        schema = client.get("/openapi.json").json()
        ids = operation_ids(schema)
        assert len(ids) == len(set(ids))
        assert {"join_waitlist", "recover_faena", "sync_arrivals"} <= set(ids)

        caps = client.get("/api/demo/capabilities", headers=contractor).json()
        assert caps["capabilities"]["offline_arrivals"]["status"] == "LIVE_UNVERIFIED"
        assert caps["capabilities"]["offline_arrivals"]["mode"] == "sqlite-sync-http"

        assert client.get("/api/voice/health").status_code == 404
        assert client.get("/static/audio/demo.mp3").status_code == 404
        assert client.post("/api/demo/reset").status_code == 404
