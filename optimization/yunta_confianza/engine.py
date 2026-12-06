"""Pure state transitions and projections for confidence features.

No network, no database, no clock access: everything receives ``as_of``/events. The engine
never trusts free-form text for legal or identity claims; it only ships source-linked,
immutable records.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timedelta

from .contracts import (
    EvidenceRecord, Evaluation, ProofEvent, ProofSummary, TrustCard, TrustClaim,
    utc,
)


class ConfidenceConflict(ValueError):
    """The proposed event cannot be applied to the current immutable state."""


DEFAULT_ALERT_THRESHOLDS: tuple[int, ...] = (30, 14, 7)

# Evidencia normativa nunca prueba identidad ni habilitación: la separación es explícita.
_IDENTITY_LIMITATIONS: tuple[str, ...] = ("NOT_IDENTITY_VERIFICATION",)


def evidence_state(evidence: EvidenceRecord, *, as_of: datetime) -> str:
    """Project validity without silently changing the stored review decision."""
    now = utc(as_of, "as_of")
    if evidence.status in {"REVOKED"}:
        return "REVOKED"
    if evidence.status == "EVIDENCIA_REVISADA" and evidence.valid_until is not None and now >= evidence.valid_until:
        return "EXPIRED"
    return evidence.status


def expiry_alerts(
    evidence: Iterable[EvidenceRecord], *, as_of: datetime, thresholds: tuple[int, ...] = DEFAULT_ALERT_THRESHOLDS,
) -> tuple[tuple[str, int], ...]:
    """Return stable, deduplicated alerts in days before expiry.

    An alert ``(evidence_id, day)`` fires when the record is still valid but expires within
    ``day`` days. Only the tightest threshold(s) are reported: an evidence expiring in 10 days
    yields ``(id, 14)`` and ``(id, 30)`` but never the 7-day alert. ``REVOKED`` records never
    alert. Callers persist the pairs to dedupe across runs.
    """
    now = utc(as_of, "as_of")
    if any(type(day) is not int or day < 0 for day in thresholds):
        raise ValueError("alert thresholds must be nonnegative integers")
    alerts: set[tuple[str, int]] = set()
    for record in evidence:
        if record.status == "REVOKED" or record.valid_until is None or record.valid_until <= now:
            continue
        remaining = (record.valid_until - now).total_seconds() / 86400
        for day in thresholds:
            if remaining <= day:
                alerts.add((record.id, day))
    return tuple(sorted(alerts, key=lambda item: (item[0], -item[1])))


def identity_limitations(extra: Iterable[str] = ()) -> tuple[str, ...]:
    """Identity evidence always carries the external-accreditation caveat."""
    merged = list(_IDENTITY_LIMITATIONS)
    for item in extra:
        if item not in merged:
            merged.append(item)
    return tuple(merged)


def correct_evidence(
    evidence: EvidenceRecord, *, new_summary: str, reason: str, reviewer_ref: str,
) -> EvidenceRecord:
    """Create a new evidence version while retaining the prior record."""
    if not reason.strip() or not reviewer_ref.strip():
        raise ValueError("correction reason and reviewer are required")
    if not new_summary.strip():
        raise ValueError("corrected summary is required")
    if evidence.status == "REVOKED":
        raise ValueError("a revoked evidence cannot be corrected; create a new request")
    return replace(
        evidence,
        id=f"{evidence.id}-V{evidence.version + 1}",
        summary=new_summary.strip(),
        reviewer_ref=reviewer_ref,
        version=evidence.version + 1,
        supersedes_id=evidence.id,
        status="REQUIERE_ACLARACION",
    )


def request_evidence_review(
    evidence: EvidenceRecord, *, reviewer_ref: str, summary: str | None = None,
    valid_from: datetime | None = None, valid_until: datetime | None = None,
    limitations: Iterable[str] = (),
) -> EvidenceRecord:
    """Authorized reviewer moves a pending record to ``EVIDENCIA_REVISADA``.

    The reviewer identity, validity window and limitations are set here; the source stays
    immutable. A reviewed record can only be re-reviewed through ``correct_evidence``.
    """
    if not reviewer_ref.strip():
        raise ValueError("reviewer is required")
    if evidence.status == "REVOKED":
        raise ValueError("a revoked evidence cannot be reviewed")
    if evidence.status == "EVIDENCIA_REVISADA":
        raise ValueError("evidence is already reviewed; use correction to change it")
    merged_limitations = list(evidence.limitations)
    for item in limitations:
        if item not in merged_limitations:
            merged_limitations.append(item)
    if evidence.kind == "IDENTITY":
        merged_limitations = list(identity_limitations(merged_limitations))
    return replace(
        evidence,
        status="EVIDENCIA_REVISADA",
        summary=(summary.strip() if summary and summary.strip() else evidence.summary),
        reviewer_ref=reviewer_ref.strip(),
        reviewed_at=utc(valid_from or evidence.reviewed_at or evidence.source.retrieved_at, "reviewed_at"),
        valid_from=utc(valid_from, "valid_from") if valid_from else evidence.valid_from,
        valid_until=utc(valid_until, "valid_until") if valid_until else evidence.valid_until,
        limitations=tuple(merged_limitations),
    )


def appeal_evidence(evidence: EvidenceRecord, *, reason: str) -> EvidenceRecord:
    """Request human review; the current decision is preserved until re-review."""
    if not reason.strip():
        raise ValueError("appeal reason is required")
    if evidence.status == "REVOKED":
        raise ValueError("a revoked evidence cannot be appealed")
    return replace(evidence, status="REQUIERE_ACLARACION", limitations=evidence.limitations + ("APPEAL_PENDING",))


def revoke_evidence(
    evidence: EvidenceRecord, *, reason: str, reviewer_ref: str,
) -> EvidenceRecord:
    """Authorized revocation: history is preserved, never deleted."""
    if not reason.strip() or not reviewer_ref.strip():
        raise ValueError("revocation reason and reviewer are required")
    if evidence.status == "REVOKED":
        raise ValueError("evidence is already revoked")
    return replace(
        evidence,
        status="REVOKED",
        reviewer_ref=reviewer_ref.strip(),
        limitations=evidence.limitations + ("REVOKED",),
    )


def _proof_status_for_acks(worker: bool, contractor: bool) -> str:
    return "VERIFIED_BILATERAL" if worker and contractor else "AWAITING_ACK"


def summarize_proof(summary: ProofSummary) -> str:
    """Canonical material summary used to detect material changes.

    Everything that both actors confirm goes in here; ACK flags and status do not, because
    they are consequences of the confirmation, not facts that need confirmation.
    """
    payload = {
        "assignment_id": summary.assignment_id,
        "tenant_id": summary.tenant_id,
        "checkin_at": summary.checkin_at.isoformat() if summary.checkin_at else None,
        "checkout_at": summary.checkout_at.isoformat() if summary.checkout_at else None,
        "worker_id": summary.worker_id,
        "contractor_id": summary.contractor_id,
        "faena_id": summary.faena_id,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def initial_proof(assignment_id: str, tenant_id: str) -> ProofSummary:
    return ProofSummary(assignment_id, tenant_id, "PENDING_CHECKIN", 1, 1)


def apply_proof_event(summary: ProofSummary, event: ProofEvent) -> ProofSummary:
    """Apply one event with monotonic versions and same-version bilateral ACKs.

    Rules (F13):
    - check-in/check-out are set once; repeated events return the same state (replay).
    - checkout must be after check-in: an impossible ordering raises a conflict for review.
    - ACK needs a completed summary, the exact current ``summary_version`` and one ACK per
      actor. One ACK never verifies.
    - any DISPUTE moves to ``DISPUTED`` and resets both ACKs.
    - a material correction bumps ``summary_version`` and invalidates previous ACKs.
    """
    if event.tenant_id != summary.tenant_id or event.assignment_id != summary.assignment_id:
        raise ConfidenceConflict("event belongs to another tenant or assignment")
    if event.occurred_at > event.recorded_at:
        raise ConfidenceConflict("occurred_at cannot be after recorded_at")
    if event.kind == "CHECKIN":
        if summary.status in {"VERIFIED_BILATERAL", "DISPUTED", "CLOSED_UNVERIFIED"}:
            return summary
        if summary.checkin_at is not None:
            return summary
        return replace(summary, status="ARRIVED", checkin_at=event.occurred_at, version=summary.version + 1)
    if event.kind == "CHECKOUT":
        if summary.checkin_at is None or event.occurred_at < summary.checkin_at:
            raise ConfidenceConflict("checkout requires a valid checkin")
        if summary.checkout_at is not None:
            return summary
        return replace(summary, status="AWAITING_ACK", checkout_at=event.occurred_at, version=summary.version + 1, summary_version=summary.summary_version + 1)
    if event.kind in {"WORKER_ACK", "CONTRACTOR_ACK"}:
        if summary.checkout_at is None or event.summary_version != summary.summary_version:
            raise ConfidenceConflict("ack requires the current completed summary")
        if summary.status == "DISPUTED":
            raise ConfidenceConflict("a disputed shift cannot be acknowledged before review")
        if (event.kind == "WORKER_ACK" and summary.worker_ack) or (
                event.kind == "CONTRACTOR_ACK" and summary.contractor_ack):
            return summary
        worker = summary.worker_ack or event.kind == "WORKER_ACK"
        contractor = summary.contractor_ack or event.kind == "CONTRACTOR_ACK"
        status = _proof_status_for_acks(worker, contractor)
        return replace(summary, status=status, worker_ack=worker, contractor_ack=contractor, version=summary.version + 1)
    if event.kind == "DISPUTE":
        if not event.reason:
            raise ConfidenceConflict("dispute requires a reason")
        return replace(summary, status="DISPUTED", worker_ack=False, contractor_ack=False,
                       dispute_reason=event.reason, version=summary.version + 1)
    raise ConfidenceConflict("unsupported proof event")


def resolve_dispute(
    summary: ProofSummary, *, reason: str, new_checkin: datetime | None = None,
    new_checkout: datetime | None = None,
) -> ProofSummary:
    """Authorized reviewer corrects a disputed or verified shift.

    Any change to the material summary bumps ``summary_version`` and clears ACKs so both
    actors must confirm the corrected version again.
    """
    if not reason.strip():
        raise ValueError("resolution reason is required")
    if summary.status not in {"DISPUTED", "VERIFIED_BILATERAL", "AWAITING_ACK", "ARRIVED"}:
        raise ValueError(f"cannot resolve a shift in status {summary.status}")
    checkin = utc(new_checkin, "checkin") if new_checkin else summary.checkin_at
    checkout = utc(new_checkout, "checkout") if new_checkout else summary.checkout_at
    if checkin is not None and checkout is not None and checkout < checkin:
        raise ValueError("checkout cannot precede checkin")
    return replace(
        summary,
        status="AWAITING_ACK" if checkout is not None else "ARRIVED",
        checkin_at=checkin,
        checkout_at=checkout,
        worker_ack=False,
        contractor_ack=False,
        dispute_reason=summary.dispute_reason,
        version=summary.version + 1,
        summary_version=summary.summary_version + 1,
    )


def correct_proof(summary: ProofSummary, *, reason: str) -> ProofSummary:
    if not reason.strip():
        raise ValueError("proof correction reason is required")
    return replace(summary, status="DISPUTED", worker_ack=False, contractor_ack=False,
                   version=summary.version + 1, summary_version=summary.summary_version + 1,
                   dispute_reason=reason)


def evaluation_aggregates(
    evaluations: Iterable[Evaluation], *, min_sample: int = 5,
) -> tuple[tuple[str, int, int, float | None], ...]:
    """Aggregate current SI/NO answers as (question, n, yes, rate).

    Withdrawn, disputed, unknown and duplicate assignment-direction records are excluded.
    ``n`` is the denominator: only explicit ``SI``/``NO`` count; ``NO_APLICA``, ``NO_SE`` and
    ``PREFIERO_NO_RESPONDER`` never enter the denominator. A rate is published only when at
    least ``min_sample`` distinct honest answers and ``min_sample`` distinct assignments exist.
    """
    if type(min_sample) is not int or min_sample < 1:
        raise ValueError("min_sample must be positive")
    current: dict[tuple[str, str], Evaluation] = {}
    for item in evaluations:
        key = (item.assignment_id, item.direction)
        previous = current.get(key)
        if previous is None or item.version > previous.version:
            current[key] = item
    counts: dict[str, list[int]] = {}
    assignments: dict[str, set[str]] = {}
    for item in current.values():
        if item.status == "WITHDRAWN" or item.disputed:
            continue
        for question, answer in item.answers:
            if answer not in {"SI", "NO"}:
                continue
            tally = counts.setdefault(question, [0, 0])
            tally[0] += 1
            tally[1] += answer == "SI"
            assignments.setdefault(question, set()).add(item.assignment_id)
    result = []
    for question in sorted(counts):
        n, yes = counts[question]
        eligible = n >= min_sample and len(assignments[question]) >= min_sample
        result.append((question, n, yes, yes / n if eligible else None))
    return tuple(result)


def question_counts(
    evaluations: Iterable[Evaluation], *, min_sample: int = 5,
) -> tuple[tuple[str, int, int, int, float | None], ...]:
    """Like ``evaluation_aggregates`` but also returns distinct assignments per question."""
    current: dict[tuple[str, str], Evaluation] = {}
    for item in evaluations:
        key = (item.assignment_id, item.direction)
        previous = current.get(key)
        if previous is None or item.version > previous.version:
            current[key] = item
    counts: dict[str, list[int]] = {}
    assignments: dict[str, set[str]] = {}
    for item in current.values():
        if item.status == "WITHDRAWN" or item.disputed:
            continue
        for question, answer in item.answers:
            if answer not in {"SI", "NO"}:
                continue
            tally = counts.setdefault(question, [0, 0])
            tally[0] += 1
            tally[1] += answer == "SI"
            assignments.setdefault(question, set()).add(item.assignment_id)
    rows = []
    for question in sorted(counts):
        n, yes = counts[question]
        distinct = len(assignments[question])
        eligible = n >= min_sample and distinct >= min_sample
        rows.append((question, n, yes, distinct, yes / n if eligible else None))
    return tuple(rows)


def build_trust_card(
    *, tenant_id: str, subject_type: str, subject_id: str, as_of: datetime,
    evidence: Iterable[EvidenceRecord] = (), proofs: Iterable[ProofSummary] = (),
    evaluations: Iterable[Evaluation] = (), min_sample: int = 5,
) -> TrustCard:
    """Build a limited, source-linked card without a global confidence score."""
    now = utc(as_of, "as_of")
    records = [row for row in evidence if row.tenant_id == tenant_id and row.subject_id == subject_id]
    claims: list[TrustClaim] = []
    for kind in ("DOCUMENT_REVIEW", "NORMATIVE_REFERENCE", "AUTHORIZED_REGISTRY"):
        selected = [row for row in records if row.kind == kind]
        valid = [row for row in selected if evidence_state(row, as_of=now) == "EVIDENCIA_REVISADA"]
        expired = [row for row in selected if evidence_state(row, as_of=now) == "EXPIRED"]
        status = "SUPPORTED" if valid else ("EXPIRED" if expired else "UNKNOWN")
        claims.append(TrustClaim(
            code=f"EVIDENCE_{kind}", label=f"Evidencia {kind.lower()}", status=status,
            evidence_ids=tuple(row.id for row in valid or expired),
            source_ids=tuple(row.source.id for row in valid or expired), as_of=now,
            limitations=tuple(sorted({limitation for row in selected for limitation in row.limitations})),
        ))
    proof_rows = [
        row for row in proofs
        if row.tenant_id == tenant_id
        and ((subject_type == "WORKER" and row.worker_id == subject_id)
             or (subject_type == "CONTRACTOR" and row.contractor_id == subject_id)
             or (subject_type == "FAENA" and row.faena_id == subject_id))
    ]
    verified = [row for row in proof_rows if row.status == "VERIFIED_BILATERAL"]
    disputed = [row for row in proof_rows if row.status == "DISPUTED"]
    claims.append(TrustClaim(
        code="PROOF_BILATERAL", label="Jornadas con prueba bilateral", status=("DISPUTED" if disputed and not verified else "SUPPORTED" if verified else "UNKNOWN"),
        evidence_ids=tuple(row.assignment_id for row in verified), as_of=now,
        limitations=("registro operacional, no certificacion legal",),
    ))
    relevant_evaluations = [
        row for row in evaluations
        if row.tenant_id == tenant_id and row.subject_id == subject_id
    ]
    aggregate = evaluation_aggregates(relevant_evaluations, min_sample=min_sample)
    for question, n, _yes, rate in aggregate:
        claims.append(TrustClaim(
            code=f"EVALUATION_{question}", label=f"Evaluacion {question}",
            status="SUPPORTED" if rate is not None else "INSUFFICIENT_SAMPLE", as_of=now,
            limitations=(f"n={n}", "declaracion voluntaria, no auditoria independiente"),
        ))
    return TrustCard(tenant_id, subject_type, subject_id, now, tuple(claims))
