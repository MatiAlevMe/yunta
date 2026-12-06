"""Pure state transitions and projections for confidence features."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta

from .contracts import (
    EvidenceRecord, Evaluation, ProofEvent, ProofSummary, TrustCard, TrustClaim,
    utc,
)


class ConfidenceConflict(ValueError):
    """The proposed event cannot be applied to the current immutable state."""


def evidence_state(evidence: EvidenceRecord, *, as_of: datetime) -> str:
    """Project validity without silently changing the stored review decision."""
    now = utc(as_of, "as_of")
    if evidence.status == "EVIDENCIA_REVISADA" and evidence.valid_until is not None and now >= evidence.valid_until:
        return "EXPIRED"
    return evidence.status


def expiry_alerts(
    evidence: Iterable[EvidenceRecord], *, as_of: datetime, thresholds: tuple[int, ...] = (30, 14, 7),
) -> tuple[tuple[str, int], ...]:
    """Return stable, deduplicated alerts in days before expiry."""
    now = utc(as_of, "as_of")
    if any(type(day) is not int or day < 0 for day in thresholds):
        raise ValueError("alert thresholds must be nonnegative integers")
    alerts: set[tuple[str, int]] = set()
    for record in evidence:
        if record.valid_until is None or record.valid_until <= now:
            continue
        remaining = (record.valid_until - now).total_seconds() / 86400
        for day in thresholds:
            if remaining <= day:
                alerts.add((record.id, day))
    return tuple(sorted(alerts, key=lambda item: (item[0], -item[1])))


def correct_evidence(
    evidence: EvidenceRecord, *, new_summary: str, reason: str, reviewer_ref: str,
) -> EvidenceRecord:
    """Create a new evidence version while retaining the prior record."""
    if not reason.strip() or not reviewer_ref.strip():
        raise ValueError("correction reason and reviewer are required")
    if not new_summary.strip():
        raise ValueError("corrected summary is required")
    return replace(
        evidence,
        id=f"{evidence.id}-V{evidence.version + 1}",
        summary=new_summary.strip(),
        reviewer_ref=reviewer_ref,
        version=evidence.version + 1,
        supersedes_id=evidence.id,
        status="REQUIERE_ACLARACION",
    )


def appeal_evidence(evidence: EvidenceRecord, *, reason: str) -> EvidenceRecord:
    if not reason.strip():
        raise ValueError("appeal reason is required")
    return replace(evidence, status="REQUIERE_ACLARACION", limitations=evidence.limitations + ("APPEAL_PENDING",))


def initial_proof(assignment_id: str, tenant_id: str) -> ProofSummary:
    return ProofSummary(assignment_id, tenant_id, "PENDING_CHECKIN", 1, 1)


def apply_proof_event(summary: ProofSummary, event: ProofEvent) -> ProofSummary:
    """Apply one event with monotonic versions and same-version bilateral ACKs."""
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
        if (event.kind == "WORKER_ACK" and summary.worker_ack) or (
                event.kind == "CONTRACTOR_ACK" and summary.contractor_ack):
            return summary
        worker = summary.worker_ack or event.kind == "WORKER_ACK"
        contractor = summary.contractor_ack or event.kind == "CONTRACTOR_ACK"
        status = "VERIFIED_BILATERAL" if worker and contractor else "AWAITING_ACK"
        return replace(summary, status=status, worker_ack=worker, contractor_ack=contractor, version=summary.version + 1)
    if event.kind == "DISPUTE":
        if not event.reason:
            raise ConfidenceConflict("dispute requires a reason")
        return replace(summary, status="DISPUTED", dispute_reason=event.reason, version=summary.version + 1)
    raise ConfidenceConflict("unsupported proof event")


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
    for item in current.values():
        if item.status == "WITHDRAWN" or item.disputed:
            continue
        for question, answer in item.answers:
            if answer not in {"SI", "NO"}:
                continue
            tally = counts.setdefault(question, [0, 0])
            tally[0] += 1
            tally[1] += answer == "SI"
    result = []
    for question in sorted(counts):
        n, yes = counts[question]
        result.append((question, n, yes, yes / n if n >= min_sample else None))
    return tuple(result)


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
