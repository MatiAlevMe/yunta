"""Benchmark sintético de F05, F07 y What-If con semillas reproducibles."""

from __future__ import annotations

import argparse
import json
import math
import platform
import random
import tracemalloc
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from time import perf_counter

from yunta_opt.contracts import Candidate, Commitment, Resource, Shift, Snapshot, Window, Worker
from yunta_opt.options import prepare
from yunta_opt.recovery import Vacancy, plan_recovery
from yunta_opt.solver import solve
from yunta_opt.validator import validate_plan
from yunta_what_if import Intervention, ScenarioRequest, simulate

BASE = datetime(2026, 1, 1, 8, tzinfo=UTC)
SIZES = {"small": (50, 5), "medium": (200, 15), "large": (500, 30), "stress": (1000, 50)}
PROFILES = {
    "balanced": (0.85, 0.75, 0.65, 0.80, 3, 0.10),
    "restricted": (0.62, 0.45, 0.90, 0.45, 5, 0.25),
    "dense": (0.95, 0.92, 1.05, 0.70, 8, 0.18),
}


def generate(workers: int, shifts: int, profile: str, seed: int) -> Snapshot:
    rng = random.Random(seed)
    availability, compatibility, demand, transport, options, _ = PROFILES[profile]
    horizon = Window(BASE, BASE + timedelta(hours=24))
    skills = ("riego", "poda", "cosecha")
    people = tuple(
        Worker(f"W-{i:04}", (horizon,) if rng.random() < availability else None,
               tuple(skill for skill in skills if rng.random() < compatibility),
               rng.random() < 0.95, rng.randint(0, 90))
        for i in range(workers)
    )
    faenas = []
    resources = []
    for i in range(shifts):
        start = BASE + timedelta(hours=3 + (i % 3) * 3)
        capacity = max(1, round(workers / shifts * demand * rng.uniform(0.75, 1.25)))
        faenas.append(Shift(f"F-{i:03}", Window(start, start + timedelta(hours=3)),
                            capacity, start - timedelta(minutes=30), (skills[i % len(skills)],)))
        resources.append(Resource(f"BUS-{i:03}", max(1, round(capacity * transport))))
    alternatives = []
    for person in people:
        for i in rng.sample(range(shifts), min(shifts, options)):
            faena = faenas[i]
            own = rng.random() < 0.30
            occupation = faena.window if own else Window(faena.window.start - timedelta(minutes=30), faena.window.end)
            alternatives.append(Candidate(f"{person.id}:{faena.id}", person.id, faena.id, occupation,
                                          () if own else ((resources[i].id, 1),),
                                          preference=rng.randrange(4), continuity=rng.random() < 0.15))
    return Snapshot("T-BENCH", 1, BASE, horizon, people, tuple(faenas), tuple(resources), tuple(alternatives))


def fifo(problem, received):
    """Primer turno de llegada sobre las opciones elegibles y sus capacidades reales."""
    residual, resources = dict(problem.residual), dict(problem.resources)
    used, selected = set(), []
    conflicts = defaultdict(set)
    for left, right in problem.conflicts:
        conflicts[left].add(right)
        conflicts[right].add(left)
    blocked = set()
    for row in sorted(problem.options, key=lambda option: (received[option.worker_id], option.worker_id, option.id)):
        if (row.worker_id in used or row.id in blocked or residual[row.shift_id] == 0
                or any(resources[resource] < count for resource, count in row.resources)):
            continue
        selected.append(row)
        used.add(row.worker_id)
        blocked.update(conflicts[row.id])
        residual[row.shift_id] -= 1
        for resource, count in row.resources:
            resources[resource] -= count
    return selected


def _timed(call):
    start = perf_counter()
    value = call()
    return value, (perf_counter() - start) * 1000


def _plan_metrics(plan):
    return {"status": plan.solver_status, "coverage": plan.coverage, "bounds": plan.bounds,
            "coverage_gap": plan.bounds[1] - plan.bounds[0] if plan.bounds is not None else None,
            "reason_codes": plan.reasons}


def _check_selected(rows, problem):
    shifts = Counter(row.shift_id for row in rows)
    resources = Counter()
    for row in rows:
        resources.update(dict(row.resources))
    return sum((
        len({row.worker_id for row in rows}) != len(rows),
        any(count > dict(problem.residual)[key] for key, count in shifts.items()),
        any(count > dict(problem.resources)[key] for key, count in resources.items()),
    ))


def run_case(workers, shifts, profile, seed, budget):
    snapshot = generate(workers, shifts, profile, seed)
    rng = random.Random(seed + 10000)
    received = {row.id: BASE - timedelta(seconds=rng.randrange(3600)) for row in snapshot.workers}
    problem, prepare_ms = _timed(lambda: prepare(snapshot))
    baseline, fifo_ms = _timed(lambda: fifo(problem, received))
    plan, solve_ms = _timed(lambda: solve(problem, timeout_seconds=budget))
    deadline_plan, timeout_ms = _timed(lambda: solve(problem, timeout_seconds=0))
    validate_plan(plan, problem)
    validate_plan(deadline_plan, problem)

    cancellation_rate = PROFILES[profile][-1]
    cancelled = rng.sample(baseline, min(len(baseline), max(1, round(len(baseline) * cancellation_rate))))
    cancelled_ids = {row.id for row in cancelled}
    cancelled_workers = {row.worker_id for row in cancelled}
    commitments = tuple(Commitment(f"C-{row.id}", row.worker_id, row.shift_id, row.occupancy, row.resources)
                        for row in baseline if row.id not in cancelled_ids)
    recoverable = replace(
        snapshot, commitments=commitments,
        candidates=tuple(row for row in snapshot.candidates if row.worker_id not in cancelled_workers),
    )
    recovery_wall = 0.0
    decisions = Counter()
    violations = _check_selected(baseline, problem)
    for row in cancelled[:3]:
        cutoff = next(shift.cutoff for shift in snapshot.shifts if shift.id == row.shift_id)
        vacancy = Vacancy(f"V-{row.id}", row.shift_id, cutoff)
        decision, elapsed = _timed(lambda: plan_recovery(recoverable, vacancy, first_yes=received,
                                                        include_diagnostic=False))
        recovery_wall += elapsed
        decisions[decision.reason] += 1
        if decision.option is not None:
            allowed = prepare(recoverable)
            eligible = [candidate for candidate in allowed.options if candidate.shift_id == row.shift_id]
            first = min(eligible, key=lambda candidate: (received[candidate.worker_id], candidate.worker_id, candidate.id))
            violations += decision.option != first or decision.valid_until <= snapshot.as_of

    extra_resource = snapshot.resources[0].id
    intervention = Intervention("BENCH-ADD", "ADD_PICKUP", extra_capacity=((extra_resource, 2),),
                                assumptions=("Dos asientos sintéticos adicionales",))
    scenario, what_if_ms = _timed(lambda: simulate(
        ScenarioRequest("BENCH", snapshot, (intervention,), timeout_seconds=budget)
    ))
    hypothetical = replace(snapshot, resources=tuple(
        replace(row, capacity=row.capacity + 2) if row.id == extra_resource else row for row in snapshot.resources
    ))
    validate_plan(scenario.proposed, prepare(hypothetical))
    return {
        "seed": seed, "profile": profile, "demand": sum(row.capacity for row in snapshot.shifts),
        "candidates": len(snapshot.candidates), "eligible_candidates": len(problem.options),
        "f05": {**_plan_metrics(plan), "prepare_ms": prepare_ms, "solver_ms": solve_ms,
                "wall_ms": prepare_ms + solve_ms, "fifo_coverage": len(baseline), "fifo_ms": fifo_ms,
                "zero_budget": {**_plan_metrics(deadline_plan), "wall_ms": timeout_ms}},
        "f07": {"cancellations_generated": len(cancelled), "vacancies_sampled": sum(decisions.values()),
                "decisions": dict(decisions), "wall_ms": recovery_wall},
        "what_if": {"status": scenario.status.value, "wall_ms": what_if_ms,
                    "baseline": _plan_metrics(scenario.baseline), "alternative": _plan_metrics(scenario.proposed),
                    "certified_delta": scenario.coverage_delta},
        "invariant_violations": violations,
    }


def _memory(workers, shifts, budget, seed):
    tracemalloc.start()
    try:
        snapshot = generate(workers, shifts, "dense", seed)
        solve(prepare(snapshot), timeout_seconds=budget)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def _latencies(values):
    ordered = sorted(values)
    return {"p50": round(median(ordered), 3), "p95": round(ordered[math.ceil(len(ordered) * 0.95) - 1], 3),
            "max": round(ordered[-1], 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3, help="réplicas por perfil y tamaño")
    parser.add_argument("--solver-budget", type=float, default=0.25, help="segundos por llamada al solver")
    parser.add_argument("--seed", type=int, default=61026)
    args = parser.parse_args()
    if args.repeats < 1 or not math.isfinite(args.solver_budget) or args.solver_budget < 0:
        parser.error("repeats debe ser positivo y solver-budget debe ser finito y no negativo")
    report = {"provenance": "SYNTHETIC", "python": platform.python_version(), "platform": platform.platform(),
              "repeats_per_profile": args.repeats, "solver_budget_seconds": args.solver_budget, "sizes": {}}
    for name, (workers, shifts) in SIZES.items():
        cases = [run_case(workers, shifts, profile, args.seed + profile_index * 100 + repeat, args.solver_budget)
                 for profile_index, profile in enumerate(PROFILES) for repeat in range(args.repeats)]
        summary = {
            "workers": workers, "shifts": shifts,
            "latency_ms": {key: _latencies([case[key]["wall_ms"] for case in cases])
                           for key in ("f05", "f07", "what_if")},
            "f05_optimal_fraction": sum(case["f05"]["status"] == "OPTIMAL" for case in cases) / len(cases),
            "what_if_optimal_fraction": sum(case["what_if"]["status"] == "OPTIMAL" for case in cases) / len(cases),
            "f05_peak_python_bytes_dense": _memory(workers, shifts, args.solver_budget, args.seed + 200),
            "invariant_violations": sum(case["invariant_violations"] for case in cases),
        }
        report["sizes"][name] = {**summary, "cases": cases}
        print(name, json.dumps(summary), flush=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return int(any(size["invariant_violations"] for size in report["sizes"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
