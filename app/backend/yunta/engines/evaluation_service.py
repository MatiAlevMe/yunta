"""Servicio transaccional de evaluaciones bidireccionales F10 (ADR 0009).

Cubre ambas direcciones, integración con Proof (jornada cerrada), rectificación, retiro,
apelación, versionado, agregados con denominador verificable y propuestas estructuradas del
agente. Nunca produce rankings públicos, puntajes individuales ni penalizaciones automáticas.
"""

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
from yunta.services.common import emit, load_assignment

ensure_optimization_on_path()

from yunta_confianza import Evaluation, evaluation_aggregates, question_counts  # noqa: E402

_ALLOWED_ANSWERS = {"SI", "NO", "NO_APLICA", "NO_SE", "PREFIERO_NO_RESPONDER"}
_CLOSED_PROOF_STATES = {"AWAITING_ACK", "VERIFIED_BILATERAL", "CLOSED_UNVERIFIED", "DISPUTED"}


def tech_id(prefix: str, raw: str | None = None) -> str:
    if raw:
        normalized = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in raw.upper())
        if len(normalized) < 2 or not normalized[0].isalpha():
            normalized = f"ID-{normalized}"
        return normalized[:64]
    return f"{prefix}{uuid.uuid4().hex[:12].upper()}"


def parse_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    return policy.parse(raw).astimezone(timezone.utc)


def _normalize_answers(answers: list[tuple[str, str]]) -> list[tuple[str, str]]:
    seen: set[str] = set()
    cleaned: list[tuple[str, str]] = []
    for question, answer in answers:
        key = str(question).strip()
        value = str(answer).strip().upper()
        if not key:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Pregunta vacía en evaluación")
        if key in seen:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Pregunta duplicada en evaluación", {"question": key})
        if value not in _ALLOWED_ANSWERS:
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Respuesta no permitida",
                {"question": key, "allowed": sorted(_ALLOWED_ANSWERS)},
            )
        seen.add(key)
        cleaned.append((key, value))
    return cleaned


def _verify_eval_actor_and_closure(
    conn: sqlite3.Connection,
    *,
    tenant_id: str,
    assignment_id: str,
    direction: str,
    actor_role: str | None,
    actor_id: str | None,
) -> tuple[sqlite3.Row, sqlite3.Row | None]:
    if direction not in {"WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"}:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Dirección de evaluación inválida")
    if actor_role == "WORKER" and direction != "WORKER_TO_CONTRACTOR":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un trabajador solo puede evaluar al contratista")
    if actor_role == "CONTRACTOR" and direction != "CONTRACTOR_TO_WORKER":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un contratista solo puede evaluar al trabajador")
    asg = load_assignment(conn, assignment_id)
    if str(asg["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    faena_row = conn.execute("SELECT contractor_id FROM faenas WHERE id = ?", (asg["faena_id"],)).fetchone()
    if actor_role == "WORKER" and actor_id and actor_id != str(asg["worker_id"]):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador participante puede evaluar esta asignación")
    if actor_role == "CONTRACTOR" and actor_id and faena_row and actor_id != str(faena_row["contractor_id"]):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista participante puede evaluar esta asignación")

    proof = conn.execute(
        "SELECT status FROM proof_summaries WHERE tenant_id = ? AND assignment_id = ?",
        (tenant_id, assignment_id),
    ).fetchone()
    proof_status = str(proof["status"]) if proof else None
    if proof_status not in _CLOSED_PROOF_STATES:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La evaluación F10 requiere una jornada cerrada en Yunta Proof.",
            {
                "reason_code": "SHIFT_NOT_CLOSED",
                "assignment_state": str(asg["state"]),
                "proof_status": proof_status,
                "closed_states": sorted(_CLOSED_PROOF_STATES),
            },
        )
    return asg, faena_row


def _subject_for(direction: str, asg: sqlite3.Row, faena_row: sqlite3.Row | None) -> str:
    if direction == "WORKER_TO_CONTRACTOR":
        return str(faena_row["contractor_id"]) if faena_row else ""
    return str(asg["worker_id"])


def submit_evaluation(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    direction: str,
    answers: list[tuple[str, str]],
    actor_role: str | None = None,
    actor_id: str | None = None,
    source_proposal_id: str | None = None,
    agent_trace_id: str | None = None,
) -> dict[str, Any]:
    asg, faena_row = _verify_eval_actor_and_closure(
        conn,
        tenant_id=tenant_id,
        assignment_id=assignment_id,
        direction=direction,
        actor_role=actor_role,
        actor_id=actor_id,
    )
    existing_active = conn.execute(
        "SELECT id, version FROM evaluations "
        "WHERE tenant_id = ? AND assignment_id = ? AND direction = ? AND status != 'WITHDRAWN' "
        "ORDER BY version DESC LIMIT 1",
        (tenant_id, assignment_id, direction),
    ).fetchone()
    if existing_active is not None:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Ya existe una evaluación vigente para esta asignación y dirección; usa rectificación.",
            {"reason_code": "DUPLICATE_EVALUATION", "evaluation_id": str(existing_active["id"])},
        )

    normalized = _normalize_answers(answers)
    subject_id = _subject_for(direction, asg, faena_row)
    now = clock.now().astimezone(timezone.utc)
    existing_ver = conn.execute(
        "SELECT COALESCE(MAX(version), 0) FROM evaluations WHERE tenant_id = ? AND assignment_id = ? AND direction = ?",
        (tenant_id, assignment_id, direction),
    ).fetchone()[0]
    next_ver = int(existing_ver) + 1
    try:
        ev = Evaluation(
            id=tech_id("EVAL-"),
            tenant_id=tech_id("T", tenant_id),
            assignment_id=tech_id("A", assignment_id),
            direction=direction,  # type: ignore[arg-type]
            answers=tuple(normalized),
            submitted_at=now,
            version=next_ver,
            subject_id=tech_id("S", subject_id),
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Evaluación inválida", {"detalle": str(exc)}) from exc

    with write_tx(conn):
        conn.execute(
            "INSERT INTO evaluations (id, tenant_id, assignment_id, direction, subject_id, answers_json, "
            "submitted_at, status, version, provenance, disputed, source_proposal_id, agent_trace_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ev.id,
                tenant_id,
                assignment_id,
                direction,
                subject_id,
                json.dumps(list(ev.answers), ensure_ascii=False),
                ev.submitted_at.isoformat(),
                ev.status,
                ev.version,
                ev.provenance,
                int(ev.disputed),
                source_proposal_id,
                agent_trace_id,
            ),
        )
        conn.execute(
            "INSERT INTO evaluation_audit (id, tenant_id, evaluation_id, action, actor_role, actor_id, reason, created_at) "
            "VALUES (?, ?, ?, 'SUBMITTED', ?, ?, '', ?)",
            (tech_id("EAUD-"), tenant_id, ev.id, actor_role or "SYSTEM", actor_id or "SYSTEM", iso(now)),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.EVALUATION_SUBMITTED,
            aggregate_id=ev.id,
            aggregate_version=ev.version,
            actor_type=ActorType.WORKER if direction == "WORKER_TO_CONTRACTOR" else ActorType.CONTRACTOR,
            actor_id=actor_id or "SYSTEM",
            data={"assignment_id": assignment_id, "direction": direction},
        )
    return {
        "id": ev.id,
        "tenant_id": tenant_id,
        "assignment_id": assignment_id,
        "direction": direction,
        "subject_id": subject_id,
        "answers": [{"question": q, "answer": a} for q, a in ev.answers],
        "status": ev.status,
        "version": ev.version,
        "submitted_at": ev.submitted_at.isoformat(),
        "source_proposal_id": source_proposal_id,
    }


def _load_active(conn: sqlite3.Connection, tenant_id: str, evaluation_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM evaluations WHERE id = ? AND tenant_id = ?", (evaluation_id, tenant_id)
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evaluación no encontrada")
    return row


def _check_author(row: sqlite3.Row, actor_role: str, *, action: str) -> None:
    if (row["direction"] == "WORKER_TO_CONTRACTOR" and actor_role != "WORKER") or (
        row["direction"] == "CONTRACTOR_TO_WORKER" and actor_role != "CONTRACTOR"
    ):
        raise YuntaError(ErrorCode.FORBIDDEN, f"Solo el autor de la dirección correspondiente puede {action}")


def rectify_evaluation(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evaluation_id: str,
    answers: list[tuple[str, str]],
    reason: str,
    actor_role: str,
    actor_id: str,
) -> dict[str, Any]:
    row = _load_active(conn, tenant_id, evaluation_id)
    if row["status"] == "WITHDRAWN":
        raise YuntaError(ErrorCode.INVALID_STATE, "Una evaluación retirada no se rectifica")
    _check_author(row, actor_role, action="rectificar")
    _verify_eval_actor_and_closure(
        conn,
        tenant_id=tenant_id,
        assignment_id=str(row["assignment_id"]),
        direction=str(row["direction"]),
        actor_role=actor_role,
        actor_id=actor_id,
    )
    normalized = _normalize_answers(answers)
    now = clock.now().astimezone(timezone.utc)
    new_id_val = tech_id("EVAL-")
    next_ver = int(row["version"]) + 1
    ev = Evaluation(
        id=new_id_val,
        tenant_id=tech_id("T", tenant_id),
        assignment_id=tech_id("A", str(row["assignment_id"])),
        direction=row["direction"],
        answers=tuple(normalized),
        submitted_at=now,
        status="SUBMITTED",
        version=next_ver,
        subject_id=tech_id("S", str(row["subject_id"])) if row["subject_id"] else None,
    )
    with write_tx(conn):
        conn.execute("UPDATE evaluations SET status = 'CORRECTED' WHERE id = ?", (evaluation_id,))
        conn.execute(
            "INSERT INTO evaluations (id, tenant_id, assignment_id, direction, subject_id, answers_json, "
            "submitted_at, status, version, provenance, disputed, source_proposal_id, agent_trace_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'SUBMITTED', ?, ?, 0, NULL, NULL)",
            (
                ev.id,
                tenant_id,
                str(row["assignment_id"]),
                str(row["direction"]),
                row["subject_id"],
                json.dumps(list(ev.answers), ensure_ascii=False),
                ev.submitted_at.isoformat(),
                ev.version,
                ev.provenance,
            ),
        )
        conn.execute(
            "INSERT INTO evaluation_audit (id, tenant_id, evaluation_id, action, actor_role, actor_id, reason, created_at) "
            "VALUES (?, ?, ?, 'RECTIFIED', ?, ?, ?, ?)",
            (tech_id("EAUD-"), tenant_id, ev.id, actor_role, actor_id, reason.strip(), iso(now)),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.EVALUATION_RECTIFIED,
            aggregate_id=ev.id,
            aggregate_version=ev.version,
            actor_type=ActorType.WORKER if actor_role == "WORKER" else ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"supersedes": evaluation_id, "reason": reason.strip()},
        )
    return {
        "id": ev.id,
        "supersedes": evaluation_id,
        "version": ev.version,
        "status": ev.status,
        "answers": [{"question": q, "answer": a} for q, a in ev.answers],
    }


def withdraw_evaluation(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evaluation_id: str,
    reason: str,
    actor_role: str,
    actor_id: str,
) -> dict[str, Any]:
    row = _load_active(conn, tenant_id, evaluation_id)
    _check_author(row, actor_role, action="retirar")
    _verify_eval_actor_and_closure(
        conn,
        tenant_id=tenant_id,
        assignment_id=str(row["assignment_id"]),
        direction=str(row["direction"]),
        actor_role=actor_role,
        actor_id=actor_id,
    )
    now_iso = iso(clock.now())
    with write_tx(conn):
        conn.execute("UPDATE evaluations SET status = 'WITHDRAWN' WHERE id = ?", (evaluation_id,))
        conn.execute(
            "INSERT INTO evaluation_audit (id, tenant_id, evaluation_id, action, actor_role, actor_id, reason, created_at) "
            "VALUES (?, ?, ?, 'WITHDRAWN', ?, ?, ?, ?)",
            (tech_id("EAUD-"), tenant_id, evaluation_id, actor_role, actor_id, reason.strip(), now_iso),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.EVALUATION_WITHDRAWN,
            aggregate_id=evaluation_id,
            aggregate_version=int(row["version"]),
            actor_type=ActorType.WORKER if actor_role == "WORKER" else ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"reason": reason.strip()},
        )
    return {"id": evaluation_id, "status": "WITHDRAWN", "affects_individual_score": False}


def appeal_evaluation(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evaluation_id: str,
    reason: str,
    actor_role: str,
    actor_id: str,
) -> dict[str, Any]:
    row = _load_active(conn, tenant_id, evaluation_id)
    if not reason.strip():
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica motivo para apelar")
    _verify_eval_actor_and_closure(
        conn,
        tenant_id=tenant_id,
        assignment_id=str(row["assignment_id"]),
        direction=str(row["direction"]),
        actor_role=actor_role,
        actor_id=actor_id,
    )
    now_iso = iso(clock.now())
    with write_tx(conn):
        conn.execute("UPDATE evaluations SET disputed = 1, status = 'UNDER_REVIEW' WHERE id = ?", (evaluation_id,))
        conn.execute(
            "INSERT INTO evaluation_audit (id, tenant_id, evaluation_id, action, actor_role, actor_id, reason, created_at) "
            "VALUES (?, ?, ?, 'APPEALED', ?, ?, ?, ?)",
            (tech_id("EAUD-"), tenant_id, evaluation_id, actor_role, actor_id, reason.strip(), now_iso),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.EVALUATION_APPEALED,
            aggregate_id=evaluation_id,
            aggregate_version=int(row["version"]),
            actor_type=ActorType.WORKER if actor_role == "WORKER" else ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"reason": reason.strip()},
        )
    return {"id": evaluation_id, "status": "UNDER_REVIEW", "disputed": True, "excluded_from_aggregate": True}


def resolve_evaluation_appeal(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    evaluation_id: str,
    reviewer_ref: str,
    uphold: bool,
    reason: str,
) -> dict[str, Any]:
    """Revisor autorizado resuelve la apelación: confirmar la evaluación o retirarla."""
    row = _load_active(conn, tenant_id, evaluation_id)
    if row["status"] != "UNDER_REVIEW":
        raise YuntaError(ErrorCode.INVALID_STATE, "La evaluación no está en revisión")
    if not reason.strip():
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica motivo de la resolución")
    now = clock.now().astimezone(timezone.utc)
    new_status = "SUBMITTED" if uphold else "WITHDRAWN"
    disputed = 0 if uphold else 1
    with write_tx(conn):
        conn.execute(
            "UPDATE evaluations SET status = ?, disputed = ? WHERE id = ?", (new_status, disputed, evaluation_id)
        )
        conn.execute(
            "INSERT INTO evaluation_audit (id, tenant_id, evaluation_id, action, actor_role, actor_id, reason, created_at) "
            "VALUES (?, ?, ?, 'APPEAL_RESOLVED', 'REVIEWER', ?, ?, ?)",
            (tech_id("EAUD-"), tenant_id, evaluation_id, reviewer_ref, reason.strip(), iso(now)),
        )
    return {
        "id": evaluation_id,
        "status": new_status,
        "disputed": bool(disputed),
        "excluded_from_aggregate": bool(disputed),
        "reviewer_ref": reviewer_ref,
    }


def load_evaluations_for_subject(conn: sqlite3.Connection, tenant_id: str, subject_id: str) -> list[Evaluation]:
    rows = conn.execute(
        "SELECT * FROM evaluations WHERE tenant_id = ? AND subject_id = ? ORDER BY version",
        (tenant_id, tech_id("S", subject_id)),
    ).fetchall()
    return [
        Evaluation(
            id=str(r["id"]),
            tenant_id=tech_id("T", str(r["tenant_id"])),
            assignment_id=tech_id("A", str(r["assignment_id"])),
            direction=r["direction"],
            answers=tuple((str(q), str(a)) for q, a in json.loads(r["answers_json"])),
            submitted_at=parse_utc(str(r["submitted_at"])),
            status=r["status"],
            version=int(r["version"]),
            provenance=r["provenance"],
            disputed=bool(r["disputed"]),
            subject_id=tech_id("S", str(r["subject_id"])) if r["subject_id"] else None,
        )
        for r in rows
    ]


def get_evaluation_aggregates(
    conn: sqlite3.Connection,
    tenant_id: str,
    subject_id: str,
    *,
    min_sample: int = 5,
    enforced_min_sample: int = 5,
    window_days: int | None = 90,
) -> dict[str, Any]:
    effective_min = max(int(enforced_min_sample), int(min_sample))
    evals = load_evaluations_for_subject(conn, tenant_id, subject_id)
    if window_days is not None:
        cutoff = None
        # La ventana se evalúa contra el instante más reciente presente para mantener reproducibilidad.
        if evals:
            latest = max(item.submitted_at for item in evals)
            from datetime import timedelta as _td

            cutoff = latest - _td(days=int(window_days))
            evals = [item for item in evals if item.submitted_at >= cutoff]
    rows = question_counts(evals, min_sample=effective_min)
    excluded = sum(1 for item in evals if item.status == "WITHDRAWN" or item.disputed)
    insufficient = not rows or any(rate is None for *_rest, rate in rows)
    return {
        "tenant_id": tenant_id,
        "subject_id": subject_id,
        "min_sample": effective_min,
        "min_sample_enforced": effective_min,
        "window_days": window_days,
        "insufficient_sample": insufficient,
        "excluded_disputed_or_withdrawn": excluded,
        "privacy_notice": (
            f"Muestra insuficiente (< {effective_min} respuestas válidas y personas distintas) para publicar tasas."
            if insufficient
            else "Agregados reproducibles con denominador explícito; no equivale a cumplimiento legal."
        ),
        "no_individual_score": True,
        "aggregates": [
            {"question": q, "n": n, "yes": yes, "distinct_assignments": distinct, "rate": rate}
            for q, n, yes, distinct, rate in rows
        ],
    }
