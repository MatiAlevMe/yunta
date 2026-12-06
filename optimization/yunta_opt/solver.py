"""Exact backtracking for a small demonstration problem."""

import math
from collections import Counter, defaultdict
from time import monotonic

from .contracts import Plan
from .options import Problem
from .policy import comparison_key, stage_values
from .validator import validate_plan

MAX_OPTIONS = 24
DEFAULT_TIMEOUT_SECONDS = 2.0


def solve(problem: Problem, *, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> Plan:
    return _solve(problem, timeout_seconds=timeout_seconds)


def _solve(problem: Problem, *, timeout_seconds: float, forced: str | None = None) -> Plan:
    if (type(timeout_seconds) not in (int, float)
            or not math.isfinite(timeout_seconds) or timeout_seconds < 0):
        raise ValueError("timeout must be finite and nonnegative")
    deadline = monotonic() + timeout_seconds
    residual = dict(problem.residual)
    resources = dict(problem.resources)
    wait = dict(problem.wait)
    indexed = {row.id: row for row in problem.options}
    if forced is not None and forced not in indexed:
        plan = Plan(problem.snapshot_hash, "INFEASIBLE", (), None, (), (), None,
                    ("FORCED_OPTION_EXCLUDED",), forced, problem.excluded)
        validate_plan(plan, problem)
        return plan

    conflicts = defaultdict(set)
    for first, second in problem.conflicts:
        conflicts[first].add(second)
        conflicts[second].add(first)
    selected = [] if forced is None else [indexed[forced]]
    selected_ids = {row.id for row in selected}
    workers = defaultdict(list)
    for row in problem.options:
        if not selected or row.worker_id != selected[0].worker_id:
            workers[row.worker_id].append(row)
    groups = tuple(workers[key] for key in sorted(workers))
    shift_use = Counter(row.shift_id for row in selected)
    resource_use = Counter()
    for row in selected:
        resource_use.update(dict(row.resources))

    best_ids = tuple(sorted(selected_ids))
    best_values = stage_values(selected, residual, wait, problem.previous, problem.compare_travel)
    best_key = comparison_key(best_values)
    capacity = sum(residual.values())
    coverage_upper = min(capacity, len(groups) + len(selected))

    def search(index: int) -> bool:
        nonlocal best_ids, best_values, best_key
        if min(capacity, len(selected) + len(groups) - index) < best_values[0]:
            return True
        if monotonic() >= deadline:
            return False
        if index == len(groups):
            values = stage_values(selected, residual, wait, problem.previous, problem.compare_travel)
            key = comparison_key(values)
            ids = tuple(sorted(selected_ids))
            if key > best_key or (key == best_key and ids < best_ids):
                best_ids, best_values, best_key = ids, values, key
            return True

        for row in groups[index]:
            if (shift_use[row.shift_id] >= residual[row.shift_id]
                    or conflicts[row.id].intersection(selected_ids)
                    or any(resource_use[key] + units > resources[key] for key, units in row.resources)):
                continue
            selected.append(row)
            selected_ids.add(row.id)
            shift_use[row.shift_id] += 1
            resource_use.update(dict(row.resources))
            finished = search(index + 1)
            resource_use.subtract(dict(row.resources))
            shift_use[row.shift_id] -= 1
            selected_ids.remove(row.id)
            selected.pop()
            if not finished:
                return False
        return search(index + 1)

    if not groups:
        status, reasons = "OPTIMAL", ()
    elif len(problem.options) > MAX_OPTIONS:
        status, reasons = "FEASIBLE", ("OPTION_LIMIT",)
    elif search(0):
        status, reasons = "OPTIMAL", ()
    else:
        status, reasons = "FEASIBLE", ("TIMEOUT",)

    coverage = len(best_ids)
    used = Counter(indexed[key].shift_id for key in best_ids)
    plan = Plan(
        problem.snapshot_hash, status, best_ids, coverage,
        tuple((key, cap - used[key]) for key, cap in problem.residual),
        best_values, (coverage, coverage if status == "OPTIMAL" else coverage_upper),
        reasons, forced, problem.excluded,
    )
    validate_plan(plan, problem)
    return plan
