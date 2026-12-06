"""Adaptador de Smart Recovery F07 (ranking FIFO, diagnóstico F05 y continuidad voluntaria)."""

from __future__ import annotations

import sqlite3
from typing import Any

from yunta.contracts.clock import Clock
from yunta.db import read_tx
from yunta.engines import ensure_optimization_on_path
from yunta.engines.optimizer_adapter import serialize_plan
from yunta.engines.snapshot_builder import build_snapshot, build_vacancy_model
from yunta.services.common import load_faena, load_worker
from yunta.services.recovery import build_recovery_context

ensure_optimization_on_path()

from yunta_opt.recovery import (  # noqa: E402
    plan_recovery,
    rank_recovery_candidates,
    recommend_continuity,
)


def plan_faena_recovery(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    faena_id: str,
    *,
    include_diagnostic: bool = True,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Proyecta el orden FIFO determinista y las decisiones F07 sobre vacantes abiertas de la faena."""
    with read_tx(conn):
        return _plan_faena_recovery(conn, clock, tenant_id, faena_id,
                                    include_diagnostic=include_diagnostic, timeout_seconds=timeout_seconds)


def _plan_faena_recovery(conn, clock, tenant_id, faena_id, *, include_diagnostic, timeout_seconds):
    load_faena(conn, faena_id, tenant_id)
    context = build_recovery_context(conn, clock, tenant_id, faena_id)
    if context is None:
        return {"tenant_id": tenant_id, "faena_id": faena_id, "as_of": clock.now().isoformat(),
                "policy": "FIFO_COMPATIBLE", "mutates_state": False, "ranked_candidates": [],
                "vacancies": []}
    built, _ = context

    attempted_rows = conn.execute(
        "SELECT DISTINCT worker_id FROM recovery_attempts ra "
        "JOIN vacancies v ON v.id = ra.vacancy_id "
        "WHERE v.tenant_id = ? AND v.faena_id = ? AND v.state IN ('OPEN', 'OFFERED')",
        (tenant_id, faena_id),
    ).fetchall()
    attempted_workers = [str(r["worker_id"]) for r in attempted_rows]

    ranked = rank_recovery_candidates(
        built.snapshot,
        faena_id,
        first_yes=built.first_yes,
        attempted=attempted_workers,
        tie_break_ids=built.tie_break_ids,
    )

    vacancy_rows = conn.execute(
        "SELECT * FROM vacancies WHERE tenant_id = ? AND faena_id = ? ORDER BY opened_at, id",
        (tenant_id, faena_id),
    ).fetchall()

    vacancy_plans: list[dict[str, Any]] = []
    for vrow in vacancy_rows:
        model = build_vacancy_model(conn, vrow)
        decision = plan_recovery(
            built.snapshot,
            model,
            first_yes=built.first_yes,
            timeout_seconds=timeout_seconds,
            include_diagnostic=include_diagnostic,
            tie_break_ids=built.tie_break_ids,
        )
        diagnostic_payload = None
        if decision.diagnostic is not None:
            diagnostic_payload = {
                "coverage_delta": decision.diagnostic.coverage_delta,
                "baseline": serialize_plan(decision.diagnostic.baseline, candidate_meta=built.candidate_meta),
                "forced": serialize_plan(decision.diagnostic.alternative, candidate_meta=built.candidate_meta),
            }
        vacancy_plans.append(
            {
                "vacancy_id": decision.vacancy_id,
                "status_core": str(vrow["state"]),
                "status_engine": model.status,
                "reason": decision.reason,
                "snapshot_hash": decision.snapshot_hash,
                "attempt_no": decision.attempt_no,
                "recommended_option_id": decision.option.id if decision.option else None,
                "recommended_worker_id": decision.option.worker_id if decision.option else None,
                "valid_until": decision.valid_until.isoformat() if decision.valid_until else None,
                "candidate_order": list(decision.candidate_order),
                "exclusions": [
                    {"option_id": oid, "reasons": list(reasons)} for oid, reasons in decision.exclusions
                ],
                "diagnostic": diagnostic_payload,
            }
        )

    return {
        "tenant_id": tenant_id,
        "faena_id": faena_id,
        "as_of": built.snapshot.as_of.isoformat(),
        "policy": "FIFO_COMPATIBLE",
        "mutates_state": False,
        "ranked_candidates": [
            {
                "option_id": cand.id,
                "worker_id": cand.worker_id,
                "faena_id": cand.shift_id,
            }
            for cand in ranked
        ],
        "vacancies": vacancy_plans,
    }


def recommend_worker_continuity(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    worker_id: str,
    *,
    requested: bool = True,
) -> dict[str, Any]:
    """Devuelve rutas futuras compatibles sin solape para un trabajador con compromiso activo."""
    load_worker(conn, worker_id, tenant_id)
    built = build_snapshot(conn, clock, tenant_id)
    worker_commitments = [c for c in built.snapshot.commitments if c.worker_id == worker_id]

    recommendations: list[dict[str, Any]] = []
    for commitment in worker_commitments:
        routes = recommend_continuity(built.snapshot, commitment.id, requested=requested)
        recommendations.append(
            {
                "commitment_id": commitment.id,
                "current_faena_id": commitment.shift_id,
                "routes": [
                    {
                        "option_id": opt.id,
                        "faena_id": opt.shift_id,
                        "start_at": opt.occupancy.start.isoformat() if opt.occupancy else None,
                        "end_at": opt.occupancy.end.isoformat() if opt.occupancy else None,
                    }
                    for opt in routes
                ],
            }
        )

    return {
        "tenant_id": tenant_id,
        "worker_id": worker_id,
        "requested": requested,
        "as_of": built.snapshot.as_of.isoformat(),
        "mutates_state": False,
        "continuity": recommendations,
    }
