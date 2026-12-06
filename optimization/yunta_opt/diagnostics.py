"""Counterfactual diagnostics over immutable inputs."""

from dataclasses import dataclass, replace

from .contracts import Candidate, Plan, Snapshot, integer
from .options import Problem, prepare
from .snapshot import unique_ids
from .solver import DEFAULT_TIMEOUT_SECONDS, _solve, solve


@dataclass(frozen=True)
class Comparison:
    baseline: Plan
    alternative: Plan
    coverage_delta: int | None


@dataclass(frozen=True)
class ScenarioChange:
    """Explicit transport alternatives and increases to existing resources."""

    candidates: tuple[Candidate, ...] = ()
    extra_capacity: tuple[tuple[str, int], ...] = ()


def _certified_delta(after: Plan, before: Plan) -> int | None:
    if all(plan.bounds is not None and plan.bounds[0] == plan.bounds[1]
           for plan in (after, before)):
        return after.coverage - before.coverage
    return None


def opportunity_cost(
    problem: Problem,
    option_id: str,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> Comparison:
    known = {row.id for row in problem.options} | dict(problem.excluded).keys()
    if option_id not in known:
        raise ValueError("unknown option for opportunity cost")
    baseline = solve(problem, timeout_seconds=timeout_seconds)
    forced = _solve(problem, timeout_seconds=timeout_seconds, forced=option_id)
    return Comparison(baseline, forced, _certified_delta(baseline, forced))


def what_if(
    snapshot: Snapshot,
    change: ScenarioChange,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> Comparison:
    baseline_problem = prepare(snapshot)
    unique_ids([key for key, _ in change.extra_capacity], "resource increase")
    increases = dict(change.extra_capacity)
    if increases.keys() - {row.id for row in snapshot.resources}:
        raise ValueError("unknown resource for scenario increase")
    for amount in increases.values():
        integer(amount, "resource increase", 1)

    hypothetical = replace(
        snapshot,
        resources=tuple(replace(row, capacity=row.capacity + increases.get(row.id, 0))
                        for row in snapshot.resources),
        candidates=snapshot.candidates + change.candidates,
    )
    alternative_problem = prepare(hypothetical)
    baseline = solve(baseline_problem, timeout_seconds=timeout_seconds)
    alternative = solve(alternative_problem, timeout_seconds=timeout_seconds)
    return Comparison(baseline, alternative, _certified_delta(alternative, baseline))
