"""Pruebas puras de la etapa de confianza (F09/F10/F13/F16): códigos, reloj, Proof y agregados."""

from datetime import datetime, timedelta, timezone

from yunta_confianza import (
    ConfidenceConflict,
    EvidenceRecord,
    Evaluation,
    ProofEvent,
    SourceRef,
    apply_proof_event,
    assess_clock,
    codes_match,
    correct_evidence,
    evaluation_aggregates,
    expiry_alerts,
    generate_proof_code,
    generate_proof_code as _g,
    hash_event_payload,
    identity_limitations,
    initial_proof,
    question_counts,
    request_evidence_review,
    resolve_dispute,
    revoke_evidence,
    summarize_proof,
)

BASE = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)


def source(expires=BASE + timedelta(days=90)):
    return SourceRef("SRC01", "CROMA", "Ley sintetica", "REF-01", "SYNTHETIC", BASE, BASE, expires, scope="CL")


def evidence(kind="DOCUMENT_REVIEW", status="PENDIENTE", until=BASE + timedelta(days=10)):
    return EvidenceRecord(
        "EV01", "T01", "WORKER", "W01", kind, status, source(expires=until),
        "FAENA_TERMS", "Resumen", BASE, BASE, until, "REV01",
    )


def test_codes_are_hashed_high_entropy_and_compared_in_constant_time():
    gen = generate_proof_code(now=BASE)
    assert len(gen["token"]) >= 20 and gen["code_hash"] != gen["token"]
    assert codes_match(gen["token"], gen["code_hash"])
    assert not codes_match("otro", gen["code_hash"])
    assert gen["expires_at"] > gen["issued_at"]


def test_assess_clock_flags_impossible_and_out_of_window():
    assert assess_clock(occurred_at_device=None, recorded_at_server=BASE)["accepted"] is True
    ahead = assess_clock(occurred_at_device=BASE + timedelta(hours=2), recorded_at_server=BASE)
    assert ahead["accepted"] is False and ahead["requires_review"] is True
    inside = assess_clock(
        occurred_at_device=BASE,
        recorded_at_server=BASE + timedelta(minutes=5),
        window_start=BASE - timedelta(hours=1),
        window_end=BASE + timedelta(hours=4),
    )
    assert inside["accepted"] is True and inside["requires_review"] is False


def test_payload_hash_is_stable_and_sensitive():
    a = hash_event_payload({"kind": "CHECKIN", "x": 1})
    assert a == hash_event_payload({"x": 1, "kind": "CHECKIN"})
    assert a != hash_event_payload({"kind": "CHECKOUT", "x": 1})


def test_expiry_alerts_fire_tightest_thresholds_and_skip_revoked():
    item = evidence(until=BASE + timedelta(days=10))
    alerts = expiry_alerts((item,), as_of=BASE)
    assert ("EV01", 14) in alerts and ("EV01", 30) in alerts and ("EV01", 7) not in alerts
    revoked = revoke_evidence(item, reason="error", reviewer_ref="REV02")
    assert expiry_alerts((revoked,), as_of=BASE) == ()


def test_identity_review_carries_external_accreditation_limitation():
    item = evidence(kind="IDENTITY")
    reviewed = request_evidence_review(item, reviewer_ref="REV02", valid_from=BASE, valid_until=BASE + timedelta(days=365))
    assert reviewed.status == "EVIDENCIA_REVISADA"
    assert "NOT_IDENTITY_VERIFICATION" in reviewed.limitations
    assert identity_limitations() == ("NOT_IDENTITY_VERIFICATION",)


def test_correction_and_revocation_preserve_history_and_versions():
    item = request_evidence_review(evidence(), reviewer_ref="REV02", valid_from=BASE, valid_until=BASE + timedelta(days=30))
    corrected = correct_evidence(item, new_summary="Corregido", reason="fuente", reviewer_ref="REV03")
    assert corrected.version == 2 and corrected.supersedes_id == item.id
    revoked = revoke_evidence(item, reason="documento vencido", reviewer_ref="REV03")
    assert revoked.status == "REVOKED" and "REVOKED" in revoked.limitations


def _verified_proof():
    p = initial_proof("AS01", "T01")
    p = apply_proof_event(p, ProofEvent("PE01", "T01", "AS01", "CONTRACTOR", "CHECKIN", BASE, BASE))
    p = apply_proof_event(p, ProofEvent("PE02", "T01", "AS01", "WORKER", "CHECKOUT", BASE + timedelta(hours=4), BASE + timedelta(hours=4)))
    return p


def test_single_ack_never_verifies_and_requires_current_summary_version():
    p = _verified_proof()
    with_worker = apply_proof_event(p, ProofEvent("PE03", "T01", "AS01", "WORKER", "WORKER_ACK", BASE, BASE, summary_version=p.summary_version))
    assert with_worker.status == "AWAITING_ACK"
    with_contractor = apply_proof_event(with_worker, ProofEvent("PE04", "T01", "AS01", "CONTRACTOR", "CONTRACTOR_ACK", BASE, BASE, summary_version=p.summary_version))
    assert with_contractor.status == "VERIFIED_BILATERAL"
    # ACK de versión vieja (antes del checkout) se rechaza como conflicto de versión.
    try:
        apply_proof_event(p, ProofEvent("PE05", "T01", "AS01", "WORKER", "WORKER_ACK", BASE, BASE, summary_version=1))
    except ConfidenceConflict:
        return
    raise AssertionError("un ACK con versión vieja debía ser conflicto")


def test_material_correction_invalidates_acks_and_bumps_summary_version():
    p = _verified_proof()
    p = apply_proof_event(p, ProofEvent("PE03", "T01", "AS01", "WORKER", "WORKER_ACK", BASE, BASE, summary_version=p.summary_version))
    p = apply_proof_event(p, ProofEvent("PE04", "T01", "AS01", "CONTRACTOR", "CONTRACTOR_ACK", BASE, BASE, summary_version=p.summary_version))
    assert p.status == "VERIFIED_BILATERAL"
    resolved = resolve_dispute(p, reason="ajuste de hora", new_checkout=p.checkout_at + timedelta(minutes=30))
    assert resolved.status == "AWAITING_ACK"
    assert resolved.worker_ack is False and resolved.contractor_ack is False
    assert resolved.summary_version == p.summary_version + 1
    assert summarize_proof(resolved) != summarize_proof(p)


def test_dispute_moves_to_disputed_and_is_not_overwritable_by_ack():
    p = _verified_proof()
    disputed = apply_proof_event(p, ProofEvent("PE09", "T01", "AS01", "WORKER", "DISPUTE", BASE, BASE, reason="no fue jornada completa"))
    assert disputed.status == "DISPUTED"
    try:
        apply_proof_event(disputed, ProofEvent("PE10", "T01", "AS01", "CONTRACTOR", "CONTRACTOR_ACK", BASE, BASE, summary_version=disputed.summary_version))
    except ConfidenceConflict:
        return
    raise AssertionError("un ACK no debe reabrir una jornada disputada")


def test_checkout_before_checkin_is_conflict():
    p = initial_proof("AS01", "T01")
    try:
        apply_proof_event(p, ProofEvent("PE02", "T01", "AS01", "WORKER", "CHECKOUT", BASE + timedelta(hours=1), BASE + timedelta(hours=1)))
    except ConfidenceConflict:
        return
    raise AssertionError("checkout sin checkin debía ser conflicto")


def test_evaluation_denominator_and_distinct_assignments():
    items = tuple(
        Evaluation(f"EV{i:02d}", "T01", f"AS{i:02d}", "WORKER_TO_CONTRACTOR",
                   (("schedule", "SI" if i < 5 else "NO"), ("pay", "NO_APLICA")), BASE, subject_id="C01")
        for i in range(1, 7)
    )
    aggs = {q: (n, yes, rate) for q, n, yes, rate in evaluation_aggregates(items, min_sample=5)}
    assert aggs["schedule"][0] == 6  # pay NO_APLICA no entra al denominador
    assert "pay" not in aggs
    rows = {q: (n, distinct) for q, n, _yes, distinct, _rate in question_counts(items, min_sample=5)}
    assert rows["schedule"] == (6, 6)


def test_withdrawn_and_disputed_excluded_from_aggregate():
    base = Evaluation("EV01", "T01", "AS01", "WORKER_TO_CONTRACTOR", (("schedule", "SI"),), BASE, subject_id="C01")
    withdrawn = Evaluation("EV02", "T01", "AS02", "WORKER_TO_CONTRACTOR", (("schedule", "NO"),), BASE, status="WITHDRAWN", subject_id="C01")
    disputed = Evaluation("EV03", "T01", "AS03", "WORKER_TO_CONTRACTOR", (("schedule", "NO"),), BASE, disputed=True, subject_id="C01")
    aggs = evaluation_aggregates((base, withdrawn, disputed), min_sample=1)
    assert aggs == (("schedule", 1, 1, 1.0),)


if __name__ == "__main__":  # pragma: no cover
    import pytest

    raise SystemExit(pytest.main([__file__, "-q"]))
