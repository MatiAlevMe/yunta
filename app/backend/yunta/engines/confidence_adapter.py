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
    assess_clock,
    apply_proof_event,
    build_trust_card,
    codes_match,
    correct_proof,
    evaluation_aggregates,
    evidence_state,
    expiry_alerts,
    generate_proof_code,
    hash_event_payload,
    initial_proof,
    resolve_dispute,
    summarize_proof,
)


from yunta.engines.evaluation_service import (
    appeal_evaluation,
    get_evaluation_aggregates,
    load_evaluations_for_subject as _load_evaluations_for_subject,
    parse_utc as _parse_utc,
    rectify_evaluation,
    resolve_evaluation_appeal,
    submit_evaluation,
    tech_id as _tech_id,
    withdraw_evaluation,
)
from yunta.engines import evidence_service as _evidence


# --- Evidencia F09 delegada a `evidence_service` (tipos, solicitud, revisión, corrección,
# apelación, revocación, alertas deduplicadas e historial). Se conservan los nombres públicos
# anteriores para no romper contratos existentes.

create_evidence = _evidence.create_evidence
request_evidence = _evidence.request_evidence
review_evidence = _evidence.review_evidence
list_evidence_with_alerts = _evidence.list_evidence_with_alerts
correct_evidence_record = _evidence.correct_evidence_record
appeal_evidence_record = _evidence.appeal_evidence_record
revoke_evidence_record = _evidence.revoke_evidence_record
list_evidence_history = _evidence.list_evidence_history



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


def _proof_to_dict(summary: ProofSummary, *, next_action: str | None = None) -> dict[str, Any]:
    return {
        "assignment_id": summary.assignment_id,
        "tenant_id": summary.tenant_id,
        "worker_id": summary.worker_id,
        "contractor_id": summary.contractor_id,
        "faena_id": summary.faena_id,
        "status": summary.status,
        "version": summary.version,
        "summary_version": summary.summary_version,
        "summary_hash": summarize_proof(summary),
        "checkin_at": summary.checkin_at.isoformat() if summary.checkin_at else None,
        "checkout_at": summary.checkout_at.isoformat() if summary.checkout_at else None,
        "arrived": summary.checkin_at is not None,
        "completed_bilateral": summary.status == "VERIFIED_BILATERAL",
        "worker_ack": summary.worker_ack,
        "contractor_ack": summary.contractor_ack,
        "acks_same_version": summary.worker_ack and summary.contractor_ack,
        "dispute_reason": summary.dispute_reason,
        "provenance": summary.provenance,
        "next_action": next_action or _next_proof_action(summary),
        "is_journey_completed": summary.status == "VERIFIED_BILATERAL",
        "arrival_is_not_completion": True,
    }


def _next_proof_action(summary: ProofSummary) -> str:
    if summary.checkin_at is None:
        return "REGISTER_CHECKIN"
    if summary.checkout_at is None:
        return "REGISTER_CHECKOUT"
    if summary.status == "DISPUTED":
        return "AWAITING_REVIEW"
    if summary.worker_ack and summary.contractor_ack:
        return "DONE"
    if not summary.worker_ack:
        return "WORKER_ACK_PENDING"
    return "CONTRACTOR_ACK_PENDING"


# Estados de asignación que permiten abrir un Proof válido (cupo confirmado), además de ASISTIO.
_PROOF_ELIGIBLE_STATES = frozenset({"CONFIRMADA", "ASISTIO"})


def _assert_assignment_allows_proof(asg: sqlite3.Row) -> None:
    """No existe Proof para asignaciones no confirmadas ni canceladas (F13/Y03)."""
    state = str(asg["state"])
    if state in {"CANCELADA", "RECHAZADA", "EXPIRADA", "NO_ASISTIO"}:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "No se puede crear un Proof válido para esta asignación",
            {"assignment_state": state, "reason_code": "ASSIGNMENT_NOT_PROOF_ELIGIBLE"},
        )
    if state not in _PROOF_ELIGIBLE_STATES:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "Solo una asignación confirmada admite Yunta Proof",
            {"assignment_state": state, "reason_code": "ASSIGNMENT_NOT_CONFIRMED"},
        )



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
    _assert_assignment_allows_proof(asg)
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


def _event_payload(kind: str, occurred_at: datetime | None, summary_version: int | None,
                   reason: str | None, code_id: str | None) -> dict[str, Any]:
    return {
        "kind": kind,
        "occurred_at": occurred_at.astimezone(timezone.utc).isoformat() if occurred_at else None,
        "summary_version": summary_version,
        "reason": reason,
        "code_id": code_id,
    }


def record_proof_event(conn: sqlite3.Connection, clock: Clock, **event) -> dict[str, Any]:
    with write_tx(conn, allow_nested=True):
        try:
            return _record_proof_event(conn, clock, **event)
        except YuntaError as exc:
            if exc.details.get("reason_code") != "PROOF_CODE_MISMATCH":
                raise
            mismatch = exc
    raise mismatch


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
    code: str | None = None,
    code_id: str | None = None,
) -> dict[str, Any]:
    asg_check = load_assignment(conn, assignment_id)
    if str(asg_check["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    _assert_assignment_allows_proof(asg_check)
    faena_owner = conn.execute(
        "SELECT contractor_id, start_at, end_at FROM faenas WHERE id = ?", (asg_check["faena_id"],)
    ).fetchone()
    if actor == "WORKER":
        if actor_id and actor_id != str(asg_check["worker_id"]):
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador titular puede registrar este evento Proof")
        if kind in {"CONTRACTOR_ACK"}:
            raise YuntaError(ErrorCode.FORBIDDEN, "El trabajador no puede confirmar por el contratista")
    elif actor == "CONTRACTOR":
        if actor_id and faena_owner and actor_id != str(faena_owner["contractor_id"]):
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista dueño de la faena puede registrar este evento")
        if kind in {"WORKER_ACK"}:
            raise YuntaError(ErrorCode.FORBIDDEN, "El contratista no puede confirmar en nombre del trabajador")
    else:
        raise YuntaError(ErrorCode.FORBIDDEN, "Actor Proof no permitido")

    now = clock.now().astimezone(timezone.utc)
    payload_hash = hash_event_payload(_event_payload(kind, occurred_at, summary_version, reason, code_id))

    # Replay con ``client_event_id``: mismo payload responde el mismo resultado; payload distinto
    # es conflicto explícito (F13/Y05). Nunca se sobreescribe un evento existente.
    if client_event_id:
        existing_evt = conn.execute(
            "SELECT id, payload_hash, assignment_id, kind FROM proof_events WHERE tenant_id = ? AND client_event_id = ?",
            (tenant_id, client_event_id),
        ).fetchone()
        if existing_evt is not None:
            same_payload = (
                existing_evt["payload_hash"] == payload_hash
                and str(existing_evt["assignment_id"]) == assignment_id
                and str(existing_evt["kind"]) == kind
            )
            if not same_payload:
                raise YuntaError(
                    ErrorCode.CONFLICT,
                    "El client_event_id ya fue usado con otro payload",
                    {"reason_code": "EVENT_ID_PAYLOAD_CONFLICT", "client_event_id": client_event_id},
                )
            return get_proof_summary(conn, clock, tenant_id, assignment_id)

    summary = _load_or_hydrate_proof(conn, clock, tenant_id, assignment_id)
    occ = occurred_at.astimezone(timezone.utc) if occurred_at else now

    # Validación de reloj declarado (F16): nunca bloquea en silencio; marca revisión.
    clock_check = assess_clock(
        occurred_at_device=occurred_at,
        recorded_at_server=now,
        window_start=_parse_utc(faena_owner["start_at"]) if faena_owner else None,
        window_end=_parse_utc(faena_owner["end_at"]) if faena_owner else None,
    )
    if not clock_check["accepted"]:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "El timestamp del dispositivo es imposible respecto al servidor",
            {"reason_code": clock_check["reason"]},
        )

    # Check-in por código: si se exige código y no coincide, rechazo sin filtrar.
    validated_code_id = code_id
    if code is not None and kind == "CHECKIN":
        validated_code_id = _validate_proof_code(conn, clock, tenant_id, assignment_id, code)

    if kind in {"WORKER_ACK", "CONTRACTOR_ACK"} and summary_version is None:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "El ACK debe declarar summary_version de la versión aceptada",
            {"reason_code": "ACK_VERSION_REQUIRED", "current_summary_version": summary.summary_version},
        )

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

    was_verified = summary.status == "VERIFIED_BILATERAL"
    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO proof_events (id, tenant_id, assignment_id, actor, kind, occurred_at, recorded_at, "
            "summary_version, client_event_id, reason, provenance, payload_hash, actor_id, code_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
                payload_hash,
                actor_id,
                validated_code_id if kind in {"CHECKIN", "CHECKOUT"} else None,
            ),
        )
        _persist_proof(conn, clock, tenant_id, assignment_id, updated)
        if kind in {"CHECKIN", "CHECKOUT"} and validated_code_id is not None:
            consumed = conn.execute(
                "UPDATE proof_codes SET redeemed_at = ? WHERE id = ? AND tenant_id = ? AND assignment_id = ? "
                "AND revoked_at IS NULL AND redeemed_at IS NULL",
                (iso(now), validated_code_id, tenant_id, assignment_id),
            )
            if consumed.rowcount != 1:
                raise YuntaError(ErrorCode.CONFLICT, "El código Proof ya no está vigente")
        if updated.status == "VERIFIED_BILATERAL" and not was_verified:
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.PROOF_VERIFIED_BILATERAL,
                aggregate_id=assignment_id,
                aggregate_version=updated.version,
                actor_type=ActorType.WORKER if actor == "WORKER" else ActorType.CONTRACTOR,
                actor_id=actor_id or actor,
                data={"summary_version": updated.summary_version, "summary_hash": summarize_proof(updated)},
            )
    return _proof_to_dict(updated) | {"clock_review": clock_check["requires_review"], "clock_reason": clock_check["reason"]}


def _persist_proof(conn: sqlite3.Connection, clock: Clock, tenant_id: str, assignment_id: str, summary: ProofSummary) -> None:
    conn.execute(
        "UPDATE proof_summaries SET status = ?, version = ?, summary_version = ?, checkin_at = ?, "
        "checkout_at = ?, worker_ack = ?, contractor_ack = ?, dispute_reason = ?, updated_at = ? "
        "WHERE assignment_id = ? AND tenant_id = ?",
        (
            summary.status,
            summary.version,
            summary.summary_version,
            summary.checkin_at.isoformat() if summary.checkin_at else None,
            summary.checkout_at.isoformat() if summary.checkout_at else None,
            int(summary.worker_ack),
            int(summary.contractor_ack),
            summary.dispute_reason,
            iso(clock.now()),
            assignment_id,
            tenant_id,
        ),
    )


def resolve_proof_dispute(conn: sqlite3.Connection, clock: Clock, **resolution) -> dict[str, Any]:
    with write_tx(conn, allow_nested=True):
        return _resolve_proof_dispute(conn, clock, **resolution)


def _resolve_proof_dispute(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    reviewer_ref: str,
    reason: str,
    new_checkin: datetime | None = None,
    new_checkout: datetime | None = None,
) -> dict[str, Any]:
    """Revisor autorizado corrige una jornada disputada; requiere nuevo ACK bilateral."""
    summary = _load_or_hydrate_proof(conn, clock, tenant_id, assignment_id)
    now = clock.now().astimezone(timezone.utc)
    try:
        resolved = resolve_dispute(
            summary, reason=reason, new_checkin=new_checkin, new_checkout=new_checkout
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.INVALID_STATE, "Resolución de disputa inválida", {"detalle": str(exc)}) from exc
    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO proof_events (id, tenant_id, assignment_id, actor, kind, occurred_at, recorded_at, "
            "summary_version, client_event_id, reason, provenance, payload_hash, actor_id, code_id) "
            "VALUES (?, ?, ?, 'CONTRACTOR', 'DISPUTE', ?, ?, ?, NULL, ?, ?, ?, ?, NULL)",
            (
                _tech_id("PE-"),
                tenant_id,
                assignment_id,
                now.isoformat(),
                now.isoformat(),
                resolved.summary_version,
                f"[RESOLUCION] {reason.strip()}",
                resolved.provenance,
                hash_event_payload({"resolve": reason, "summary_version": resolved.summary_version}),
                reviewer_ref,
            ),
        )
        _persist_proof(conn, clock, tenant_id, assignment_id, resolved)
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.PROOF_DISPUTE_RESOLVED,
            aggregate_id=assignment_id,
            aggregate_version=resolved.version,
            actor_type=ActorType.REVIEWER,
            actor_id=reviewer_ref,
            data={"summary_version": resolved.summary_version, "reason": reason.strip()},
        )
    return _proof_to_dict(resolved)


def issue_proof_code(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    worker_id: str,
    issued_by: str,
    ttl_hours: int = 24,
) -> dict[str, Any]:
    """Emite un código opaco para el trabajador confirmado; el token se retorna una sola vez."""
    asg = load_assignment(conn, assignment_id)
    if str(asg["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    _assert_assignment_allows_proof(asg)
    if str(asg["worker_id"]) != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "El código solo se emite al trabajador confirmado")
    now = clock.now().astimezone(timezone.utc)
    from datetime import timedelta as _td

    generated = generate_proof_code(now=now, ttl=_td(hours=max(1, min(int(ttl_hours), 72))))
    with write_tx(conn):
        # Revoca códigos vigentes anteriores para una sola posesión a la vez.
        conn.execute(
            "UPDATE proof_codes SET revoked_at = ? WHERE tenant_id = ? AND assignment_id = ? "
            "AND event_kind IS NULL AND redeemed_at IS NULL AND revoked_at IS NULL",
            (iso(now), tenant_id, assignment_id),
        )
        conn.execute(
            "INSERT INTO proof_codes (id, tenant_id, assignment_id, code_hash, code_prefix, issued_to, "
            "issued_by, issued_at, expires_at, redeemed_at, attempts, revoked_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, NULL)",
            (
                _tech_id("PC-"),
                tenant_id,
                assignment_id,
                generated["code_hash"],
                generated["code_prefix"],
                worker_id,
                issued_by,
                iso(generated["issued_at"]),
                iso(generated["expires_at"]),
            ),
        )
    return {
        "assignment_id": assignment_id,
        "code": generated["token"],
        "code_prefix": generated["code_prefix"],
        "expires_at": generated["expires_at"].isoformat(),
        "note": "Guarda el código solo hasta confirmar la llegada; no se persiste en claro.",
    }


def _validate_proof_code(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    assignment_id: str,
    code: str,
) -> str:
    now = clock.now().astimezone(timezone.utc)
    row = conn.execute(
        "SELECT * FROM proof_codes WHERE tenant_id = ? AND assignment_id = ? "
        "AND revoked_at IS NULL AND event_kind IS NULL "
        "ORDER BY issued_at DESC",
        (tenant_id, assignment_id),
    ).fetchone()
    if row is None:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "No hay código válido para esta asignación; usa revisión manual autorizada.",
            {"reason_code": "NO_PROOF_CODE", "manual_review_available": True},
        )
    if not codes_match(code, str(row["code_hash"])):
        conn.execute("UPDATE proof_codes SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
        raise YuntaError(ErrorCode.FORBIDDEN, "Código de llegada inválido", {"reason_code": "PROOF_CODE_MISMATCH"})
    if row["redeemed_at"] is not None:
        raise YuntaError(ErrorCode.CONFLICT, "El código ya fue usado", {"reason_code": "PROOF_CODE_ALREADY_REDEEMED"})
    expires_at = _parse_utc(str(row["expires_at"]))
    if expires_at is not None and now >= expires_at:
        raise YuntaError(ErrorCode.INVALID_STATE, "El código de llegada expiró", {"reason_code": "PROOF_CODE_EXPIRED"})
    return str(row["id"])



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
    was_verified = summary.status == "VERIFIED_BILATERAL"
    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO proof_events (id, tenant_id, assignment_id, actor, kind, occurred_at, recorded_at, "
            "summary_version, client_event_id, reason, provenance, payload_hash, actor_id, code_id) "
            "VALUES (?, ?, ?, ?, 'DISPUTE', ?, ?, ?, NULL, ?, ?, ?, ?, NULL)",
            (
                evt_id,
                tenant_id,
                assignment_id,
                actor,
                now.isoformat(),
                now.isoformat(),
                corrected.summary_version,
                f"[CORRECCION] {reason.strip()}",
                corrected.provenance,
                hash_event_payload({"correct": reason, "summary_version": corrected.summary_version}),
                None,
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
        # Si la jornada estaba verificada, el cambio material emite una reversión proyectada.
        if was_verified:
            emit(
                conn,
                clock,
                tenant_id=tenant_id,
                event_type=EventType.PROOF_CORRECTED,
                aggregate_id=assignment_id,
                aggregate_version=corrected.version,
                actor_type=ActorType.WORKER if actor == "WORKER" else ActorType.CONTRACTOR,
                actor_id=actor,
                data={"reverts_verified": True, "summary_version": corrected.summary_version},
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
        "SELECT id, actor, actor_id, kind, occurred_at, recorded_at, summary_version, client_event_id, "
        "reason, provenance, code_id FROM proof_events WHERE tenant_id = ? AND assignment_id = ? "
        "ORDER BY recorded_at, id",
        (tenant_id, assignment_id),
    ).fetchall()
    return {
        "tenant_id": tenant_id,
        "assignment_id": assignment_id,
        "summary": summary,
        "immutable": True,
        "events": [
            {
                "id": str(r["id"]),
                "actor": str(r["actor"]),
                "actor_id": r["actor_id"],
                "kind": str(r["kind"]),
                "occurred_at": str(r["occurred_at"]),
                "recorded_at": str(r["recorded_at"]),
                "summary_version": r["summary_version"],
                "client_event_id": r["client_event_id"],
                "code_id": r["code_id"],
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
    evidence = [_evidence._evidence_from_row(r) for r in ev_rows]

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


__all__ = [
    "CROMA_MANIFEST",
    "CromaSourceAdapter",
    "assert_proof_access",
    "create_evidence",
    "request_evidence",
    "review_evidence",
    "list_evidence_with_alerts",
    "correct_evidence_record",
    "appeal_evidence_record",
    "revoke_evidence_record",
    "list_evidence_history",
    "get_proof_summary",
    "record_proof_event",
    "correct_proof_record",
    "resolve_proof_dispute",
    "issue_proof_code",
    "list_proof_events",
    "get_trust_card",
    "submit_evaluation",
    "rectify_evaluation",
    "withdraw_evaluation",
    "appeal_evaluation",
    "resolve_evaluation_appeal",
    "get_evaluation_aggregates",
]
