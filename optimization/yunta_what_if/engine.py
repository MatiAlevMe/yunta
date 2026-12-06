"""F08 simulation and explanation facade over the verified F05 solver."""

from yunta_opt.diagnostics import what_if
from yunta_opt.snapshot import snapshot_hash
from yunta_opt.solver import DEFAULT_TIMEOUT_SECONDS

from .contracts import Diagnostic, Intervention, ScenarioRequest, ScenarioResult, ScenarioStatus


def _diagnostics(snapshot, plan, responses):
    response_map = dict(responses)
    excluded = {key: reasons for key, reasons in plan.excluded}
    by_code = {}
    ids = {}
    for candidate_id, reasons in excluded.items():
        for reason in reasons:
            code = {"UNKNOWN_AVAILABILITY": "MISSING_DATA", "UNKNOWN_TRANSPORT": "MISSING_DATA"}.get(
                reason, "KNOWN_INCOMPATIBLE"
            )
            by_code[code] = by_code.get(code, 0) + 1
            ids.setdefault(code, []).append(candidate_id)
    selected = set(plan.option_ids)
    for candidate in snapshot.candidates:
        if candidate.id in selected:
            continue
        state = response_map.get(candidate.id)
        if state == "DECLINED":
            by_code["DECLINED"] = by_code.get("DECLINED", 0) + 1
            ids.setdefault("DECLINED", []).append(candidate.id)
        elif state == "PENDING":
            by_code["PENDING_RESPONSE"] = by_code.get("PENDING_RESPONSE", 0) + 1
            ids.setdefault("PENDING_RESPONSE", []).append(candidate.id)
        elif candidate.id not in excluded:
            by_code["ELIGIBLE_NOT_SELECTED"] = by_code.get("ELIGIBLE_NOT_SELECTED", 0) + 1
            ids.setdefault("ELIGIBLE_NOT_SELECTED", []).append(candidate.id)
    return tuple(
        Diagnostic(code, by_code[code], tuple(sorted(ids[code])))
        for code in sorted(by_code)
    )


def _combined(interventions):
    candidates = []
    capacity = []
    assumptions = []
    for item in interventions:
        if item.kind != "ADD_PICKUP":
            raise ValueError("unsupported intervention kind")
        candidates.extend(item.candidates)
        capacity.extend(item.extra_capacity)
        assumptions.extend(item.assumptions)
    candidate_ids = [item.id for item in candidates]
    if len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError("duplicate scenario candidate")
    resource_ids = [key for key, _ in capacity]
    if len(set(resource_ids)) != len(resource_ids):
        raise ValueError("duplicate scenario resource")
    return tuple(candidates), tuple(capacity), tuple(assumptions)


def simulate(request: ScenarioRequest) -> ScenarioResult:
    if not request.scenario_id.strip():
        raise ValueError("scenario ID is required")
    if request.expected_snapshot_version is not None and request.expected_snapshot_version != request.snapshot.version:
        raise ValueError("snapshot version mismatch")
    base_hash = snapshot_hash(request.snapshot)
    if request.expected_snapshot_hash is not None and request.expected_snapshot_hash != base_hash:
        raise ValueError("snapshot hash mismatch")
    if request.timeout_seconds < 0:
        raise ValueError("timeout must be nonnegative")
    candidates, capacity, assumptions = _combined(request.interventions)
    from yunta_opt.diagnostics import ScenarioChange
    comparison = what_if(request.snapshot, ScenarioChange(candidates, capacity), timeout_seconds=request.timeout_seconds)
    if comparison.baseline.solver_status == comparison.alternative.solver_status == "OPTIMAL":
        status = ScenarioStatus.OPTIMAL
    elif comparison.baseline.coverage is not None and comparison.alternative.coverage is not None:
        status = ScenarioStatus.FEASIBLE
    else:
        status = ScenarioStatus.UNRESOLVED
    bounds = None
    if comparison.baseline.bounds and comparison.alternative.bounds:
        bounds = (comparison.alternative.bounds[0] - comparison.baseline.bounds[1], comparison.alternative.bounds[1] - comparison.baseline.bounds[0])
    affected = tuple(sorted({row.worker_id for row in candidates}))
    reasons = []
    if comparison.coverage_delta is None:
        reasons.append("DELTA_NOT_CERTIFIED")
    if not request.interventions:
        reasons.append("NO_INTERVENTION")
    diagnostics = _diagnostics(request.snapshot, comparison.baseline, request.response_states)
    cost_values = [item.cost_minor for item in request.interventions if item.cost_minor is not None]
    cost_minor = sum(cost_values) if request.interventions and len(cost_values) == len(request.interventions) else None
    return ScenarioResult(
        request.scenario_id, status, base_hash, comparison.alternative.snapshot_hash,
        comparison.baseline, comparison.alternative, comparison.coverage_delta, bounds,
        diagnostics, affected, tuple(assumptions), tuple(reasons),
        tuple(item.id for item in request.interventions), cost_minor,
    )


def diagnose(snapshot, *, response_states=(), timeout_seconds=DEFAULT_TIMEOUT_SECONDS):
    """Return a baseline result suitable for a read-only diagnostic screen."""
    return simulate(ScenarioRequest("baseline", snapshot, (), timeout_seconds=timeout_seconds, response_states=tuple(response_states)))


def recommend(snapshot, interventions, *, response_states=(), timeout_seconds=DEFAULT_TIMEOUT_SECONDS):
    results = tuple(simulate(ScenarioRequest(item.id, snapshot, (item,), timeout_seconds=timeout_seconds, response_states=tuple(response_states))) for item in interventions)
    return tuple(sorted(results, key=lambda item: (
        -(item.coverage_delta_bounds[0] if item.coverage_delta_bounds else -10**9),
        item.cost_minor is None,
        item.cost_minor if item.cost_minor is not None else 10**18,
        item.intervention_ids,
    )))
