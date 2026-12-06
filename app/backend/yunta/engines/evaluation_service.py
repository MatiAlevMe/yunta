"""Servicio transaccional de evaluaciones bidireccionales F10: autoría, cierre, rectificación, retiro, apelación y privacidad."""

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

from yunta_confianza import Evaluation, evaluation_aggregates  # noqa: E402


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
    proof_row = proof
    shift_closed = proof_row is not None and proof_status in {
        "AWAITING_ACK",
        "VERIFIED_BILATERAL",
        "CLOSED_UNVERIFIED",
    }
    if not shift_closed:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La evaluación F10 requiere jornada cerrada o asistencia registrada en Yunta Proof.",
            {"reason_code": "SHIFT_NOT_CLOSED", "assignment_state": str(asg["state"]), "proof_status": proof_status},
        )
    return asg, faena_row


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

    subject_id = (
        str(faena_row["contractor_id"])
        if direction == "WORKER_TO_CONTRACTOR" and faena_row
        else str(asg["worker_id"])
    )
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
            answers=tuple((k, v) for k, v in answers),
            submitted_at=now,
            version=next_ver,
            subject_id=tech_id("S", subject_id),
        )
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Evaluación inválida", {"detalle": str(exc)}) from exc

    with write_tx(conn):
        conn.execute(
            "INSERT INTO evaluations (id, tenant_id, assignment_id, direction, subject_id, answers_json, "
            "submitted_at, status, version, provenance, disputed) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
    }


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
    row = conn.execute("SELECT * FROM evaluations WHERE id = ? AND tenant_id = ?", (evaluation_id, tenant_id)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evaluación no encontrada")
    if row["status"] == "WITHDRAWN":
        raise YuntaError(ErrorCode.INVALID_STATE, "Una evaluación retirada no se rectifica")
    if (row["direction"] == "WORKER_TO_CONTRACTOR" and actor_role != "WORKER") or (
        row["direction"] == "CONTRACTOR_TO_WORKER" and actor_role != "CONTRACTOR"
    ):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el autor de la dirección correspondiente puede rectificar")
    _verify_eval_actor_and_closure(
        conn,
        tenant_id=tenant_id,
        assignment_id=str(row["assignment_id"]),
        direction=str(row["direction"]),
        actor_role=actor_role,
        actor_id=actor_id,
    )
    now = clock.now().astimezone(timezone.utc)
    new_id_val = tech_id("EVAL-")
    next_ver = int(row["version"]) + 1
    ev = Evaluation(
        id=new_id_val,
        tenant_id=tech_id("T", tenant_id),
        assignment_id=tech_id("A", str(row["assignment_id"])),
        direction=row["direction"],
        answers=tuple((k, v) for k, v in answers),
        submitted_at=now,
        status="SUBMITTED",
        version=next_ver,
        subject_id=tech_id("S", str(row["subject_id"])) if row["subject_id"] else None,
    )
    with write_tx(conn):
        conn.execute("UPDATE evaluations SET status = 'CORRECTED' WHERE id = ?", (evaluation_id,))
        conn.execute(
            "INSERT INTO evaluations (id, tenant_id, assignment_id, direction, subject_id, answers_json, "
            "submitted_at, status, version, provenance, disputed) VALUES (?, ?, ?, ?, ?, ?, ?, 'SUBMITTED', ?, ?, 0)",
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
    row = conn.execute("SELECT * FROM evaluations WHERE id = ? AND tenant_id = ?", (evaluation_id, tenant_id)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evaluación no encontrada")
    if (row["direction"] == "WORKER_TO_CONTRACTOR" and actor_role != "WORKER") or (
        row["direction"] == "CONTRACTOR_TO_WORKER" and actor_role != "CONTRACTOR"
    ):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el autor puede retirar su evaluación")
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
    return {"id": evaluation_id, "status": "WITHDRAWN"}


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
    row = conn.execute("SELECT * FROM evaluations WHERE id = ? AND tenant_id = ?", (evaluation_id, tenant_id)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Evaluación no encontrada")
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
    return {"id": evaluation_id, "status": "UNDER_REVIEW", "disputed": True}


def load_evaluations_for_subject(conn: sqlite3.Connection, tenant_id: str, subject_id: str) -> list[Evaluation]:
    rows = conn.execute(
        "SELECT * FROM evaluations WHERE tenant_id = ? AND subject_id = ? ORDER BY version",
        (tenant_id, subject_id),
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
) -> dict[str, Any]:
    effective_min = max(int(enforced_min_sample), int(min_sample))
    evals = load_evaluations_for_subject(conn, tenant_id, subject_id)
    aggs = evaluation_aggregates(evals, min_sample=effective_min)
    insufficient = not aggs or any(rate is None for _q, _n, _yes, rate in aggs)
    return {
        "tenant_id": tenant_id,
        "subject_id": subject_id,
        "min_sample": effective_min,
        "min_sample_enforced": effective_min,
        "insufficient_sample": insufficient,
        "privacy_notice": (
            f"Muestra insuficiente (< {effective_min} evaluaciones válidas) para publicar tasas."
            if insufficient
            else "Agregados reproducibles respetando umbral de privacidad F10."
        ),
        "aggregates": [
            {"question": q, "n": n, "yes": yes, "rate": rate} for q, n, yes, rate in aggs
        ],
    }
