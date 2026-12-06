"""Adaptador del Motor de Confianza (F09 evidencia, F13 Yunta Proof, F10 evaluación, F03 tarjeta y Croma)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.domain import policy
from yunta.engines import ensure_optimization_on_path
from yunta.engines.croma_adapter import CROMA_MANIFEST, CromaSourceAdapter
from yunta.services.common import emit, load_assignment

ensure_optimization_on_path()

from yunta_confianza import (  # noqa: E402
    ConfidenceConflict,
    Evaluation,
    EvidenceRecord,
    NormativeQuery,
    ProofEvent,
    ProofSummary,
    SourceRef,
    appeal_evidence,
    apply_proof_event,
    build_trust_card,
    correct_evidence,
    correct_proof,
    evaluation_aggregates,
    evidence_state,
    expiry_alerts,
    initial_proof,
)


from yunta.engines.evaluation_service import (
    appeal_evaluation,
    get_evaluation_aggregates,
    load_evaluations_for_subject as _load_evaluations_for_subject,
    parse_utc as _parse_utc,
    rectify_evaluation,
    submit_evaluation,
    tech_id as _tech_id,
    withdraw_evaluation,
)


def _source_from_dict(data: dict[str, Any]) -> SourceRef:
    return SourceRef(
        id=str(data["id"]),
        provider=str(data["provider"]),
        title=str(data["title"]),
        reference=str(data["reference"]),
        provenance=data["provenance"],
        retrieved_at=_parse_utc(data["retrieved_at"]),
        data_as_of=_parse_utc(data.get("data_as_of")),
        expires_at=_parse_utc(data.get("expires_at")),
        scope=str(data.get("scope", "")),
        version=str(data.get("version", "")),
        limitations=tuple(data.get("limitations", ())),
    )


def _source_to_dict(src: SourceRef) -> dict[str, Any]:
    return {
        "id": src.id,
        "provider": src.provider,
        "title": src.title,
        "reference": src.reference,
        "provenance": src.provenance,
        "retrieved_at": src.retrieved_at.isoformat(),
        "data_as_of": src.data_as_of.isoformat() if src.data_as_of else None,
        "expires_at": src.expires_at.isoformat() if src.expires_at else None,
        "scope": src.scope,
        "version": src.version,
        "limitations": list(src.limitations),
    }


def _evidence_from_row(row: sqlite3.Row) -> EvidenceRecord:
    return EvidenceRecord(
        id=str(row["id"]),
        tenant_id=str(row["tenant_id"]),
        subject_type=row["subject_type"],
        subject_id=str(row["subject_id"]),
        kind=row["kind"],
        status=row["status"],
        source=_source_from_dict(json.loads(row["source_json"])),
        purpose=str(row["purpose"]),
        summary=str(row["summary"]),
        reviewed_at=_parse_utc(row["reviewed_at"]),
        valid_from=_parse_utc(row["valid_from"]),
        valid_until=_parse_utc(row["valid_until"]),
        reviewer_ref=row["reviewer_ref"],
        limitations=tuple(json.loads(row["limitations_json"] or "[]")),
        version=int(row["version"]),
        supersedes_id=row["supersedes_id"],
    )


def _evidence_to_dict(record: EvidenceRecord, *, as_of: datetime) -> dict[str, Any]:
    return {
        "id": record.id,
        "tenant_id": record.tenant_id,
        "subject_type": record.subject_type,
        "subject_id": record.subject_id,
        "kind": record.kind,
        "status": record.status,
        "effective_status": evidence_state(record, as_of=as_of),
        "source": _source_to_dict(record.source),
        "purpose": record.purpose,
        "summary": record.summary,
        "reviewed_at": record.reviewed_at.isoformat() if record.reviewed_at else None,
        "valid_from": record.valid_from.isoformat() if record.valid_from else None,
        "valid_until": record.valid_until.isoformat() if record.valid_until else None,
        "reviewer_ref": record.reviewer_ref,
        "limitations": list(record.limitations),
        "version": record.version,
        "supersedes_id": record.supersedes_id,
    }


def _insert_evidence_row(conn: sqlite3.Connection, clock: Clock, record: EvidenceRecord) -> None:
    with write_tx(conn):
        conn.execute(
            "INSERT INTO evidence_records (id, tenant_id, subject_type, subject_id, kind, status, "
            "source_json, purpose, summary, reviewed_at, valid_from, valid_until, reviewer_ref, "
            "limitations_json, version, supersedes_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record.id,
                record.tenant_id,
                record.subject_type,
                record.subject_id,
                record.kind,
                record.status,
                json.dumps(_source_to_dict(record.source), ensure_ascii=False),
                record.purpose,
                record.summary,
                record.reviewed_at.isoformat() if record.reviewed_at else None,
                record.valid_from.isoformat() if record.valid_from else None,
                record.valid_until.isoformat() if record.valid_until else None,
                record.reviewer_ref,
                json.dumps(list(record.limitations), ensure_ascii=False),
                record.version,
                record.supersedes_id,
                iso(clock.now()),
            ),
        )


def create_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    subject_type: str,
    subject_id: str,
    kind: str,
    status: str,
    purpose: str,
    summary: str,
    source_provider: str,
    source_title: str,
    source_reference: str,
    source_provenance: str = "DECLARED",
    source_scope: str = "",
    source_data_as_of: datetime | None = None,
    source_version: str = "",
    source_expires_at: datetime | None = None,
    valid_from: datetime | None = None,
    valid_until: datetime | None = None,
    limitations: tuple[str, ...] = (),
) -> dict[str, Any]:
    now = clock.now().astimezone(timezone.utc)
    try:
        source = SourceRef(
            id=_tech_id("SRC-"),
            provider=source_provider,
            title=source_title,
            reference=source_reference,
            provenance=source_provenance,  # type: ignore[arg-type]
            retrieved_at=now,
            data_as_of=source_data_as_of.astimezone(timezone.utc) if source_data_as_of else now,
            expires_at=source_expires_at.astimezone(timezone.utc) if source_expires_at else None,
            scope=source_scope,
            version=source_version,
            limitations=limitations,
        )
        record = EvidenceRecord(
            id=_tech_id("EV-"),
            tenant_id=_tech_id("T", tenant_id),
            subject_type=subject_type,  # type: ignore[arg-type]
            subject_id=_tech_id("S", subject_id),
            kind=kind,  # type: ignore[arg-type]
            status=status,  # type: ignore[arg-type]
            source=source,
            purpose=purpose,
            summary=summary,
            reviewed_at=now if status == "EVIDENCIA_REVISADA" else None,
            valid_from=valid_from.astimezone(timezone.utc) if valid_from else None,
            valid_until=valid_until.astimezone(timezone.utc) if valid_until else None,
            reviewer_ref=actor_id if status == "EVIDENCIA_REVISADA" else None,
            limitations=limitations,
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Evidencia inválida", {"detalle": str(exc)}) from exc

    _insert_evidence_row(conn, clock, record)
    return _evidence_to_dict(record, as_of=now)


def list_evidence_with_alerts(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    subject_type: str,
    subject_id: str,
) -> dict[str, Any]:
    now = clock.now().astimezone(timezone.utc)
    norm_tenant = _tech_id("T", tenant_id)
    norm_subject = _tech_id("S", subject_id)
    rows = conn.execute(
        "SELECT * FROM evidence_records WHERE tenant_id = ? AND subject_type = ? AND subject_id = ? "
        "ORDER BY version, created_at",
        (norm_tenant, subject_type, norm_subject),
    ).fetchall()
    records = [_evidence_from_row(r) for r in rows]
    alerts = expiry_alerts(records, as_of=now)
    return {
        "tenant_id": norm_tenant,
        "subject_type": subject_type,
        "subject_id": norm_subject,
        "as_of": now.isoformat(),
        "records": [_evidence_to_dict(rec, as_of=now) for rec in records],
        "expiry_alerts": [{"evidence_id": eid, "days_threshold": days} for eid, days in alerts],
    }


def dashboard_document_alerts(conn, tenant_id: str, faena_ids: set[str], as_of: datetime) -> list[dict]:
    """Proyecta metadatos de vigencia de documentos de las faenas de la vista."""
    rows = conn.execute(
        "SELECT e.* FROM evidence_records e WHERE e.tenant_id = ? AND e.subject_type = 'FAENA' "
        "AND e.kind = 'DOCUMENT_REVIEW' AND NOT EXISTS "
        "(SELECT 1 FROM evidence_records n WHERE n.tenant_id = e.tenant_id AND n.supersedes_id = e.id) "
        "ORDER BY e.subject_id, e.id", (tenant_id,),
    )
    records = [_evidence_from_row(row) for row in rows if row["subject_id"] in faena_ids]
    thresholds: dict[str, list[int]] = {}
    for identifier, days in expiry_alerts(records, as_of=as_of):
        thresholds.setdefault(identifier, []).append(days)
    return [
        {"faena_id": record.subject_id, "evidence_id": record.id,
         "status": evidence_state(record, as_of=as_of), "days_thresholds": thresholds.get(record.id, [])}
        for record in records
        if record.id in thresholds or evidence_state(record, as_of=as_of) == "EXPIRED"
    ]


def correct_evidence_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    new_summary: str,
    reason: str,
    reviewer_ref: str,
) -> dict[str, Any]:
    norm_tenant = _tech_id("T", tenant_id)
    row = conn.execute(
        "SELECT * FROM evidence_records WHERE id = ? AND tenant_id = ?",
        (evidence_id, norm_tenant),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evidencia no encontrada", {"evidence_id": evidence_id})
    existing = _evidence_from_row(row)
    try:
        corrected = correct_evidence(
            existing, new_summary=new_summary, reason=reason, reviewer_ref=reviewer_ref
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Corrección inválida", {"detalle": str(exc)}) from exc
    _insert_evidence_row(conn, clock, corrected)
    return _evidence_to_dict(corrected, as_of=clock.now().astimezone(timezone.utc))


def appeal_evidence_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evidence_id: str,
    reason: str,
) -> dict[str, Any]:
    norm_tenant = _tech_id("T", tenant_id)
    row = conn.execute(
        "SELECT * FROM evidence_records WHERE id = ? AND tenant_id = ?",
        (evidence_id, norm_tenant),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evidencia no encontrada", {"evidence_id": evidence_id})
    existing = _evidence_from_row(row)
    try:
        appealed = appeal_evidence(existing, reason=reason)
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Apelación inválida", {"detalle": str(exc)}) from exc
    with write_tx(conn):
        conn.execute(
            "UPDATE evidence_records SET status = ?, limitations_json = ? WHERE id = ? AND tenant_id = ?",
            (
                appealed.status,
                json.dumps(list(appealed.limitations), ensure_ascii=False),
                appealed.id,
                norm_tenant,
            ),
        )
    return _evidence_to_dict(appealed, as_of=clock.now().astimezone(timezone.utc))


def _proof_from_row(row: sqlite3.Row) -> ProofSummary:
    return ProofSummary(
        assignment_id=_tech_id("A", str(row["assignment_id"])),
        tenant_id=_tech_id("T", str(row["tenant_id"])),
        status=row["status"],
        version=int(row["version"]),
        summary_version=int(row["summary_version"]),
        checkin_at=_parse_utc(row["checkin_at"]),
        checkout_at=_parse_utc(row["checkout_at"]),
        worker_ack=bool(row["worker_ack"]),
        contractor_ack=bool(row["contractor_ack"]),
        dispute_reason=row["dispute_reason"],
        provenance=row["provenance"],
        worker_id=_tech_id("W", str(row["worker_id"])) if row["worker_id"] else None,
        contractor_id=_tech_id("C", str(row["contractor_id"])) if row["contractor_id"] else None,
        faena_id=_tech_id("F", str(row["faena_id"])) if row["faena_id"] else None,
    )


def _proof_to_dict(summary: ProofSummary) -> dict[str, Any]:
    return {
        "assignment_id": summary.assignment_id,
        "tenant_id": summary.tenant_id,
        "worker_id": summary.worker_id,
        "contractor_id": summary.contractor_id,
        "faena_id": summary.faena_id,
        "status": summary.status,
        "version": summary.version,
        "summary_version": summary.summary_version,
        "checkin_at": summary.checkin_at.isoformat() if summary.checkin_at else None,
        "checkout_at": summary.checkout_at.isoformat() if summary.checkout_at else None,
        "worker_ack": summary.worker_ack,
        "contractor_ack": summary.contractor_ack,
        "dispute_reason": summary.dispute_reason,
        "provenance": summary.provenance,
    }


def _load_or_hydrate_proof(conn: sqlite3.Connection, clock: Clock, tenant_id: str, assignment_id: str) -> ProofSummary:
    norm_tenant = _tech_id("T", tenant_id)
    norm_asg = _tech_id("A", assignment_id)
    row = conn.execute(
        "SELECT * FROM proof_summaries WHERE assignment_id = ? AND tenant_id = ?",
        (assignment_id, tenant_id),
    ).fetchone()
    if row is not None:
        return _proof_from_row(row)

    asg = load_assignment(conn, assignment_id)
    if str(asg["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    faena_row = conn.execute(
        "SELECT contractor_id FROM faenas WHERE id = ?", (asg["faena_id"],)
    ).fetchone()
    contractor_id = _tech_id("C", str(faena_row["contractor_id"])) if faena_row else None

    summary = ProofSummary(
        assignment_id=norm_asg,
        tenant_id=norm_tenant,
        status="PENDING_CHECKIN",
        version=1,
        summary_version=1,
        worker_id=_tech_id("W", str(asg["worker_id"])),
        contractor_id=contractor_id,
        faena_id=_tech_id("F", str(asg["faena_id"])),
    )

    # F13 reutiliza las llegadas (arrivals) del Core como insumo inicial.
    arrival = conn.execute(
        "SELECT client_occurred_at, server_recorded_at FROM arrivals WHERE assignment_id = ? AND tenant_id = ?",
        (assignment_id, tenant_id),
    ).fetchone()
    if arrival is not None:
        checkin_evt = ProofEvent(
            id=_tech_id("PE-"),
            tenant_id=norm_tenant,
            assignment_id=norm_asg,
            actor="WORKER",
            kind="CHECKIN",
            occurred_at=_parse_utc(str(arrival["client_occurred_at"])),
            recorded_at=_parse_utc(str(arrival["server_recorded_at"])),
        )
        summary = apply_proof_event(summary, checkin_evt)

    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT OR IGNORE INTO proof_summaries (assignment_id, tenant_id, worker_id, contractor_id, "
            "faena_id, status, version, summary_version, checkin_at, checkout_at, worker_ack, "
            "contractor_ack, dispute_reason, provenance, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                assignment_id,
                tenant_id,
                str(asg["worker_id"]),
                str(faena_row["contractor_id"]) if faena_row else None,
                str(asg["faena_id"]),
                summary.status,
                summary.version,
                summary.summary_version,
                summary.checkin_at.isoformat() if summary.checkin_at else None,
                summary.checkout_at.isoformat() if summary.checkout_at else None,
                int(summary.worker_ack),
                int(summary.contractor_ack),
                summary.dispute_reason,
                summary.provenance,
                iso(clock.now()),
            ),
        )
    stored = conn.execute(
        "SELECT * FROM proof_summaries WHERE assignment_id = ? AND tenant_id = ?",
        (assignment_id, tenant_id),
    ).fetchone()
    return _proof_from_row(stored)


def get_proof_summary(conn: sqlite3.Connection, clock: Clock, tenant_id: str, assignment_id: str) -> dict[str, Any]:
    summary = _load_or_hydrate_proof(conn, clock, tenant_id, assignment_id)
    return _proof_to_dict(summary)


def assert_proof_access(
    conn: sqlite3.Connection,
    *,
    tenant_id: str,
    assignment_id: str,
    actor_role: str,
    actor_id: str | None,
) -> None:
    """Enforce tenant isolation and effective assignment participation for Proof reads/writes."""
    row = load_assignment(conn, assignment_id)
    if str(row["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    if actor_role in {"SYSTEM", "REVIEWER"}:
        return
    if actor_role == "WORKER" and actor_id != str(row["worker_id"]):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador participante puede consultar esta jornada")
    owner = conn.execute("SELECT contractor_id FROM faenas WHERE id = ?", (row["faena_id"],)).fetchone()
    if actor_role == "CONTRACTOR" and (owner is None or actor_id != str(owner["contractor_id"])):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista participante puede consultar esta jornada")


def record_proof_event(conn: sqlite3.Connection, clock: Clock, **event) -> dict[str, Any]:
    with write_tx(conn, allow_nested=True):
        return _record_proof_event(conn, clock, **event)


def _record_proof_event(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    actor: str,
    actor_id: str | None = None,
    kind: str,
    occurred_at: datetime | None = None,
    summary_version: int | None = None,
    client_event_id: str | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    asg_check = load_assignment(conn, assignment_id)
    if str(asg_check["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    faena_owner = conn.execute(
        "SELECT contractor_id FROM faenas WHERE id = ?", (asg_check["faena_id"],)
    ).fetchone()
    if actor == "WORKER":
        if actor_id and actor_id != str(asg_check["worker_id"]):
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador titular puede registrar este evento Proof")
        if kind == "CONTRACTOR_ACK":
            raise YuntaError(ErrorCode.FORBIDDEN, "El trabajador no puede confirmar por el contratista")
    elif actor == "CONTRACTOR":
        if actor_id and faena_owner and actor_id != str(faena_owner["contractor_id"]):
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista dueño de la faena puede registrar este evento")
        if kind == "WORKER_ACK":
            raise YuntaError(ErrorCode.FORBIDDEN, "El contratista no puede confirmar en nombre del trabajador")

    now = clock.now().astimezone(timezone.utc)
    if client_event_id:
        existing_evt = conn.execute(
            "SELECT assignment_id, actor, kind FROM proof_events WHERE tenant_id = ? AND client_event_id = ?",
            (tenant_id, client_event_id),
        ).fetchone()
        if existing_evt is not None:
            if (existing_evt["assignment_id"], existing_evt["actor"], existing_evt["kind"]) != (
                assignment_id, actor, kind
            ):
                raise YuntaError(ErrorCode.CONFLICT, "Identificador de evento de Proof ya utilizado")
            return get_proof_summary(conn, clock, tenant_id, assignment_id)

    summary = _load_or_hydrate_proof(conn, clock, tenant_id, assignment_id)
    if summary.status == "DISPUTED" and kind != "DISPUTE":
        raise YuntaError(ErrorCode.CONFLICT, "La jornada está en disputa")
    occ = occurred_at.astimezone(timezone.utc) if occurred_at else now
    try:
        event = ProofEvent(
            id=_tech_id("PE-"),
            tenant_id=summary.tenant_id,
            assignment_id=summary.assignment_id,
            actor=actor,  # type: ignore[arg-type]
            kind=kind,  # type: ignore[arg-type]
            occurred_at=occ,
            recorded_at=now,
            summary_version=summary_version,
            client_event_id=client_event_id,
            reason=reason,
        )
        updated = apply_proof_event(summary, event)
    except (ConfidenceConflict, ValueError) as exc:
        raise YuntaError(ErrorCode.CONFLICT, "Conflicto de estado en Proof", {"detalle": str(exc)}) from exc

    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO proof_events (id, tenant_id, assignment_id, actor, kind, occurred_at, recorded_at, "
            "summary_version, client_event_id, reason, provenance) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event.id,
                tenant_id,
                assignment_id,
                actor,
                kind,
                event.occurred_at.isoformat(),
                event.recorded_at.isoformat(),
                summary_version,
                client_event_id,
                reason,
                event.provenance,
            ),
        )
        conn.execute(
            "UPDATE proof_summaries SET status = ?, version = ?, summary_version = ?, checkin_at = ?, "
            "checkout_at = ?, worker_ack = ?, contractor_ack = ?, dispute_reason = ?, updated_at = ? "
            "WHERE assignment_id = ? AND tenant_id = ?",
            (
                updated.status,
                updated.version,
                updated.summary_version,
                updated.checkin_at.isoformat() if updated.checkin_at else None,
                updated.checkout_at.isoformat() if updated.checkout_at else None,
                int(updated.worker_ack),
                int(updated.contractor_ack),
                updated.dispute_reason,
                iso(now),
                assignment_id,
                tenant_id,
            ),
        )
        if updated.status == "VERIFIED_BILATERAL":
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.PROOF_VERIFIED_BILATERAL,
                aggregate_id=assignment_id,
                aggregate_version=updated.version,
                actor_type=ActorType.WORKER if actor == "WORKER" else ActorType.CONTRACTOR,
                actor_id=actor_id or actor,
                data={"summary_version": updated.summary_version},
            )
    return _proof_to_dict(updated)


def correct_proof_record(conn: sqlite3.Connection, clock: Clock, **correction) -> dict[str, Any]:
    with write_tx(conn, allow_nested=True):
        return _correct_proof_record(conn, clock, **correction)


def _correct_proof_record(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    actor: str,
    reason: str,
) -> dict[str, Any]:
    """Registra una corrección versionada de Proof (incrementa summary_version y limpia ACKs previos)."""
    summary = _load_or_hydrate_proof(conn, clock, tenant_id, assignment_id)
    now = clock.now().astimezone(timezone.utc)
    try:
        corrected = correct_proof(summary, reason=reason)
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Corrección de Proof inválida", {"detalle": str(exc)}) from exc

    evt_id = _tech_id("PE-")
    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO proof_events (id, tenant_id, assignment_id, actor, kind, occurred_at, recorded_at, "
            "summary_version, client_event_id, reason, provenance) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                evt_id,
                tenant_id,
                assignment_id,
                actor,
                "DISPUTE",
                now.isoformat(),
                now.isoformat(),
                corrected.summary_version,
                None,
                f"[CORRECCION] {reason.strip()}",
                corrected.provenance,
            ),
        )
        conn.execute(
            "UPDATE proof_summaries SET status = ?, version = ?, summary_version = ?, "
            "worker_ack = 0, contractor_ack = 0, dispute_reason = ?, updated_at = ? "
            "WHERE assignment_id = ? AND tenant_id = ?",
            (
                corrected.status,
                corrected.version,
                corrected.summary_version,
                corrected.dispute_reason,
                iso(now),
                assignment_id,
                tenant_id,
            ),
        )
    return _proof_to_dict(corrected)


def list_proof_events(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
) -> dict[str, Any]:
    summary = get_proof_summary(conn, clock, tenant_id, assignment_id)
    rows = conn.execute(
        "SELECT id, actor, kind, occurred_at, recorded_at, summary_version, client_event_id, reason, provenance "
        "FROM proof_events WHERE tenant_id = ? AND assignment_id = ? ORDER BY recorded_at, id",
        (tenant_id, assignment_id),
    ).fetchall()
    return {
        "tenant_id": tenant_id,
        "assignment_id": assignment_id,
        "summary": summary,
        "events": [
            {
                "id": str(r["id"]),
                "actor": str(r["actor"]),
                "kind": str(r["kind"]),
                "occurred_at": str(r["occurred_at"]),
                "recorded_at": str(r["recorded_at"]),
                "summary_version": r["summary_version"],
                "client_event_id": r["client_event_id"],
                "reason": r["reason"],
                "provenance": str(r["provenance"]),
            }
            for r in rows
        ],
    }


def get_trust_card(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    subject_type: str,
    subject_id: str,
    min_sample: int = 5,
    enforced_min_sample: int = 5,
) -> dict[str, Any]:
    effective_min = max(int(enforced_min_sample), int(min_sample))
    now = clock.now().astimezone(timezone.utc)
    norm_tenant = _tech_id("T", tenant_id)
    norm_subject = _tech_id("S", subject_id)

    ev_rows = conn.execute(
        "SELECT * FROM evidence_records WHERE tenant_id = ? AND subject_type = ? AND subject_id = ?",
        (norm_tenant, subject_type, norm_subject),
    ).fetchall()
    evidence = [_evidence_from_row(r) for r in ev_rows]

    proof_rows = conn.execute(
        "SELECT * FROM proof_summaries WHERE tenant_id = ?",
        (tenant_id,),
    ).fetchall()
    proofs: list[ProofSummary] = []
    for r in proof_rows:
        proofs.append(
            ProofSummary(
                assignment_id=_tech_id("A", str(r["assignment_id"])),
                tenant_id=norm_tenant,
                status=r["status"],
                version=int(r["version"]),
                summary_version=int(r["summary_version"]),
                checkin_at=_parse_utc(r["checkin_at"]),
                checkout_at=_parse_utc(r["checkout_at"]),
                worker_ack=bool(r["worker_ack"]),
                contractor_ack=bool(r["contractor_ack"]),
                dispute_reason=r["dispute_reason"],
                provenance=r["provenance"],
                worker_id=_tech_id("S", str(r["worker_id"])) if r["worker_id"] else None,
                contractor_id=_tech_id("S", str(r["contractor_id"])) if r["contractor_id"] else None,
                faena_id=_tech_id("S", str(r["faena_id"])) if r["faena_id"] else None,
            )
        )

    evals = _load_evaluations_for_subject(conn, tenant_id, subject_id)
    card = build_trust_card(
        tenant_id=norm_tenant,
        subject_type=subject_type,
        subject_id=norm_subject,
        as_of=now,
        evidence=evidence,
        proofs=proofs,
        evaluations=evals,
        min_sample=effective_min,
    )
    return {
        "tenant_id": tenant_id,
        "subject_type": subject_type,
        "subject_id": subject_id,
        "as_of": card.as_of.isoformat(),
        "version": card.version,
        "has_global_score": False,
        "claims": [
            {
                "code": c.code,
                "label": c.label,
                "status": c.status,
                "evidence_ids": list(c.evidence_ids),
                "source_ids": list(c.source_ids),
                "as_of": c.as_of.isoformat() if c.as_of else None,
                "limitations": list(c.limitations),
            }
            for c in card.claims
        ],
    }


__all__ = ["CROMA_MANIFEST", "CromaSourceAdapter"]
