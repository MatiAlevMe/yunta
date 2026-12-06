"""Métricas verificadas de confianza (F10/F11/F13, ADR 0009).

Proyección reproducible desde el estado actual (no acumula): una jornada cuenta una sola vez
como ``VERIFIED_BILATERAL``; una disputa o corrección la retira del conteo y del historial
laboral. Las métricas muestran siempre denominador y pendientes; nunca presentan una llegada
como jornada completada ni una evaluación como cumplimiento legal.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock
from yunta.engines.evaluation_service import get_evaluation_aggregates


def get_proof_metrics(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str | None = None,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    now = clock.now().astimezone(timezone.utc)
    where = "WHERE ps.tenant_id = ?"
    params: list[Any] = [tenant_id]
    if faena_id is not None:
        where += " AND ps.faena_id = ?"
        params.append(faena_id)

    rows = conn.execute(
        "SELECT ps.assignment_id, ps.status, ps.worker_id, ps.contractor_id, ps.faena_id "
        "FROM proof_summaries ps " + where,
        params,
    ).fetchall()

    # Conteo por assignment_id (distinct) para impedir doble conteo de jornadas.
    seen_assignments: set[str] = set()
    verified: set[str] = set()
    disputed: set[str] = set()
    arrived_only: set[str] = set()
    awaiting_ack: set[str] = set()
    for r in rows:
        aid = str(r["assignment_id"])
        if aid in seen_assignments:
            continue
        seen_assignments.add(aid)
        status = str(r["status"])
        if status == "VERIFIED_BILATERAL":
            verified.add(aid)
        elif status == "DISPUTED":
            disputed.add(aid)
        elif status == "AWAITING_ACK":
            awaiting_ack.add(aid)
        elif status in {"ARRIVED", "CHECKIN_PENDING_SYNC"}:
            arrived_only.add(aid)

    capacity_sql = "SELECT COALESCE(SUM(capacity), 0) FROM faenas WHERE tenant_id = ? AND status <> 'CANCELLED'"
    capacity_params: list[Any] = [tenant_id]
    if faena_id is not None:
        capacity_sql += " AND id = ?"
        capacity_params.append(faena_id)
    required_capacity = int(conn.execute(capacity_sql, capacity_params).fetchone()[0])

    # Ajuste por disputa del lado de evaluación (subject-level, informativo).
    disputed_evaluations = conn.execute(
        "SELECT COUNT(*) FROM evaluations WHERE tenant_id = ? AND disputed = 1",
        (tenant_id,),
    ).fetchone()[0]

    return {
        "tenant_id": tenant_id,
        "faena_id": faena_id,
        "as_of": now.isoformat(),
        "jornadas_bilateralmente_validadas": len(verified),
        "jornadas_disputadas": len(disputed),
        "jornadas_solo_llegada": len(arrived_only),
        "jornadas_pendientes_ack": len(awaiting_ack),
        "capacity_required": required_capacity,
        "total_proofs": len(seen_assignments),
        "disputed_evaluations": int(disputed_evaluations),
        "arrival_is_not_completion": True,
        "count_method": "count(distinct assignment_id with status VERIFIED_BILATERAL)",
        "labels": {
            "jornadas_bilateralmente_validadas": "Jornadas validadas por ambas partes (no pagadas).",
            "jornadas_solo_llegada": "Llegada registrada; no equivale a jornada completada.",
            "jornadas_disputadas": "Excluidas del conteo hasta resolución.",
        },
        "limitations": [
            "Faltas de ACK pueden subcontar jornadas.",
            "No confundir llegada con jornada completada.",
        ],
    }


def get_worker_labor_history(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
) -> dict[str, Any]:
    """Historial laboral derivado de Proof; una jornada disputada deja de contar como completada."""
    now = clock.now().astimezone(timezone.utc)
    rows = conn.execute(
        "SELECT a.id AS assignment_id, a.faena_id, a.state, f.title, f.start_at, "
        "ps.status AS proof_status, ps.checkin_at, ps.checkout_at "
        "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
        "LEFT JOIN proof_summaries ps ON ps.assignment_id = a.id "
        "WHERE a.tenant_id = ? AND a.worker_id = ? "
        "ORDER BY f.start_at DESC, a.id DESC",
        (tenant_id, worker_id),
    ).fetchall()
    items: list[dict[str, Any]] = []
    completed = 0
    seen: set[str] = set()
    for r in rows:
        aid = str(r["assignment_id"])
        if aid in seen:
            continue
        seen.add(aid)
        status = str(r["proof_status"]) if r["proof_status"] else "NO_INICIADA"
        is_completed = status == "VERIFIED_BILATERAL"
        if is_completed:
            completed += 1
        items.append(
            {
                "assignment_id": aid,
                "faena_id": str(r["faena_id"]),
                "faena_title": str(r["title"]),
                "start_at": str(r["start_at"]),
                "assignment_state": str(r["state"]),
                "proof_status": status,
                "completed_bilateral": is_completed,
                "checkin_at": r["checkin_at"],
                "checkout_at": r["checkout_at"],
            }
        )
    return {
        "tenant_id": tenant_id,
        "worker_id": worker_id,
        "as_of": now.isoformat(),
        "completed_journeys": completed,
        "items": items,
        "dispute_adjusts_history": True,
    }
