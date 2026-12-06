"""Gate independiente de QA para release-ui-qa (E2E HTTP, concurrencia, RBAC, seguridad y persistencia B-135)."""

from __future__ import annotations

import csv
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
import uuid

from fastapi.testclient import TestClient

from yunta.config import Settings
from yunta.contracts.clock import SystemClock
from yunta.demo.reset import reset_demo
from yunta.main import create_app


DEMO_PASSWORDS = {
    "contratista": "DemoContratista2026!",
    "trabajador": "DemoTrabajador2026!",
    "trabajador2": "DemoTrabajador2_2026!",
    "trabajador3": "DemoTrabajador3_2026!",
    "trabajador4": "DemoTrabajador4_2026!",
    "revisor": "DemoRevisor2026!",
}


def _make_settings(db_path: Path, *, seed_if_empty: bool = False) -> Settings:
    return Settings(
        database_path=db_path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=2.0,
        demo_access_code="YUNTA-QA-GATE-SECRET-2026",
        demo_password_contratista=DEMO_PASSWORDS["contratista"],
        demo_password_trabajador=DEMO_PASSWORDS["trabajador"],
        demo_password_trabajador2=DEMO_PASSWORDS["trabajador2"],
        demo_password_trabajador3=DEMO_PASSWORDS["trabajador3"],
        demo_password_trabajador4=DEMO_PASSWORDS["trabajador4"],
        demo_password_revisor=DEMO_PASSWORDS["revisor"],
        session_cookie_secure=False,
        demo_seed_if_empty=seed_if_empty,
    )


def _seed_db(db_path: Path) -> Settings:
    settings = _make_settings(db_path)
    reset_demo(
        db_path,
        SystemClock(),
        demo_mode=True,
        force=True,
        access_code=settings.demo_access_code,
        passwords=DEMO_PASSWORDS,
    )
    return settings


def _login(client: TestClient, username: str) -> None:
    resp = client.post("/api/auth/login", json={"username": username, "password": DEMO_PASSWORDS[username]})
    assert resp.status_code == 200, resp.text


def test_full_e2e_lifecycle_http(tmp_path: Path) -> None:
    """Comprueba el flujo completo: login -> worker -> faena -> F05 -> oferta -> aceptación -> cancelación ->
    recuperación -> llegada offline idempotente -> Proof bilateral -> evaluaciones -> pasaporte + share público ->
    dashboard -> CSV."""
    db_path = tmp_path / "demo.sqlite"
    settings = _seed_db(db_path)
    app = create_app(settings=settings)

    with TestClient(app) as contractor, TestClient(app) as worker3, TestClient(app) as worker4, TestClient(app) as anon:
        _login(contractor, "contratista")
        _login(worker3, "trabajador")   # W03
        _login(worker4, "trabajador4")  # W04

        me = contractor.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["role"] == "CONTRACTOR"

        # 1. Crear trabajador real (POST /api/workers)
        w_resp = contractor.post(
            "/api/workers",
            json={
                "alias": "Trabajador QA11",
                "language": "es",
                "skills": ["cosecha", "poda"],
                "transport_preferences": ["BUS"],
                "opt_in": True,
            },
        )
        assert w_resp.status_code == 201, w_resp.text
        created_worker_id = w_resp.json()["id"]
        assert any(w["id"] == created_worker_id for w in contractor.get("/api/workers").json()["workers"])

        # 2. Crear, publicar y editar faena (cap=1 para validar waitlist + recovery)
        start = datetime.now(UTC) + timedelta(hours=30)
        end = start + timedelta(hours=8)
        f_create = contractor.post(
            "/api/faenas",
            json={
                "title": "Faena QA Cosecha",
                "location_label": "Curicó Norte",
                "start_at": start.isoformat(),
                "end_at": end.isoformat(),
                "timezone": "America/Santiago",
                "capacity": 1,
                "currency": "CLP",
                "declared_pay_minor": 28000,
                "pay_unit": "JORNADA",
                "required_skills": ["PODA"],
            },
        )
        assert f_create.status_code == 201, f_create.text
        faena = f_create.json()
        faena_id = faena["id"]

        pub = contractor.post(f"/api/faenas/{faena_id}/publish", json={"expected_version": faena["version"]})
        assert pub.status_code == 200, pub.text
        pub_version = pub.json()["version"]

        upd = contractor.patch(
            f"/api/faenas/{faena_id}",
            json={"expected_version": pub_version, "title": "Faena QA Cosecha Editada", "declared_pay_minor": 29500},
        )
        assert upd.status_code == 200, upd.text
        assert upd.json()["title"] == "Faena QA Cosecha Editada"

        # 3. Optimización F05 + What-If diagnóstico + simulación + economía F14
        opt = contractor.post("/api/optimization/propose", json={"timeout_seconds": 2.0})
        assert opt.status_code == 200, opt.text
        assert "snapshot_hash" in opt.json()

        diag = contractor.post("/api/scenarios/diagnose")
        assert diag.status_code == 200, diag.text
        scen = contractor.post(
            "/api/scenarios",
            json={
                "interventions": [
                    {
                        "id": "INT-QA-BUS",
                        "kind": "ADD_PICKUP",
                        "extra_capacity": [["BUS1", 2]],
                        "cost_minor": 15000,
                        "assumptions": ["Prueba QA +2 asientos"],
                    }
                ],
                "expected_snapshot_hash": diag.json()["base_snapshot_hash"],
            },
        )
        assert scen.status_code == 201, scen.text
        econ = contractor.post(
            f"/api/scenarios/{scen.json()['scenario_id']}/economics",
            json={
                "currency": "CLP",
                "contribution_per_journey_minor": 25000,
                "incremental_action_cost_minor": 15000,
                "realization_rate_bps": 8000,
                "assumptions_source": "SYNTHETIC",
                "note": "QA F14",
            },
        )
        assert econ.status_code == 200, econ.text

        # 4. Flujo completo sobre Faena A (con opciones de transporte sembradas; cap=3):
        # W01, W02 y W03 confirman (llenan cap=3), W04 pasa a lista de espera EN_ESPERA.
        # Nota QA (DEF-04 para Agente 1): POST /api/faenas no admite aún transport_options, por lo que
        # el snapshot marca UNKNOWN_TRANSPORT en faenas nuevas sin filas en transport_options.
        faena_a = contractor.get("/api/demo/faenas/A").json()
        terms_a = faena_a["terms_version"]
        with TestClient(app) as worker1, TestClient(app) as worker2:
            _login(worker1, "trabajador2")  # W01
            _login(worker2, "trabajador3")  # W02

            for wid, wclient in [("W01", worker1), ("W02", worker2), ("W03", worker3)]:
                o_resp = contractor.post(
                    "/api/assignments/offer",
                    json={"faena_id": "A", "worker_id": wid, "idempotency_key": str(uuid.uuid4())},
                )
                assert o_resp.status_code == 201, o_resp.text
                asg = o_resp.json()
                acc = wclient.post(
                    f"/api/demo/assignments/{asg['id']}/accept",
                    json={
                        "terms_version": terms_a,
                        "expected_version": asg["version"],
                        "explicit_acceptance": True,
                        "opt_in_waitlist": True,
                        "idempotency_key": str(uuid.uuid4()),
                    },
                )
                assert acc.status_code == 200, acc.text
                assert acc.json()["state"] == "CONFIRMADA"
                if wid == "W03":
                    acc3 = acc
                    asg3 = asg

        o4 = contractor.post(
            "/api/assignments/offer",
            json={"faena_id": "A", "worker_id": "W04", "idempotency_key": str(uuid.uuid4())},
        )
        assert o4.status_code == 201, o4.text
        asg4 = o4.json()
        acc4_wait = worker4.post(
            f"/api/demo/assignments/{asg4['id']}/accept",
            json={
                "terms_version": terms_a,
                "expected_version": asg4["version"],
                "explicit_acceptance": True,
                "opt_in_waitlist": True,
                "idempotency_key": str(uuid.uuid4()),
            },
        )
        assert acc4_wait.status_code == 200, acc4_wait.text
        assert acc4_wait.json()["state"] == "EN_ESPERA"

        # 5. Cancelar W03 -> Plan Smart Recovery -> Recuperar -> W04 confirma reemplazo
        can3 = contractor.post(
            f"/api/demo/assignments/{asg3['id']}/cancel",
            json={
                "expected_version": acc3.json()["version"],
                "actor_role": "CONTRACTOR",
                "reason": "Baja operativa QA",
                "idempotency_key": str(uuid.uuid4()),
            },
        )
        assert can3.status_code == 200, can3.text
        assert can3.json()["state"] == "CANCELADA"

        rplan = contractor.get("/api/faenas/A/recovery-plan")
        assert rplan.status_code == 200, rplan.text
        assert len(rplan.json()["vacancies"]) >= 1

        faena_latest = contractor.get("/api/demo/faenas/A").json()
        rec = contractor.post(
            "/api/demo/faenas/A/recover",
            json={"expected_faena_version": faena_latest["version"], "idempotency_key": str(uuid.uuid4())},
        )
        assert rec.status_code == 200, rec.text

        w4_assignments = worker4.get("/api/demo/workers/W04/assignments").json()["assignments"]
        w4_offered = next(a for a in w4_assignments if a["faena_id"] == "A")
        assert w4_offered["state"] == "OFERTA_ENVIADA"

        acc4 = worker4.post(
            f"/api/demo/assignments/{w4_offered['id']}/accept",
            json={
                "terms_version": w4_offered["terms_version"],
                "expected_version": w4_offered["version"],
                "explicit_acceptance": True,
                "opt_in_waitlist": False,
                "idempotency_key": str(uuid.uuid4()),
            },
        )
        assert acc4.status_code == 200, acc4.text
        assert acc4.json()["state"] == "CONFIRMADA"
        active_asg_id = acc4.json()["id"]
        faena_id = "A"

        # 6. Llegada offline idempotente (2 replays -> 1 registro)
        dash_before = contractor.get("/api/demo/dashboard?date=2026-12-06").json()
        local_id = str(uuid.uuid4())
        sync_payload = {
            "events": [
                {
                    "local_id": local_id,
                    "assignment_id": active_asg_id,
                    "occurred_at_device": datetime.now(UTC).isoformat(),
                    "device_timezone": "America/Santiago",
                    "expected_assignment_version": acc4.json()["version"],
                    "demo_run_id": dash_before["demo_run_id"],
                }
            ]
        }
        s1 = contractor.post("/api/arrivals/sync", json=sync_payload)
        s2 = contractor.post("/api/arrivals/sync", json=sync_payload)
        assert s1.status_code == 200 and s1.json()["results"][0]["status"] == "SYNCED"
        assert s2.status_code == 200 and s2.json()["results"][0]["status"] == "SYNCED"
        arrivals = contractor.get("/api/arrivals").json()["arrivals"]
        assert sum(1 for a in arrivals if a["local_id"] == local_id) == 1

        # 7. Yunta Proof bilateral (CHECKIN -> CHECKOUT -> CONTRACTOR_ACK -> WORKER_ACK)
        p_in = contractor.post(
            f"/api/proof/{active_asg_id}/event",
            json={"kind": "CHECKIN", "client_event_id": f"qa-in-{local_id}"},
        )
        assert p_in.status_code == 200, p_in.text
        p_out = contractor.post(
            f"/api/proof/{active_asg_id}/event",
            json={"kind": "CHECKOUT", "client_event_id": f"qa-out-{local_id}"},
        )
        assert p_out.status_code == 200, p_out.text
        sv = p_out.json()["summary_version"]

        p_cack = contractor.post(
            f"/api/proof/{active_asg_id}/event",
            json={"kind": "CONTRACTOR_ACK", "summary_version": sv, "client_event_id": f"qa-cack-{local_id}"},
        )
        assert p_cack.status_code == 200, p_cack.text
        p_wack = worker4.post(
            f"/api/proof/{active_asg_id}/event",
            json={"kind": "WORKER_ACK", "summary_version": sv, "client_event_id": f"qa-wack-{local_id}"},
        )
        assert p_wack.status_code == 200, p_wack.text
        assert p_wack.json()["status"] == "VERIFIED_BILATERAL"

        # 8. Evaluaciones bilaterales con catálogo oficial F10
        q_cat = contractor.get("/api/agents/evaluations/questions").json()
        c_q = q_cat["directions"]["CONTRACTOR_TO_WORKER"][0]["key"]
        w_q = q_cat["directions"]["WORKER_TO_CONTRACTOR"][0]["key"]
        ev_c = contractor.post(
            "/api/evaluations",
            json={"assignment_id": active_asg_id, "direction": "CONTRACTOR_TO_WORKER", "answers": [{"question": c_q, "answer": "SI"}]},
        )
        assert ev_c.status_code == 201, ev_c.text
        ev_w = worker4.post(
            "/api/evaluations",
            json={"assignment_id": active_asg_id, "direction": "WORKER_TO_CONTRACTOR", "answers": [{"question": w_q, "answer": "SI"}]},
        )
        assert ev_w.status_code == 201, ev_w.text

        # 9. Pasaporte laboral de W04: historial verificado, edición, revisiones, oportunidades y share público
        pass_me = worker4.get("/api/passport/me")
        assert pass_me.status_code == 200, pass_me.text
        pass_json = pass_me.json()
        assert pass_json["labor_history"]["indicators"]["bilaterally_verified_shifts"] >= 1

        patch_p = worker4.patch(
            "/api/passport/me/profile",
            json={"expected_profile_version": pass_json["basic_info"]["profile_version"], "zone_label": "Curicó Centro"},
        )
        assert patch_p.status_code == 200, patch_p.text
        assert worker4.get("/api/passport/me/revisions").status_code == 200
        assert worker4.get("/api/passport/me/opportunities").status_code == 200

        share = worker4.post("/api/passport/me/shares", json={"sections": ["basic_info", "labor_history"], "ttl_hours": 24})
        assert share.status_code == 201, share.text
        token = share.json()["token"]
        share_id = share.json()["id"]

        # Consulta pública SIN sesión
        pub_share = anon.get(f"/api/passport/shared/{token}")
        assert pub_share.status_code == 200, pub_share.text
        assert pub_share.json()["read_only"] is True
        assert "labor_history" in pub_share.json()["shared_scope"]

        # Revocar enlace -> 404 inmediato
        assert worker4.delete(f"/api/passport/me/shares/{share_id}").status_code == 200
        assert anon.get(f"/api/passport/shared/{token}").status_code == 404

        # 10. Dashboard + Simulación F15 + Exportación CSV F12
        dash_after = contractor.get("/api/demo/dashboard?date=2026-12-06").json()
        assert dash_after["summary"]["recovered_vacancies_total"] >= 1
        assert contractor.get("/api/dashboard").status_code == 200
        assert contractor.get("/api/simulation/latest").status_code == 200

        csv_resp = contractor.get(f"/api/faenas/{faena_id}/roster.csv")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers["content-type"]
        rows = list(csv.reader(io.StringIO(csv_resp.text)))
        assert any("W04" in row and "ASISTIO" in row for row in rows)


def test_concurrency_last_slot_zero_overbooking(tmp_path: Path) -> None:
    """Dos trabajadores aceptan simultáneamente el único cupo disponible: máximo 1 CONFIRMADA, cero sobrecupo."""
    db_path = tmp_path / "demo.sqlite"
    settings = _seed_db(db_path)
    app = create_app(settings=settings)

    with TestClient(app) as contractor, TestClient(app) as w3, TestClient(app) as w4:
        _login(contractor, "contratista")
        _login(w3, "trabajador")
        _login(w4, "trabajador4")

        start = datetime.now(UTC) + timedelta(hours=40)
        end = start + timedelta(hours=8)
        faena = contractor.post(
            "/api/faenas",
            json={
                "title": "Faena Concurrencia Cap 1",
                "location_label": "Talca",
                "start_at": start.isoformat(),
                "end_at": end.isoformat(),
                "timezone": "America/Santiago",
                "capacity": 1,
                "currency": "CLP",
                "declared_pay_minor": 30000,
                "pay_unit": "JORNADA",
                "required_skills": ["PODA"],
            },
        ).json()
        pub_c = contractor.post(f"/api/faenas/{faena['id']}/publish", json={"expected_version": faena["version"]}).json()
        c_terms_v = pub_c["terms_version"]

        a3 = contractor.post(
            "/api/assignments/offer",
            json={"faena_id": faena["id"], "worker_id": "W03", "idempotency_key": str(uuid.uuid4())},
        ).json()
        a4 = contractor.post(
            "/api/assignments/offer",
            json={"faena_id": faena["id"], "worker_id": "W04", "idempotency_key": str(uuid.uuid4())},
        ).json()

        def do_accept(client: TestClient, asg: dict) -> dict:
            r = client.post(
                f"/api/demo/assignments/{asg['id']}/accept",
                json={
                    "terms_version": c_terms_v,
                    "expected_version": asg["version"],
                    "explicit_acceptance": True,
                    "opt_in_waitlist": True,
                    "idempotency_key": str(uuid.uuid4()),
                },
            )
            return {"status": r.status_code, "body": r.json()}

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(do_accept, w3, a3)
            f2 = pool.submit(do_accept, w4, a4)
            r1, r2 = f1.result(), f2.result()

        states = sorted([r1["body"].get("state", ""), r2["body"].get("state", "")])
        assert states.count("CONFIRMADA") == 1, (r1, r2)
        detail = contractor.get(f"/api/demo/faenas/{faena['id']}").json()
        assert detail["confirmed_count"] == 1


def test_rbac_permissions_csrf_ratelimit_and_csv_injection(tmp_path: Path) -> None:
    """Verifica permisos por rol, CSRF Origin guard, rate-limit 429 y sanitización de fórmulas CSV."""
    db_path = tmp_path / "demo.sqlite"
    settings = _seed_db(db_path)
    app = create_app(settings=settings)

    with TestClient(app) as contractor, TestClient(app) as worker, TestClient(app) as anon:
        # Anónimo bloqueado en rutas privadas
        assert anon.get("/api/demo/dashboard").status_code == 401
        assert anon.get("/api/passport/shared/nonexistent-token-xyz").status_code == 404

        # Rate-limit login (5 fallos -> 429 en cuenta revisor para no bloquear contratista)
        for _ in range(5):
            r = anon.post("/api/auth/login", json={"username": "revisor", "password": "wrong-password"})
            assert r.status_code == 401
        r_blocked = anon.post("/api/auth/login", json={"username": "revisor", "password": "wrong-password"})
        assert r_blocked.status_code == 429
        assert "retry-after" in {k.lower() for k in r_blocked.headers}

        _login(worker, "trabajador")
        _login(contractor, "contratista")

        # Worker no puede acceder a dashboard, crear faena, optimizar ni descargar CSV
        assert worker.get("/api/demo/dashboard").status_code == 403
        assert worker.post("/api/optimization/propose", json={"timeout_seconds": 1.0}).status_code == 403
        assert worker.get("/api/faenas/FAENA-A/roster.csv").status_code == 403
        assert worker.get("/api/demo/workers/W04/assignments").status_code == 403

        # CSRF Origin mismatch bloqueado en mutaciones
        csrf_resp = contractor.post(
            "/api/workers",
            headers={"Origin": "https://evil.example.com"},
            json={"alias": "CSRF Test", "language": "es", "skills": [], "transport_preferences": [], "opt_in": True},
        )
        assert csrf_resp.status_code == 403

        # CSV formula injection sanitizada con comilla simple inicial
        start = datetime.now(UTC) + timedelta(hours=50)
        end = start + timedelta(hours=8)
        f_inj = contractor.post(
            "/api/faenas",
            json={
                "title": "=CMD|' /C calc'!A0",
                "location_label": "Molina",
                "start_at": start.isoformat(),
                "end_at": end.isoformat(),
                "timezone": "America/Santiago",
                "capacity": 1,
                "currency": "CLP",
                "declared_pay_minor": 20000,
                "pay_unit": "JORNADA",
                "required_skills": ["PODA"],
            },
        )
        assert f_inj.status_code == 201
        fid = f_inj.json()["id"]
        contractor.post(f"/api/faenas/{fid}/publish", json={"expected_version": f_inj.json()["version"]})
        contractor.post(
            "/api/assignments/offer",
            json={"faena_id": fid, "worker_id": "W03", "idempotency_key": str(uuid.uuid4())},
        )
        csv_text = contractor.get(f"/api/faenas/{fid}/roster.csv").text
        assert "'=CMD" in csv_text


def test_sqlite_restart_and_persistence_b135(tmp_path: Path) -> None:
    """Verifica B-135 localmente: reinicio conserva primer_arranque, incrementa arranques, mantiene migraciones y datos."""
    db_path = tmp_path / "data" / "demo.sqlite"
    settings = _make_settings(db_path, seed_if_empty=True)

    # Arranque 1: siembra base vacía y crea un trabajador persistido
    app1 = create_app(settings=settings)
    with TestClient(app1) as c1:
        salud1 = c1.get("/api/salud").json()
        ready1 = c1.get("/api/ready").json()
        assert salud1["estado"] == "ok"
        assert salud1["base"]["arranques"] == 1
        assert salud1["siembra_demo"] == "SEMBRADA"
        assert ready1["estado"] == "ready"
        assert ready1["migraciones"]["ultima"] == 10
        first_boot = salud1["base"]["primer_arranque"]

        _login(c1, "contratista")
        created = c1.post(
            "/api/workers",
            json={
                "alias": "Trabajador Persistencia B135",
                "language": "es",
                "skills": ["cosecha"],
                "transport_preferences": ["BUS"],
                "opt_in": True,
            },
        )
        assert created.status_code == 201
        persisted_worker_id = created.json()["id"]

    # Arranque 2 (simula redespliegue con volumen /data persistente)
    app2 = create_app(settings=settings)
    with TestClient(app2) as c2:
        salud2 = c2.get("/api/salud").json()
        assert salud2["base"]["arranques"] == 2
        assert salud2["base"]["primer_arranque"] == first_boot
        assert salud2["siembra_demo"] == "BASE_CON_DATOS"
        assert salud2["migraciones"]["ultima"] == 10

        _login(c2, "contratista")
        workers = c2.get("/api/workers").json()["workers"]
        assert any(w["id"] == persisted_worker_id for w in workers)
