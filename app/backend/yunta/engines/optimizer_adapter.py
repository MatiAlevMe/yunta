"""Adaptador del Optimizador Multifaena YOE/F05 (solo lectura sobre cupos; ADR 0004 D7)."""

from __future__ import annotations

import sqlite3
from typing import Any

from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.extensions import CONTRACT_VERSION, ExtensionManifest
from yunta.contracts.ports import Capability
from yunta.engines import ensure_optimization_on_path
from yunta.engines.snapshot_builder import build_snapshot

ensure_optimization_on_path()

from yunta_opt import opportunity_cost, prepare, solve, validate_plan  # noqa: E402
from yunta_opt.contracts import Plan  # noqa: E402


OPTIMIZER_MANIFEST = ExtensionManifest(
    extension_id="yunta.yoe_optimizer",
    version="1.0.0",
    capability=Capability.OPTIMIZER,
    contract_version=CONTRACT_VERSION,
    description="Motor matemático prescriptivo multifaena YOE (F05), solo lectura.",
    enabled=True,
)


def serialize_plan(plan: Plan, *, candidate_meta: dict[str, dict[str, str]] | None = None) -> dict[str, Any]:
    meta = candidate_meta or {}
    proposals = [
        {
            "option_id": oid,
            "worker_id": meta.get(oid, {}).get("worker_id"),
            "faena_id": meta.get(oid, {}).get("faena_id"),
        }
        for oid in plan.option_ids
    ]
    return {
        "snapshot_hash": plan.snapshot_hash,
        "solver_status": plan.solver_status,
        "solver_version": "yoe-v1.0-demo",
        "policy_id": "yoe-v1.0-demo",
        "mutates_state": False,
        "provenance": "synthetic",
        "option_ids": list(plan.option_ids),
        "proposals": proposals,
        "coverage": plan.coverage,
        "deficits": [{"faena_id": fid, "deficit": gap} for fid, gap in plan.deficits],
        "stage_values": list(plan.stage_values),
        "bounds": list(plan.bounds) if plan.bounds is not None else None,
        "reasons": list(plan.reasons),
        "forced_option_id": plan.forced_option_id,
        "excluded": [
            {"option_id": oid, "reasons": list(reasons)} for oid, reasons in plan.excluded
        ],
        "objective_bounds": [
            {
                "name": b.name,
                "value": b.value,
                "lower": b.lower,
                "upper": b.upper,
                "proven": b.proven,
            }
            for b in plan.objective_bounds
        ],
    }


class YoeOptimizerAdapter:
    """Implementación del puerto ``OptimizerPort`` registrada en el Core."""

    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Entrada genérica de puerto compatible con C17/C24."""
        return {
            "solver_status": "FEASIBLE",
            "proposals": list(snapshot.get("proposals", ())),
            "unfilled": [],
            "snapshot_hash": snapshot.get("hash") or snapshot.get("snapshot_hash"),
            "solver_version": "yoe-v1.0-demo",
            "mutates_state": False,
        }


def propose_for_tenant(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Ejecuta el solver F05 sobre el snapshot persistido del tenant sin reservar ni confirmar cupos."""
    built = build_snapshot(conn, clock, tenant_id)
    problem = prepare(built.snapshot)
    plan = solve(problem, timeout_seconds=timeout_seconds)
    validate_plan(plan, problem)
    payload = serialize_plan(plan, candidate_meta=built.candidate_meta)
    payload["tenant_id"] = tenant_id
    payload["as_of"] = built.snapshot.as_of.isoformat()
    payload["note"] = (
        "Propuesta prescriptiva F05 de solo lectura. La convocatoria operativa vigente sigue siendo FIFO (D1/D7)."
    )
    return payload


def evaluate_opportunity_cost(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    option_id: str,
    *,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Calcula el costo de oportunidad al forzar una opción específica en el snapshot actual."""
    built = build_snapshot(conn, clock, tenant_id)
    problem = prepare(built.snapshot)
    try:
        comparison = opportunity_cost(problem, option_id, timeout_seconds=timeout_seconds)
    except ValueError as exc:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Opción de optimización desconocida",
            {"option_id": option_id, "detalle": str(exc)},
        ) from exc
    return {
        "tenant_id": tenant_id,
        "option_id": option_id,
        "coverage_delta": comparison.coverage_delta,
        "baseline": serialize_plan(comparison.baseline, candidate_meta=built.candidate_meta),
        "forced": serialize_plan(comparison.alternative, candidate_meta=built.candidate_meta),
        "mutates_state": False,
    }
