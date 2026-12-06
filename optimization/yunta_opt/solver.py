"""Exact lexicographic branch-and-bound with a time budget."""

import math
from collections import Counter, defaultdict
from itertools import accumulate
from time import monotonic

from .contracts import Candidate, Plan
from .options import Problem
from .policy import certify, comparison_key, option_contributions, stage_values
from .validator import validate_plan

DEFAULT_TIMEOUT_SECONDS = 2.0


def _best_possible_pressure(residual, free, fillable, extra):
    """Relax compatibility while retaining the total number of places to fill."""
    low, high = 0, 1000
    while low < high:
        pressure = (low + high) // 2
        required = {shift: max(0, free[shift] - pressure * cap // 1000)
                    for shift, cap in residual.items()}
        if sum(required.values()) <= extra and all(
            count <= fillable[shift] for shift, count in required.items()
        ):
            high = pressure
        else:
            low = pressure + 1
    return low


def solve(problem: Problem, *, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> Plan:
    return _solve(problem, timeout_seconds=timeout_seconds)


def _initial_selection(groups, fixed, residual, resources, conflicts, deadline):
    """Build a feasible incumbent with the existing branch order and time budget."""
    selected = list(fixed)
    free = residual.copy()
    remaining = resources.copy()
    blocked = set()

    def take(row):
        free[row.shift_id] -= 1
        for resource, units in row.resources:
            remaining[resource] -= units
        blocked.update(conflicts.get(row.id, ()))

    for row in fixed:
        take(row)
    for group in groups:
        if monotonic() >= deadline:
            break
        for row in group:
            if (row.id not in blocked and free[row.shift_id] > 0
                    and all(remaining[resource] >= units for resource, units in row.resources)):
                take(row)
                selected.append(row)
                break
    return tuple(selected)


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
    fixed = () if forced is None else (indexed[forced],)
    contributions = {
        row.id: option_contributions(row, wait, problem.previous, problem.compare_travel)
        for row in problem.options
    }
    demands = {row.id: dict(row.resources) for row in problem.options}

    def branch_order(row: Candidate):
        return tuple(-value for value in contributions[row.id]), row.id

    workers = defaultdict(list)
    for row in problem.options:
        if not fixed or row.worker_id != fixed[0].worker_id:
            workers[row.worker_id].append(row)
    groups = tuple(
        tuple(sorted(workers[key], key=branch_order))
        for key in sorted(workers, key=lambda key: (len(workers[key]), key))
    )
    best_ids = tuple(row.id for row in fixed)
    best_values = stage_values(fixed, residual, wait, problem.previous, problem.compare_travel)
    best_key = comparison_key(best_values)

    # Root bound also covers a zero-budget call. Child nodes inherit their
    # parent's bound until expanded, so every pending subtree stays bounded.
    root_upper = (
        min(sum(residual.values()), len(groups) + len(fixed)), 0,
        best_key[2] + sum(max(contributions[row.id][0] for row in group) for group in groups),
        best_key[3] + sum(max(contributions[row.id][1] for row in group) for group in groups),
        best_key[4], 0, len(groups) + best_key[6],
    )
    if groups and timeout_seconds > 0:
        initial = _initial_selection(groups, fixed, residual, resources, conflicts, deadline)
        best_ids = tuple(sorted(row.id for row in initial))
        best_values = stage_values(initial, residual, wait, problem.previous, problem.compare_travel)
        best_key = comparison_key(best_values)
    pending = [(fixed, groups, root_upper)] if groups else []
    while pending and monotonic() < deadline:
        selected, remaining, inherited = pending.pop()
        if inherited < best_key:
            continue
        selected_ids = tuple(sorted(row.id for row in selected))
        values = stage_values(selected, residual, wait, problem.previous, problem.compare_travel)
        key = comparison_key(values)
        if key > best_key or (key == best_key and selected_ids < best_ids):
            best_ids, best_values, best_key = selected_ids, values, key
        if not remaining:
            continue

        shift_use = Counter(row.shift_id for row in selected)
        resource_use = Counter()
        blocked = set()
        for row in selected:
            resource_use.update(dict(row.resources))
            blocked.update(conflicts.get(row.id, ()))
        free = {shift: cap - shift_use[shift] for shift, cap in residual.items()}
        possible = []
        reachable = Counter()
        for group in remaining:
            eligible = tuple(row for row in group if (
                row.id not in blocked and free[row.shift_id] > 0
                and all(resource_use[resource] + units <= resources[resource]
                        for resource, units in row.resources)
            ))
            if eligible:
                possible.append(eligible)
                reachable.update({row.shift_id for row in eligible})
        fillable = {shift: min(free[shift], reachable[shift]) for shift in residual}
        extra = min(len(possible), sum(fillable.values()))
        # A feasible extension can use at most the workers whose cheapest
        # demands fit, independently for each constrained resource.
        active_resources = {resource for group in possible for row in group
                            for resource in demands[row.id]}
        for resource in sorted(active_resources):
            minimum_demands = sorted(min(demands[row.id].get(resource, 0) for row in group)
                                     for group in possible)
            capacity_left = resources[resource] - resource_use[resource]
            extra = min(extra, sum(total <= capacity_left
                                   for total in accumulate(minimum_demands)))
        if not extra or len(selected) + extra < best_key[0]:
            continue

        # Relax clashes between remaining workers. Each shift and each
        # additive objective gets its own optimistic allocation.
        pressure = _best_possible_pressure(residual, free, fillable, extra)
        maxima = [tuple(map(max, zip(*(contributions[row.id] for row in group))))
                  for group in possible]
        tail = tuple(current + sum(sorted(column, reverse=True)[:extra])
                     for current, column in zip(key[2:], zip(*maxima)))
        upper = min(inherited, (len(selected) + extra, -pressure, *tail))
        if upper < best_key:
            continue
        if upper == best_key:
            smallest_ids = sorted(min(row.id for row in group) for group in possible)[:extra]
            if tuple(sorted((*selected_ids, *smallest_ids))) >= best_ids:
                continue

        group, *later = possible
        later = tuple(later)
        pending.append((selected, later, upper))
        pending.extend(((*selected, row), later, upper) for row in reversed(group))

    pending = [node for node in pending if node[2] >= best_key]
    status, reasons = ("FEASIBLE", ("TIMEOUT",)) if pending else ("OPTIMAL", ())
    upper_key = max((node[2] for node in pending), default=best_key)

    coverage = len(best_ids)
    used = Counter(indexed[key].shift_id for key in best_ids)
    plan = Plan(
        problem.snapshot_hash, status, best_ids, coverage,
        tuple((key, cap - used[key]) for key, cap in problem.residual),
        best_values, (coverage, upper_key[0]), reasons, forced, problem.excluded,
        certify(best_values, upper_key),
    )
    validate_plan(plan, problem)
    return plan
