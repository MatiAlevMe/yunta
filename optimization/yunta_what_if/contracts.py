"""Versioned immutable contracts for counterfactual analysis."""

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from yunta_opt.contracts import Candidate, Snapshot
from yunta_opt.diagnostics import ScenarioChange


class ScenarioStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    UNRESOLVED = "UNRESOLVED"
    INVALID = "INVALID"


@dataclass(frozen=True)
class Intervention:
    """A declared hypothetical change. It has no operation that can mutate Core state."""

    id: str
    kind: str
    candidates: tuple[Candidate, ...] = ()
    extra_capacity: tuple[tuple[str, int], ...] = ()
    cost_minor: int | None = None
    assumptions: tuple[str, ...] = ()

    def to_change(self) -> ScenarioChange:
        if self.kind != "ADD_PICKUP":
            raise ValueError("unsupported intervention kind")
        return ScenarioChange(self.candidates, self.extra_capacity)


@dataclass(frozen=True)
class ScenarioRequest:
    scenario_id: str
    snapshot: Snapshot
    interventions: tuple[Intervention, ...]
    expected_snapshot_hash: str | None = None
    expected_snapshot_version: int | None = None
    timeout_seconds: float = 2.0
    response_states: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Diagnostic:
    code: str
    count: int
    candidate_ids: tuple[str, ...] = ()
    shift_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScenarioResult:
    scenario_id: str
    status: ScenarioStatus
    base_snapshot_hash: str
    proposed_snapshot_hash: str | None
    baseline: object
    proposed: object | None
    coverage_delta: int | None
    coverage_delta_bounds: tuple[int, int] | None
    diagnostics: tuple[Diagnostic, ...]
    affected_worker_ids: tuple[str, ...]
    assumptions: tuple[str, ...]
    reason_codes: tuple[str, ...]
    intervention_ids: tuple[str, ...]
    cost_minor: int | None = None

    def to_dict(self) -> Mapping[str, object]:
        def plan(plan):
            if plan is None:
                return None
            return {
                "snapshot_hash": plan.snapshot_hash,
                "solver_status": plan.solver_status,
                "option_ids": plan.option_ids,
                "coverage": plan.coverage,
                "deficits": plan.deficits,
                "stage_values": plan.stage_values,
                "bounds": plan.bounds,
                "reasons": plan.reasons,
            }
        return {
            "schema_version": 1,
            "scenario_id": self.scenario_id,
            "status": self.status.value,
            "base_snapshot_hash": self.base_snapshot_hash,
            "snapshot_hash": self.base_snapshot_hash,
            "proposed_snapshot_hash": self.proposed_snapshot_hash,
            "baseline": plan(self.baseline),
            "proposed": plan(self.proposed),
            "coverage_delta": self.coverage_delta,
            "coverage_delta_bounds": self.coverage_delta_bounds,
            "diagnostics": [d.__dict__ for d in self.diagnostics],
            "affected_worker_ids": self.affected_worker_ids,
            "assumptions": self.assumptions,
            "reason_codes": self.reason_codes,
            "intervention_ids": self.intervention_ids,
            "cost_minor": self.cost_minor,
        }
