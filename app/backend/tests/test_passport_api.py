"""Pasaporte Laboral: edición versionada, enlaces compartidos, autorización del contratista e integración con el optimizador."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from passport_llm_helpers import C_HEAD, W1, W2, build_app, db
from yunta.contracts.clock import iso
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services import passport_edit, passport_share


@pytest.fixture
def env(tmp_path, monkeypatch):
    app, db_path, clock = build_app(tmp_path, monkeypatch)
    with TestClient(app) as client:
        yield client, db_path, clock


def _version(client, headers=W1) -> int:
    return client.get("/api/passport/me", headers=headers).json()["basic_info"]["profile_version"]


# -- lectura y autorización ---------------------------------------------------------------------------


def test_passport_has_all_sections_and_worker_sees_confidential_parts(env):
    client, _, _ = env
    body = client.get("/api/passport/me", headers=W1).json()
    for section in ("basic_info", "competencies", "experience", "availability", "preferences", "labor_history",
                    "attendance", "trust", "shares", "evaluations", "disclaimer"):
        assert section in body
    assert body["basic_info"]["worker_id"] == "W01"
    # no se inventa historial: sin asignaciones no hay jornadas verificadas ni asistencia registrada
    assert body["labor_history"]["items"] == []
    assert body["labor_history"]["verified_shifts"] == []
    assert body["experience"][0]["backing_status"] == "DECLARED"
    assert body["experience"][0]["backed_by_yunta"]["shifts"] == 0


def test_worker_cannot_read_or_edit_another_workers_passport(env):
    client, _, _ = env
    assert client.get("/api/passport/me", headers=W1, params={"worker_id": "W02"}).status_code == 403
    assert client.get("/api/passport/me/revisions", headers=W1, params={"worker_id": "W02"}).status_code == 403
    # el cuerpo no admite elegir al dueño: campo desconocido -> 422 (extra=forbid)
    r = client.patch("/api/passport/me/profile", headers=W1, json={"expected_profile_version": 1, "worker_id": "W02"})
    assert r.status_code == 422


def test_contractor_cannot_use_worker_routes_and_requires_auth(env):
    client, _, _ = env
    assert client.get("/api/passport/me", headers=C_HEAD, params={"worker_id": "W01"}).status_code == 403
    assert client.patch("/api/passport/me/profile", headers=C_HEAD, json={"expected_profile_version": 1}).status_code == 403
    assert client.post("/api/passport/me/shares", headers=C_HEAD, json={}).status_code == 403
    assert client.get("/api/passport/me").status_code == 401


def test_contractor_view_is_authorized_redacted_and_requires_consent(env):
    client, db_path, clock = env
    ok = client.get("/api/contractors/workers/W01/passport", headers=C_HEAD)
    assert ok.status_code == 200
    body = ok.json()
    assert "evaluations" not in body and "shares" not in body
    assert "zone_label" in body["basic_info"] and "opt_in" not in body["basic_info"]
    # W09 no dio consentimiento de contacto ni tiene historial con este contratista
    denied = client.get("/api/contractors/workers/W09/passport", headers=C_HEAD)
    assert denied.status_code == 403
    assert denied.json()["error"]["details"]["reason_code"] == "WORKER_NOT_AUTHORIZED"
    # un trabajador no usa la vía del contratista
    assert client.get("/api/contractors/workers/W01/passport", headers=W1).status_code == 403
    # un id inexistente no revela nada distinto de "no encontrado"
    assert client.get("/api/contractors/workers/NOPE/passport", headers=C_HEAD).status_code == 404


def test_revoking_consent_removes_contractor_access(env):
    client, _, _ = env
    assert client.get("/api/contractors/workers/W02/passport", headers=C_HEAD).status_code == 200
    version = _version(client, W2)
    assert client.patch(
        "/api/passport/me/profile", headers=W2, json={"expected_profile_version": version, "opt_in": False}
    ).status_code == 200
    assert client.get("/api/contractors/workers/W02/passport", headers=C_HEAD).status_code == 403


# -- edición versionada y trazable ---------------------------------------------------------------------


def test_profile_patch_bumps_version_once_records_revision_and_guards_stale_writes(env):
    client, _, _ = env
    v1 = _version(client)
    r = client.patch(
        "/api/passport/me/profile", headers=W1,
        json={"expected_profile_version": v1, "zone_label": "Zona Norte", "max_travel_minutes": 45,
              "min_pay_minor": 3000000, "min_pay_unit": "JORNADA", "transport_preferences": ["BUS", "bus"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["basic_info"]["profile_version"] == v1 + 1
    assert body["basic_info"]["zone_label"] == "Zona Norte"
    assert body["preferences"]["max_travel_minutes"] == 45
    assert body["preferences"]["transport_preferences"] == ["BUS"]  # normaliza y deduplica
    revisions = client.get("/api/passport/me/revisions", headers=W1).json()["revisions"]
    assert len(revisions) == 1
    assert revisions[0]["profile_version"] == v1 + 1 and revisions[0]["source"] == "MANUAL"
    assert revisions[0]["actor_id"] == "W01"
    assert revisions[0]["changes"]["profile"]["zone_label"]["to"] == "Zona Norte"
    # escritura sobre versión vieja -> conflicto y nada cambia
    stale = client.patch("/api/passport/me/profile", headers=W1, json={"expected_profile_version": v1, "alias": "Otro"})
    assert stale.status_code == 409
    assert _version(client) == v1 + 1
    # reintentar la misma edición no vuelve a versionar (idempotente)
    same = client.patch(
        "/api/passport/me/profile", headers=W1, json={"expected_profile_version": v1 + 1, "zone_label": "Zona Norte"}
    )
    assert same.status_code == 200 and _version(client) == v1 + 1
    assert len(client.get("/api/passport/me/revisions", headers=W1).json()["revisions"]) == 1


def test_explicit_null_clears_nullable_fields_but_omission_does_not(env):
    client, _, _ = env
    v = _version(client)
    client.patch("/api/passport/me/profile", headers=W1,
                 json={"expected_profile_version": v, "min_pay_minor": 2000000, "min_pay_unit": "JORNADA"})
    v = _version(client)
    client.patch("/api/passport/me/profile", headers=W1, json={"expected_profile_version": v, "zone_label": "X"})
    assert client.get("/api/passport/me", headers=W1).json()["preferences"]["min_pay_minor"] == 2000000
    v = _version(client)
    r = client.patch("/api/passport/me/profile", headers=W1, json={"expected_profile_version": v, "min_pay_minor": None})
    assert r.status_code == 200 and r.json()["preferences"]["min_pay_minor"] is None
    non_nullable = client.patch("/api/passport/me/profile", headers=W1,
                                json={"expected_profile_version": _version(client), "alias": None})
    assert non_nullable.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"alias": "x"},
        {"max_travel_minutes": 1},
        {"min_pay_minor": -5},
        {"language": "klingon"},
        {"transport_preferences": ["BUS"] * 100},
    ],
)
def test_profile_validation_rejects_bad_values(env, payload):
    client, _, _ = env
    r = client.patch("/api/passport/me/profile", headers=W1,
                     json={"expected_profile_version": _version(client), **payload})
    assert r.status_code in {400, 422}
    assert _version(client) == 1


def test_competency_crud_is_idempotent_syncs_cache_and_preserves_legacy_skills(env):
    client, db_path, _ = env
    first = client.post("/api/passport/me/competencies", headers=W1,
                        json={"activity_code": "riego", "seasons_declared": 1})
    assert first.status_code == 201
    codes = {c["activity_code"] for c in first.json()["competencies"]}
    assert codes == {"poda", "riego"}  # la habilidad heredada (PODA) se conserva como competencia
    version = first.json()["basic_info"]["profile_version"]
    again = client.post("/api/passport/me/competencies", headers=W1,
                        json={"activity_code": "riego", "seasons_declared": 1})
    assert again.json()["basic_info"]["profile_version"] == version  # sin duplicar ni versionar
    assert len([c for c in again.json()["competencies"] if c["activity_code"] == "riego"]) == 1
    conn = db(db_path)
    try:
        cache = set(json.loads(conn.execute("SELECT skills_declared FROM workers WHERE id='W01'").fetchone()[0]))
        assert {c.upper() for c in cache} == {"PODA", "RIEGO"}
    finally:
        conn.close()
    cid = next(c["id"] for c in first.json()["competencies"] if c["activity_code"] == "riego")
    deleted = client.delete(f"/api/passport/me/competencies/{cid}", headers=W1)
    assert deleted.status_code == 200
    assert {c["activity_code"] for c in deleted.json()["competencies"]} == {"poda"}
    conn = db(db_path)
    try:
        assert {c.upper() for c in json.loads(conn.execute("SELECT skills_declared FROM workers WHERE id='W01'").fetchone()[0])} == {"PODA"}
    finally:
        conn.close()
    assert client.delete(f"/api/passport/me/competencies/{cid}", headers=W1).status_code == 404


def test_competency_of_other_worker_is_not_reachable(env):
    client, _, _ = env
    other = client.get("/api/passport/me", headers=W2).json()["competencies"][0]["id"]
    assert client.patch(f"/api/passport/me/competencies/{other}", headers=W1,
                        json={"activity_code": "poda", "tasks_description": "ajeno"}).status_code == 404
    assert client.delete(f"/api/passport/me/competencies/{other}", headers=W1).status_code == 404


def test_declared_competency_cannot_be_self_promoted_to_document_backed(env):
    client, db_path, clock = env
    comp = client.get("/api/passport/me", headers=W1).json()["competencies"][0]
    conn = db(db_path)
    try:
        with pytest.raises(Exception) as err:
            passport_edit.review_competency(
                conn, clock, tenant_id="T01", worker_id="W01", competency_id=comp["id"],
                decision="DOCUMENT_BACKED", reason="revisión", reviewer_id="REV1",
            )
        assert "EVIDENCE_REQUIRED" in str(getattr(err.value, "details", err.value))
        # con evidencia revisada vinculada, la persona revisora sí puede respaldarla
        conn.execute(
            "INSERT INTO evidence_records (id, tenant_id, subject_type, subject_id, kind, status, source_json, purpose, "
            "summary, reviewed_at, created_at) VALUES ('EV1', 'T01', 'WORKER', 'W01', 'DOCUMENT_REVIEW', "
            "'EVIDENCIA_REVISADA', ?, 'poda', 'Certificado sintético', ?, ?)",
            (json.dumps({"id": "SRC1", "provider": "Revisión Yunta (sintética)", "title": "Certificado sintético",
                         "reference": "doc://sintetico/1", "provenance": "SYNTHETIC",
                         "retrieved_at": iso(clock.now())}), iso(clock.now()), iso(clock.now())),
        )
    finally:
        conn.close()
    linked = client.post(f"/api/passport/me/competencies/{comp['id']}/evidence", headers=W1, json={"evidence_id": "EV1"})
    assert linked.status_code == 201
    assert linked.json()["competencies"][0]["evidence_ids"] == ["EV1"]
    conn = db(db_path)
    try:
        passport_edit.review_competency(
            conn, clock, tenant_id="T01", worker_id="W01", competency_id=comp["id"],
            decision="DOCUMENT_BACKED", reason="certificado revisado", reviewer_id="REV1",
        )
    finally:
        conn.close()
    after = client.get("/api/passport/me", headers=W1).json()
    assert after["competencies"][0]["backing_status"] == "DOCUMENT_BACKED"
    revisions = client.get("/api/passport/me/revisions", headers=W1).json()["revisions"]
    assert revisions[0]["source"] == "REVIEW" and revisions[0]["actor_id"] == "REV1"
    # evidencia de otro trabajador o inexistente no se puede vincular
    assert client.post(f"/api/passport/me/competencies/{comp['id']}/evidence", headers=W2,
                       json={"evidence_id": "EV1"}).status_code == 404
    assert client.post(f"/api/passport/me/competencies/{comp['id']}/evidence", headers=W1,
                       json={"evidence_id": "NOPE"}).status_code == 404
    unlinked = client.delete(f"/api/passport/me/competencies/{comp['id']}/evidence/EV1", headers=W1)
    assert unlinked.json()["competencies"][0]["backing_status"] == "DECLARED"


def test_revisions_are_append_only(env):
    client, db_path, _ = env
    client.post("/api/passport/me/competencies", headers=W1, json={"activity_code": "riego"})
    conn = db(db_path)
    try:
        with pytest.raises(Exception):
            conn.execute("UPDATE passport_revisions SET reason = 'x'")
        with pytest.raises(Exception):
            conn.execute("DELETE FROM passport_revisions")
    finally:
        conn.close()


# -- disponibilidad -----------------------------------------------------------------------------------


def test_availability_rules_validate_dedupe_and_feed_the_optimizer_snapshot(env):
    client, db_path, clock = env
    start = clock.now() + timedelta(days=1)
    exact = {"rule_kind": "EXACT", "start_at": iso(start), "end_at": iso(start + timedelta(hours=6))}
    r = client.post("/api/passport/me/availability", headers=W1, json=exact)
    assert r.status_code == 201
    assert len(r.json()["availability"]["rules"]) >= 1
    v = r.json()["basic_info"]["profile_version"]
    dup = client.post("/api/passport/me/availability", headers=W1, json=exact)
    assert dup.json()["basic_info"]["profile_version"] == v  # no duplica
    for bad in (
        {"rule_kind": "EXACT", "start_at": iso(start), "end_at": iso(start - timedelta(hours=1))},  # fin antes de inicio
        {"rule_kind": "EXACT", "start_at": "2026-12-12T10:00:00", "end_at": "2026-12-12T12:00:00"},  # sin zona horaria
        {"rule_kind": "WEEKLY", "weekday": 9, "start_time": "08:00", "end_time": "12:00"},
        {"rule_kind": "WEEKLY", "weekday": 1, "start_time": "12:00", "end_time": "08:00"},
        {"rule_kind": "WEEKLY", "weekday": 1, "start_time": "8am", "end_time": "12:00"},
    ):
        assert client.post("/api/passport/me/availability", headers=W1, json=bad).status_code in {400, 422}, bad
    assert _version(client) == v
    conn = db(db_path)
    try:
        worker = next(w for w in build_snapshot(conn, clock, "T01").snapshot.workers if w.id == "W01")
        assert any(w.start <= start and w.end >= start + timedelta(hours=6) for w in worker.availability)
    finally:
        conn.close()
    rule_id = r.json()["availability"]["rules"][0]["id"]
    removed = client.delete(f"/api/passport/me/availability/{rule_id}", headers=W1)
    assert removed.status_code == 200
    assert client.delete(f"/api/passport/me/availability/{rule_id}", headers=W1).status_code == 404


def test_unavailable_exception_removes_worker_from_opportunity_window(env):
    client, _, _ = env
    before = client.get("/api/passport/me/opportunities", headers=W1).json()
    assert any(o["faena_id"] == "A" for o in before["compatible"])
    assert before["reserves_slot"] is False
    # La faena A es el 2026-12-12 12:00-16:00 UTC: se marca ausencia ese día completo
    r = client.post("/api/passport/me/availability", headers=W1, json={
        "rule_kind": "EXCEPTION_UNAVAILABLE", "start_at": "2026-12-12T00:00:00+00:00",
        "end_at": "2026-12-12T23:59:00+00:00", "reason": "trámite personal",
    })
    assert r.status_code == 201
    after = client.get("/api/passport/me/opportunities", headers=W1).json()
    assert all(o["faena_id"] != "A" for o in after["compatible"])
    excluded = {o["faena_id"]: o["reasons"] for o in after["excluded"]}
    assert "NOT_AVAILABLE_FOR_WINDOW" in excluded["A"]


def test_opportunities_explain_missing_skills_consent_and_min_pay(env):
    client, _, _ = env
    opportunities = client.get("/api/passport/me/opportunities", headers=W1).json()
    by_id = {o["faena_id"]: o for o in opportunities["excluded"]}
    assert "MISSING_SKILLS" in by_id["B"]["reasons"]  # W01 no tiene COSECHA
    v = _version(client)
    client.patch("/api/passport/me/profile", headers=W1,
                 json={"expected_profile_version": v, "min_pay_minor": 99999999, "min_pay_unit": "JORNADA"})
    after = client.get("/api/passport/me/opportunities", headers=W1).json()
    excluded = {o["faena_id"]: o["reasons"] for o in after["excluded"]}
    assert "PREFERENCES_NOT_MET" in excluded["A"]
    v = _version(client)
    client.patch("/api/passport/me/profile", headers=W1, json={"expected_profile_version": v, "opt_in": False})
    final = client.get("/api/passport/me/opportunities", headers=W1).json()
    assert all("NO_CONTACT_CONSENT" in o["reasons"] for o in final["excluded"] if o["faena_id"] == "A")


def test_passport_edit_changes_what_the_optimizer_sees(env):
    client, db_path, clock = env
    conn = db(db_path)
    try:
        before = next(w for w in build_snapshot(conn, clock, "T01").snapshot.workers if w.id == "W01")
        assert "RIEGO" not in {s.upper() for s in before.skills}
    finally:
        conn.close()
    client.post("/api/passport/me/competencies", headers=W1, json={"activity_code": "riego"})
    conn = db(db_path)
    try:
        after = next(w for w in build_snapshot(conn, clock, "T01").snapshot.workers if w.id == "W01")
        assert {"PODA", "RIEGO"} <= {s.upper() for s in after.skills}
    finally:
        conn.close()


# -- enlaces compartidos ---------------------------------------------------------------------------------


def test_share_link_lifecycle_scope_expiry_revocation_and_no_oracle(env):
    client, db_path, clock = env
    created = client.post("/api/passport/me/shares", headers=W1,
                          json={"sections": ["basic_info", "competencies"], "ttl_hours": 2})
    assert created.status_code == 201
    share = created.json()
    token = share["token"]
    assert len(token) >= 30 and "W01" not in token  # opaco
    assert created.headers["cache-control"] == "no-store"
    # navegable sin sesión, solo lectura y con alcance restringido
    anon = TestClient(client.app)
    view = anon.get(f"/api/passport/shared/{token}")
    assert view.status_code == 200
    body = view.json()
    assert body["read_only"] is True and body["shared_scope"] == ["basic_info", "competencies"]
    assert "labor_history" not in body and "availability" not in body and "preferences" not in body
    assert "opt_in" not in body["basic_info"] and "whatsapp_interview_opt_in" not in body["basic_info"]
    assert view.headers["cache-control"] == "no-store" and "noindex" in view.headers["x-robots-tag"]
    assert anon.post(f"/api/passport/shared/{token}", json={}).status_code in {404, 405}
    assert anon.delete(f"/api/passport/shared/{token}").status_code in {404, 405}
    listed = client.get("/api/passport/me/shares", headers=W1).json()["shares"]
    assert listed[0]["access_count"] == 1 and listed[0]["status"] == "ACTIVE"
    # otro trabajador no ve ni revoca el enlace ajeno
    assert client.get("/api/passport/me/shares", headers=W2).json()["shares"] == []
    assert client.delete(f"/api/passport/me/shares/{share['id']}", headers=W2).status_code == 404
    # token desconocido y revocado responden igual
    unknown = anon.get("/api/passport/shared/" + "x" * 32)
    assert unknown.status_code == 404
    revoked = client.delete(f"/api/passport/me/shares/{share['id']}", headers=W1)
    assert revoked.status_code == 200 and revoked.json()["idempotent_replay"] is False
    assert client.delete(f"/api/passport/me/shares/{share['id']}", headers=W1).json()["idempotent_replay"] is True
    after = anon.get(f"/api/passport/shared/{token}")
    assert after.status_code == 404 and after.json()["error"]["message"] == unknown.json()["error"]["message"]
    # expiración: un enlace nuevo deja de servir al pasar el TTL
    second = client.post("/api/passport/me/shares", headers=W1, json={"ttl_hours": 1}).json()
    assert anon.get(f"/api/passport/shared/{second['token']}").status_code == 200
    clock.advance(timedelta(hours=1, minutes=1))
    expired = anon.get(f"/api/passport/shared/{second['token']}")
    assert expired.status_code == 403
    assert expired.json()["error"]["details"]["reason_code"] == "SHARE_EXPIRED"
    states = {s["id"]: s["status"] for s in client.get("/api/passport/me/shares", headers=W1).json()["shares"]}
    assert states[second["id"]] == "EXPIRED" and states[share["id"]] == "REVOKED"


def test_share_hides_other_faena_commitments_and_validates_input(env):
    client, _, _ = env
    for bad in ({"sections": ["evaluations"]}, {"sections": []}, {"ttl_hours": 0}, {"ttl_hours": 100000},
                {"sections": ["basic_info"], "token": "mio"}):
        assert client.post("/api/passport/me/shares", headers=W1, json=bad).status_code == 422, bad
    created = client.post("/api/passport/me/shares", headers=W1, json={"sections": ["availability", "trust"]}).json()
    view = TestClient(client.app).get(f"/api/passport/shared/{created['token']}").json()
    assert set(view["availability"]) == {"status", "rules", "exact_windows"}  # sin compromisos con otras faenas
    assert "evaluations" not in view


def test_active_share_cap_prevents_link_flooding(env):
    client, _, _ = env
    codes = [client.post("/api/passport/me/shares", headers=W1, json={}).status_code for _ in range(passport_share.MAX_ACTIVE_SHARES + 1)]
    assert codes[:-1] == [201] * passport_share.MAX_ACTIVE_SHARES
    assert codes[-1] == 409


def test_share_tokens_are_scoped_to_their_own_worker(env):
    client, _, _ = env
    t1 = client.post("/api/passport/me/shares", headers=W1, json={"sections": ["basic_info"]}).json()["token"]
    t2 = client.post("/api/passport/me/shares", headers=W2, json={"sections": ["basic_info"]}).json()["token"]
    anon = TestClient(client.app)
    assert anon.get(f"/api/passport/shared/{t1}").json()["basic_info"]["worker_id"] == "W01"
    assert anon.get(f"/api/passport/shared/{t2}").json()["basic_info"]["worker_id"] == "W02"


# -- tenant -----------------------------------------------------------------------------------------------


def test_services_never_cross_tenants(env):
    client, db_path, clock = env
    from conftest import seed_tenant, seed_worker
    from yunta.contracts.errors import YuntaError
    from yunta.services import passport as passport_svc

    conn = db(db_path)
    try:
        seed_tenant(conn, "T02")
        seed_worker(conn, "X01", "T02")
        with pytest.raises(YuntaError) as err:
            passport_svc.get_worker_passport(conn, clock, tenant_id="T01", worker_id="X01")
        assert err.value.http_status == 404
        with pytest.raises(YuntaError):
            passport_edit.update_profile(conn, clock, tenant_id="T01", worker_id="X01",
                                        expected_profile_version=1, changes={"alias": "Hack"})
        with pytest.raises(YuntaError):
            passport_share.create_share(conn, clock, tenant_id="T01", worker_id="X01")
        with pytest.raises(YuntaError):
            passport_svc.list_compatible_opportunities(conn, clock, tenant_id="T01", worker_id="X01")
        assert conn.execute("SELECT alias FROM workers WHERE id='X01'").fetchone()[0] == "Alias X01"
        # un token de T02 no sirve con restricción de tenant T01
        token = passport_share.create_share(conn, clock, tenant_id="T02", worker_id="X01")["token"]
        with pytest.raises(YuntaError):
            passport_svc.get_shared_passport_by_token(conn, clock, token, tenant_id="T01")
    finally:
        conn.close()


# -- historial verificado y relación con el contratista -------------------------------------------------------


def _past_shift(conn, clock, *, worker="W01", faena="PAST1", skills='["PODA"]', verified=True, days_ago=3):
    from conftest import seed_faena

    start = clock.now() - timedelta(days=days_ago)
    seed_faena(conn, faena, "T01", capacity=2, start_at=start, end_at=start + timedelta(hours=4))
    conn.execute("UPDATE faenas SET required_skills = ? WHERE id = ?", (skills, faena))
    conn.execute(
        "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
        "VALUES (?, 'T01', ?, ?, 'ASISTIO', 1, ?, ?)", (f"ASG-{worker}-{faena}", worker, faena, iso(start), iso(start)),
    )
    conn.execute(
        "INSERT INTO proof_summaries (assignment_id, tenant_id, worker_id, contractor_id, faena_id, status, checkin_at, "
        "worker_ack, contractor_ack, updated_at) VALUES (?, 'T01', ?, 'C01', ?, ?, ?, ?, ?, ?)",
        (f"ASG-{worker}-{faena}", worker, faena, "VERIFIED_BILATERAL" if verified else "AWAITING_ACK",
         iso(start - timedelta(minutes=10)), 1, int(verified), iso(start)),
    )
    return f"ASG-{worker}-{faena}"


def test_history_attendance_and_verified_shifts_come_only_from_recorded_events(env):
    client, db_path, clock = env
    conn = db(db_path)
    try:
        _past_shift(conn, clock, faena="PAST1", verified=True)
        _past_shift(conn, clock, faena="PAST2", verified=False, days_ago=5)
    finally:
        conn.close()
    body = client.get("/api/passport/me", headers=W1).json()
    history = body["labor_history"]
    assert len(history["items"]) == 2
    assert len(history["verified_shifts"]) == 1  # solo la jornada con acuse bilateral
    assert body["attendance"]["records"] and body["attendance"]["records"][0]["arrival_offset_minutes"] == -10
    poda = next(e for e in body["experience"] if e["activity_code"] == "poda")
    assert poda["declared"]["label"].startswith("Declarada") and poda["backed_by_yunta"]["shifts"] >= 1
    # el pasaporte de otro trabajador no hereda nada
    other = client.get("/api/passport/me", headers=W2).json()
    assert other["labor_history"]["items"] == [] and other["labor_history"]["verified_shifts"] == []
    # y un enlace con `labor_history` expone el historial (solo si el trabajador lo incluyó)
    token = client.post("/api/passport/me/shares", headers=W1, json={"sections": ["labor_history"]}).json()["token"]
    shared = TestClient(client.app).get(f"/api/passport/shared/{token}").json()
    assert len(shared["labor_history"]["verified_shifts"]) == 1 and "attendance" not in shared


def test_contractor_may_view_worker_without_opt_in_only_with_shared_history(env):
    client, db_path, clock = env
    assert client.get("/api/contractors/workers/W09/passport", headers=C_HEAD).status_code == 403
    conn = db(db_path)
    try:
        _past_shift(conn, clock, worker="W09", faena="HIST9", skills="[]", verified=True)
    finally:
        conn.close()
    ok = client.get("/api/contractors/workers/W09/passport", headers=C_HEAD)
    assert ok.status_code == 200 and len(ok.json()["labor_history"]["verified_shifts"]) == 1
    assert "opt_in" not in ok.json()["basic_info"]


def test_migration_010_creates_traceability_schema(env):
    _, db_path, _ = env
    conn = db(db_path)
    try:
        assert conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] >= 10
        cols = {r[1] for r in conn.execute("PRAGMA table_info(llm_traces)").fetchall()}
        assert {"prompt_sha256", "response_sha256", "actor_id", "subject_id"} <= cols
        assert {"access_count", "last_accessed_at"} <= {r[1] for r in conn.execute("PRAGMA table_info(passport_shares)").fetchall()}
        assert {"base_profile_version", "llm_trace_ids_json"} <= {r[1] for r in conn.execute("PRAGMA table_info(interview_sessions)").fetchall()}
    finally:
        conn.close()
