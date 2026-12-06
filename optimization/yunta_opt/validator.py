"""Verify a plan against its prepared input independently of search."""

from collections import Counter

from .contracts import Plan
from .options import Problem
from .policy import STAGES, stage_values


def validate_plan(plan: Plan, problem: Problem) -> None:
    if plan.snapshot_hash != problem.snapshot_hash:
        raise ValueError("snapshot hash mismatch")
    if plan.excluded != problem.excluded:
        raise ValueError("invalid exclusion reasons")
    options = {row.id: row for row in problem.options}
    selected = set(plan.option_ids)
    if len(selected) != len(plan.option_ids) or not selected <= options.keys():
        raise ValueError("duplicate or unknown option")
    if plan.solver_status in {"UNKNOWN", "INFEASIBLE"}:
        if (selected or plan.coverage is not None or plan.deficits or plan.stage_values
                or plan.bounds or plan.objective_bounds):
            raise ValueError("unexpected incumbent")
        return
    if plan.solver_status not in {"OPTIMAL", "FEASIBLE"}:
        raise ValueError("invalid solver status")
    if plan.forced_option_id is not None and plan.forced_option_id not in selected:
        raise ValueError("forced option missing")

    rows = tuple(options[key] for key in selected)
    by_shift = Counter(row.shift_id for row in rows)
    if len({row.worker_id for row in rows}) != len(rows):
        raise ValueError("multiple proposals per worker")
    if any(first in selected and second in selected for first, second in problem.conflicts):
        raise ValueError("incompatible options")
    residual = dict(problem.residual)
    if any(count > residual[key] for key, count in by_shift.items()):
        raise ValueError("shift capacity exceeded")
    resources = dict(problem.resources)
    used = Counter()
    for row in rows:
        used.update(dict(row.resources))
    if any(count > resources[key] for key, count in used.items()):
        raise ValueError("resource capacity exceeded")
    if plan.coverage != len(rows):
        raise ValueError("invalid coverage")
    if plan.deficits != tuple((key, cap - by_shift[key]) for key, cap in problem.residual):
        raise ValueError("invalid deficits")
    if plan.stage_values != stage_values(
        rows, residual, dict(problem.wait), problem.previous, problem.compare_travel,
    ):
        raise ValueError("invalid stage values")
    if plan.bounds is None:
        raise ValueError("missing coverage bounds")
    lower, upper = plan.bounds
    if lower != plan.coverage or not lower <= upper <= sum(residual.values()):
        raise ValueError("invalid coverage bounds")
    if plan.solver_status == "OPTIMAL" and lower != upper:
        raise ValueError("optimal coverage bounds must coincide")
    if plan.objective_bounds:
        if tuple(bound.name for bound in plan.objective_bounds) != STAGES:
            raise ValueError("invalid objective names")
        coverage_bound = plan.objective_bounds[0]
        if (coverage_bound.lower, coverage_bound.upper) != plan.bounds:
            raise ValueError("inconsistent objective coverage bounds")
        prefix_proven = True
        for bound, value in zip(plan.objective_bounds, plan.stage_values):
            if bound.value != value:
                raise ValueError("invalid objective value")
            if prefix_proven:
                if bound.lower is None or bound.upper is None or not bound.lower <= value <= bound.upper:
                    raise ValueError("invalid objective interval")
            elif bound.lower is not None or bound.upper is not None:
                raise ValueError("objective bound requires a proven prefix")
            prefix_proven = bound.proven
        if plan.solver_status == "OPTIMAL" and not prefix_proven:
            raise ValueError("optimal plan requires proven objective bounds")
