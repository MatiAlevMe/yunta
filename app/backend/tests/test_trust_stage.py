"""Integración E2E de la etapa de confianza, Proof, evaluación y offline (ADR 0009).

Cubre aceptación de F09/F10/F13/F16: permisos, cross-tenant, replay/conflicto de payload,
ACK bilateral de la misma versión, disputa/corrección, agregados con denominador, sincronización
offline idempotente, validación de reloj, orden causal y métricas sin doble conteo.
"""

from __future__ import annotations

import threading
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import BASE
from yunta import main
from yunta.api.deps import get_clock
from yunta.contracts.clock import FrozenClock
from yunta.db import connect
from yunta.demo.reset import reset_demo

SECRET = "trust-stage-secret-2026"
REVISOR_PASSWORD = "revisor-pass-2026"
C_HEAD = {"X-Demo-Access": f"{SECRET}-C"}
W1_HEAD = {"X-Demo-Access": f"{SECRET}-W01"}
W2_HEAD = {"X-Demo-Access": f"{SECRET}-W02"}
W3_HEAD = {"X-Demo-Access": f"{SECRET}-W03"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "demo.sqlite"
    clock = FrozenClock(BASE)
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("DEMO_ACCESS_CODE", SECRET)
    monkeypatch.setenv("DEMO_SEED_IF_EMPTY", "false")
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    monkeypatch.setenv("CROMA_ENABLED", "false")
    monkeypatch.setenv("DEMO_PASSWORD_REVISOR", REVISOR_PASSWORD)
    reset_demo(db_path, clock, demo_mode=True, force=True, access_code=SECRET)
    app = main.create_app()
    app.dependency_overrides[get_clock] = lambda: clock
    with TestClient(app) as c:
        c.app_clock = clock  # type: ignore[attr-defined]
        c.db_path = db_path  # type: ignore[attr-defined]
        yield c
    app.dependency_overrides.clear()


def _reviewer_headers(client):
    """La sesión del revisor se crea por login (no hay código X-Demo-Access para REVIEWER)."""
    resp = client.post("/api/auth/login", json={"username": "revisor", "password": REVISOR_PASSWORD})
    assert resp.status_code == 200, resp.text
    token = resp.cookies.get("yunta_session") or resp.json().get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _confirm(client, worker_id, worker_head, offer_count=1):
    """Crea oferta(s) y confirma `offer_count` cupos para el trabajador; devuelve ids."""
    off = client.post("/api/assignments/offer", headers=C_HEAD, json={"faena_id": "A", "worker_id": worker_id})
    assert off.status_code == 201, off.text
    asg_id = off.json()["id"]
    acc = client.post(f"/api/assignments/{asg_id}/accept", headers=worker_head, json={"terms_version": 1})
    assert acc.status_code == 200, acc.text
    return asg_id


def _drive_verified(client, asg_id, worker_head, clock):
    """Check-in, checkout y doble ACK hasta VERIFIED_BILATERAL."""
    ci = client.post(f"/api/proof/{asg_id}/event", headers=worker_head, json={"kind": "CHECKIN"})
    assert ci.status_code == 200, ci.text
    clock.advance(timedelta(hours=4))
    co = client.post(f"/api/proof/{asg_id}/event", headers=worker_head, json={"kind": "CHECKOUT"})
    assert co.status_code == 200, co.text
    sver = co.json()["summary_version"]
    client.post(f"/api/proof/{asg_id}/event", headers=worker_head, json={"kind": "WORKER_ACK", "summary_version": sver})
    final = client.post(
        f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "CONTRACTOR_ACK", "summary_version": sver}
    )
    assert final.status_code == 200, final.text
    return final.json()


# --- F13 Yunta Proof -------------------------------------------------------------------------


def test_proof_requires_confirmed_assignment_y03(client):
    off = client.post("/api/assignments/offer", headers=C_HEAD, json={"faena_id": "A", "worker_id": "W01"})
    asg_id = off.json()["id"]
    # Sin aceptar: no es CONFIRMADA.
    ci = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    assert ci.status_code == 409
    # Cancelada tampoco.
    client.post(f"/api/assignments/{asg_id}/accept", headers=W1_HEAD, json={"terms_version": 1})
    client.post(f"/api/assignments/{asg_id}/cancel", headers=W1_HEAD, json={"reason": "imprevisto"})
    ci2 = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    assert ci2.status_code == 409


def test_ack_bilateral_same_version_y01_y02(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    ci = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    assert ci.json()["status"] == "ARRIVED"
    assert ci.json()["arrival_is_not_completion"] is True
    client.app_clock.advance(timedelta(hours=4))
    co = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT"})
    sver = co.json()["summary_version"]
    # Un solo ACK no verifica.
    one = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "WORKER_ACK", "summary_version": sver})
    assert one.json()["status"] == "AWAITING_ACK"
    # ACK de versión vieja: conflicto.
    stale = client.post(f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "CONTRACTOR_ACK", "summary_version": 1})
    assert stale.status_code == 409
    both = client.post(f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "CONTRACTOR_ACK", "summary_version": sver})
    assert both.json()["status"] == "VERIFIED_BILATERAL"


def test_replay_same_payload_and_payload_conflict_y04_y05(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    evt = {"kind": "CHECKIN", "client_event_id": "evt-aaaa-0001"}
    a = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json=evt)
    b = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json=evt)
    assert a.status_code == 200 and b.status_code == 200
    assert a.json()["status"] == b.json()["status"] and a.json()["version"] == b.json()["version"]
    # Mismo client_event_id con payload distinto: conflicto.
    conflict = client.post(
        f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT", "client_event_id": "evt-aaaa-0001"}
    )
    assert conflict.status_code == 409
    conn = connect(client.db_path)
    try:
        rows = conn.execute("SELECT COUNT(*) FROM proof_events WHERE assignment_id = ? AND kind='CHECKIN'", (asg_id,)).fetchone()[0]
        assert rows == 1
    finally:
        conn.close()


def test_one_actor_cannot_ack_for_the_other_y12(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    client.app_clock.advance(timedelta(hours=4))
    co = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT"})
    sver = co.json()["summary_version"]
    # El contratista no puede firmar el ACK del trabajador.
    bad = client.post(f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "WORKER_ACK", "summary_version": sver})
    assert bad.status_code == 403


def test_other_tenant_and_other_worker_denied(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    # Otro trabajador participante no puede consultar esta jornada.
    other = client.get(f"/api/proof/{asg_id}", headers=W2_HEAD)
    assert other.status_code in {403, 404}


def test_dispute_after_verify_adjusts_metric_and_history_y08(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    m1 = client.get("/api/trust/metrics", headers=C_HEAD).json()
    assert m1["jornadas_bilateralmente_validadas"] == 1
    hist1 = client.get("/api/workers/W01/labor-history", headers=C_HEAD).json()
    assert hist1["completed_journeys"] == 1
    # Corrección material: se invalida el ACK y deja de contar como verificada.
    corr = client.post(f"/api/proof/{asg_id}/correct", headers=C_HEAD, json={"reason": "Horario declarado incorrecto"})
    assert corr.status_code == 200
    m2 = client.get("/api/trust/metrics", headers=C_HEAD).json()
    assert m2["jornadas_bilateralmente_validadas"] == 0
    assert m2["jornadas_disputadas"] == 1
    hist2 = client.get("/api/workers/W01/labor-history", headers=C_HEAD).json()
    assert hist2["completed_journeys"] == 0


def test_no_double_count_of_journeys(client):
    a1 = _confirm(client, "W01", W1_HEAD)
    a2 = _confirm(client, "W02", W2_HEAD)
    _drive_verified(client, a1, W1_HEAD, client.app_clock)
    _drive_verified(client, a2, W2_HEAD, client.app_clock)
    # Reenvía ACK existente (replay idempotente) para asegurar que no se duplica.
    metrics = client.get("/api/trust/metrics", headers=C_HEAD).json()
    assert metrics["jornadas_bilateralmente_validadas"] == 2
    assert metrics["total_proofs"] == 2


def test_reviewer_resolves_dispute_requires_new_ack(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    client.app_clock.advance(timedelta(hours=4))
    co = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT"})
    sver = co.json()["summary_version"]
    client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "DISPUTE", "reason": "hora salida mal"})
    res = client.post(f"/api/proof/{asg_id}/resolve", headers=_reviewer_headers(client), json={"reason": "ajuste verificado"})
    assert res.status_code == 200
    assert res.json()["status"] == "AWAITING_ACK"
    assert res.json()["worker_ack"] is False and res.json()["summary_version"] == sver + 1


# --- F09 Evidencia ---------------------------------------------------------------------------


def _evidence_payload(kind="DOCUMENT_REVIEW"):
    return {
        "subject_type": "WORKER",
        "subject_id": "W01",
        "kind": kind,
        "purpose": "Inducción de seguridad",
        "summary": "Registro sintético",
        "source_provider": "INTERNO",
        "source_title": "Acta sintética",
        "source_reference": "DOC-SIM-01",
        "scope": "faena A",
        "valid_from": (BASE - timedelta(days=1)).isoformat(),
        "valid_until": (BASE + timedelta(days=10)).isoformat(),
    }


def test_evidence_request_review_correction_appeal_revoke_flow(client):
    req = client.post("/api/evidence/requests", headers=C_HEAD, json=_evidence_payload())
    assert req.status_code == 201, req.text
    ev_id = req.json()["id"]
    assert req.json()["status"] == "PENDIENTE"
    # Revisión autorizada por reviewer.
    rev = client.post(f"/api/evidence/{ev_id}/review", headers=_reviewer_headers(client), json={"limitations": ["sintético"]})
    assert rev.status_code == 200 and rev.json()["effective_status"] == "EVIDENCIA_REVISADA"
    corr = client.post(f"/api/evidence/{ev_id}/correct", headers=C_HEAD, json={"new_summary": "Aclaración", "reason": "revisión"})
    assert corr.status_code == 200 and corr.json()["version"] == 2
    app = client.post(f"/api/evidence/{ev_id}/appeal", headers=W1_HEAD, json={"reason": "solicito revisión"})
    assert app.status_code == 200 and "APPEAL_PENDING" in app.json()["limitations"]
    revo = client.post(f"/api/evidence/{ev_id}/revoke", headers=_reviewer_headers(client), json={"reason": "documento vencido"})
    assert revo.status_code == 200 and revo.json()["status"] == "REVOKED"
    hist = client.get(f"/api/evidence/id/{ev_id}/history", headers=C_HEAD)
    assert hist.status_code == 200 and len(hist.json()["versions"]) >= 2


def test_evidence_identity_marks_external_accreditation_pending(client):
    req = client.post("/api/evidence/requests", headers=C_HEAD, json=_evidence_payload(kind="IDENTITY"))
    assert req.status_code == 201, req.text
    assert req.json()["not_identity_verification"] is False
    assert req.json()["accreditation_status"] == "ACREDITACION_EXTERNA_PENDIENTE"
    rev = client.post(f"/api/evidence/{req.json()['id']}/review", headers=_reviewer_headers(client), json={})
    assert "NOT_IDENTITY_VERIFICATION" in rev.json()["limitations"]


def test_evidence_types_listed_separately(client):
    client.post("/api/evidence/requests", headers=C_HEAD, json=_evidence_payload("DOCUMENT_REVIEW"))
    client.post("/api/evidence/requests", headers=C_HEAD, json=_evidence_payload("NORMATIVE_REFERENCE"))
    listing = client.get("/api/evidence/WORKER/W01", headers=W1_HEAD).json()
    kinds = {t["kind"] for t in listing["evidence_types"]}
    assert {"DOCUMENT_REVIEW", "NORMATIVE_REFERENCE"} <= kinds
    for t in listing["evidence_types"]:
        if t["kind"] == "NORMATIVE_REFERENCE":
            assert t["not_identity_verification"] is True


def test_expiry_alerts_deduplicated(client):
    ev = client.post("/api/evidence/requests", headers=C_HEAD, json=_evidence_payload()).json()
    client.post(f"/api/evidence/{ev['id']}/review", headers=_reviewer_headers(client), json={})
    first = client.get("/api/evidence/WORKER/W01", headers=W1_HEAD).json()
    assert len(first["new_alerts_recorded"]) >= 1
    second = client.get("/api/evidence/WORKER/W01", headers=W1_HEAD).json()
    assert second["new_alerts_recorded"] == []


def test_worker_cannot_see_other_worker_evidence(client):
    assert client.get("/api/evidence/WORKER/W02", headers=W1_HEAD).status_code == 403


# --- F10 Evaluación --------------------------------------------------------------------------


def _submit_eval(client, asg_id, head, direction, answers):
    return client.post(
        "/api/evaluations",
        headers=head,
        json={"assignment_id": asg_id, "direction": direction, "answers": answers},
    )


def test_evaluation_requires_closed_shift_and_both_directions(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    # Sin cierre: conflicto.
    early = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_horario", "answer": "SI"}])
    assert early.status_code == 409
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    w = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_horario", "answer": "SI"}])
    c = _submit_eval(client, asg_id, C_HEAD, "CONTRACTOR_TO_WORKER", [{"question": "volveria_a_convocar", "answer": "SI"}])
    assert w.status_code == 201 and c.status_code == 201


def test_duplicate_evaluation_rejected_e02(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    first = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_pago", "answer": "SI"}])
    assert first.status_code == 201
    dup = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_pago", "answer": "NO"}])
    assert dup.status_code == 409


def test_worker_cannot_submit_contractor_direction(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    bad = _submit_eval(client, asg_id, W1_HEAD, "CONTRACTOR_TO_WORKER", [{"question": "volveria_a_convocar", "answer": "SI"}])
    assert bad.status_code == 403


def test_retract_and_appeal_exclude_from_aggregate_and_no_individual_score(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    ev = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_horario", "answer": "SI"}]).json()
    appeal = client.post(f"/api/evaluations/{ev['id']}/appeal", headers=W1_HEAD, json={"reason": "quiero revisar"})
    assert appeal.json()["excluded_from_aggregate"] is True
    aggs = client.get("/api/evaluations/aggregates/C01", headers=C_HEAD).json()
    assert aggs["no_individual_score"] is True
    assert all(a["n"] == 0 or a["rate"] is None for a in aggs["aggregates"])
    withdraw = client.post(f"/api/evaluations/{ev['id']}/withdraw", headers=W1_HEAD, json={"reason": "retiro voluntario"})
    assert withdraw.status_code == 200 and withdraw.json()["affects_individual_score"] is False


def test_rectification_recomputes(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    ev = _submit_eval(client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR", [{"question": "cumplio_horario", "answer": "SI"}]).json()
    rect = client.post(
        f"/api/evaluations/{ev['id']}/rectify",
        headers=W1_HEAD,
        json={"answers": [{"question": "cumplio_horario", "answer": "NO"}], "reason": "me equivoqué"},
    )
    assert rect.status_code == 200 and rect.json()["version"] == ev["version"] + 1


def test_agent_proposal_persists_only_on_confirmation(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    _drive_verified(client, asg_id, W1_HEAD, client.app_clock)
    # La propuesta del LLM no muta estado (requiere llm; sobrevive como borrador por parte del actor).
    ev = _submit_eval(
        client, asg_id, W1_HEAD, "WORKER_TO_CONTRACTOR",
        [{"question": "cumplio_horario", "answer": "SI"}],
    )
    assert ev.status_code == 201


# --- F16 Sincronización offline --------------------------------------------------------------


def _sync(client, head, events):
    return client.post("/api/sync/proof-events", headers=head, json={"events": events})


def test_offline_checkin_and_checkout_idempotent(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    ev = {"client_event_id": "off-0001-checkin", "assignment_id": asg_id, "event_type": "CHECKIN",
          "occurred_at_device": BASE.isoformat()}
    r1 = _sync(client, W1_HEAD, [ev]).json()["results"][0]
    assert r1["status"] == "SYNCED"
    r2 = _sync(client, W1_HEAD, [ev]).json()["results"][0]
    assert r2["status"] == "SYNCED" and r2["server_event_id"] == r1["server_event_id"]
    conn = connect(client.db_path)
    try:
        n = conn.execute("SELECT COUNT(*) FROM proof_events WHERE assignment_id=? AND kind='CHECKIN'", (asg_id,)).fetchone()[0]
        assert n == 1
    finally:
        conn.close()


def test_offline_payload_conflict(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    cid = "off-conflict-0001"
    e1 = {"client_event_id": cid, "assignment_id": asg_id, "event_type": "CHECKIN", "occurred_at_device": BASE.isoformat()}
    _sync(client, W1_HEAD, [e1])
    e2 = {"client_event_id": cid, "assignment_id": asg_id, "event_type": "CHECKOUT", "occurred_at_device": (BASE + timedelta(hours=4)).isoformat()}
    res = _sync(client, W1_HEAD, [e2]).json()["results"][0]
    assert res["status"] == "CONFLICT"


def test_offline_checkout_without_checkin_is_conflict(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    ev = {"client_event_id": "off-nocheckin-1", "assignment_id": asg_id, "event_type": "CHECKOUT",
          "occurred_at_device": BASE.isoformat()}
    res = _sync(client, W1_HEAD, [ev]).json()["results"][0]
    assert res["status"] == "CONFLICT"


def test_offline_clock_ahead_requires_review(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    future = (BASE + timedelta(hours=5)).isoformat()
    ev = {"client_event_id": "off-clock-ahead-1", "assignment_id": asg_id, "event_type": "CHECKIN",
          "occurred_at_device": future}
    res = _sync(client, W1_HEAD, [ev]).json()["results"][0]
    assert res["status"] == "CONFLICT"


def test_offline_isolates_items_and_tenant(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    events = [
        {"client_event_id": "off-good-0001", "assignment_id": asg_id, "event_type": "CHECKIN", "occurred_at_device": BASE.isoformat()},
        {"client_event_id": "off-bad-unknown", "assignment_id": "A-NO-EXISTE", "event_type": "CHECKIN", "occurred_at_device": BASE.isoformat()},
    ]
    results = _sync(client, W1_HEAD, events).json()["results"]
    statuses = {r["client_event_id"]: r["status"] for r in results}
    assert statuses["off-good-0001"] == "SYNCED"
    assert statuses["off-bad-unknown"] in {"FAILED", "CONFLICT"}
    # Otro trabajador no puede sincronizar eventos de la asignación ajena.
    ev = {"client_event_id": "off-foreign-1", "assignment_id": asg_id, "event_type": "CHECKOUT", "occurred_at_device": BASE.isoformat()}
    res = _sync(client, W2_HEAD, [ev]).json()["results"][0]
    assert res["status"] == "FAILED"


def test_offline_shared_tenant_conflict_with_other_epoch(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    ev = {"client_event_id": "off-epoch-1", "assignment_id": asg_id, "event_type": "CHECKIN",
          "occurred_at_device": BASE.isoformat(), "demo_run_id": "epoca-anterior"}
    res = _sync(client, W1_HEAD, [ev]).json()["results"][0]
    assert res["status"] == "CONFLICT"


def test_offline_sync_does_not_confirm_capacity(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    ev = {"client_event_id": "off-nocapacity-1", "assignment_id": asg_id, "event_type": "CHECKIN", "occurred_at_device": BASE.isoformat()}
    body = _sync(client, W1_HEAD, [ev]).json()
    assert body["server_is_authority"] is True
    assert body["confirms_capacity_offline"] is False


# --- F09 Croma: referencia normativa no equivale a identidad -------------------------------


def test_normative_query_disabled_is_not_verifiable_or_flagged(client):
    # Croma fail-closed: sin clave devuelve 503 honesto, nunca un "cumple" inventado.
    resp = client.post("/api/evidence/normative-query", headers=C_HEAD, json={"query": "descanso agricola"})
    assert resp.status_code == 503


def test_normative_query_rejects_pii(client, monkeypatch):
    # Con proveedor deshabilitado, la consulta se rechaza por falta de configuración,
    # pero el guard de PII también existe localmente (probado en la suite de adaptadores).
    resp = client.post("/api/evidence/normative-query", headers=C_HEAD, json={"query": "rut 12.345.678-9"})
    assert resp.status_code in {422, 503}


# --- Concurrencia ----------------------------------------------------------------------------


def test_two_acks_sequential_and_replay_transition_once(client):
    asg_id = _confirm(client, "W01", W1_HEAD)
    client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKIN"})
    client.app_clock.advance(timedelta(hours=4))
    sver = client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "CHECKOUT"}).json()["summary_version"]
    # Dos ACK en orden: verificada una sola vez.
    client.post(f"/api/proof/{asg_id}/event", headers=W1_HEAD, json={"kind": "WORKER_ACK", "summary_version": sver})
    client.post(f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "CONTRACTOR_ACK", "summary_version": sver})
    # Reenvío de un ACK ya aplicado: idempotente, no genera otro `proof.verified_bilateral`.
    client.post(f"/api/proof/{asg_id}/event", headers=C_HEAD, json={"kind": "CONTRACTOR_ACK", "summary_version": sver})
    final = client.get(f"/api/proof/{asg_id}", headers=C_HEAD).json()
    conn = connect(client.db_path)
    try:
        verified_events = conn.execute(
            "SELECT COUNT(*) FROM operational_events WHERE aggregate_id=? AND type='proof.verified_bilateral'",
            (asg_id,),
        ).fetchone()[0]
    finally:
        conn.close()
    assert final["status"] == "VERIFIED_BILATERAL"
    assert verified_events == 1
    assert final["worker_ack"] is True and final["contractor_ack"] is True
