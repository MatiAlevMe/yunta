from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from itertools import combinations
from random import Random
import unittest
from unittest.mock import patch

from yunta_opt import opportunity_cost, prepare, solve, validate_plan, what_if
from yunta_opt.contracts import Candidate, Commitment, Resource, Shift, Snapshot, Window, Worker
from yunta_opt.diagnostics import ScenarioChange
from yunta_opt.snapshot import snapshot_hash


BASE = datetime(2026, 12, 6, 8, tzinfo=timezone.utc)
WORK = Window(BASE + timedelta(hours=1), BASE + timedelta(hours=3))
AVAILABILITY = Window(BASE, BASE + timedelta(hours=8))


def candidate(worker, shift, *, suffix="", occupancy=WORK, **kwargs):
    return Candidate(f"{worker}-{shift}{suffix}", worker, shift, occupancy, **kwargs)


def sample(pairs=(), *, capacity=(2, 2), workers=4, **kwargs):
    return Snapshot(
        "T_DEMO", 1, BASE, AVAILABILITY,
        tuple(Worker(f"W{i:02}", (AVAILABILITY,)) for i in range(1, workers + 1)),
        tuple(Shift(key, WORK, cap, WORK.start) for key, cap in zip(("A", "B"), capacity)),
        candidates=tuple(pairs), **kwargs,
    )


def adversarial():
    return sample(candidate(worker, shift) for worker, shift in (
        ("W01", "A"), ("W01", "B"), ("W02", "A"), ("W02", "B"), ("W03", "A"), ("W04", "A"),
    ))


def exhaustive(problem):
    """Independent powerset enumeration and objective evaluation for small problems."""
    if len(problem.options) > 16:
        raise ValueError("test oracle is limited to 16 options")
    limits = dict(problem.residual)
    resources = dict(problem.resources)
    wait = dict(problem.wait)
    best = None
    for size in range(len(problem.options) + 1):
        for rows in combinations(problem.options, size):
            people = {row.worker_id for row in rows}
            if len(people) != size:
                continue
            ids = tuple(sorted(row.id for row in rows))
            if any(a in ids and b in ids for a, b in problem.conflicts):
                continue
            assigned = Counter(row.shift_id for row in rows)
            if any(assigned[shift] > limit for shift, limit in limits.items()):
                continue
            if any(sum(dict(row.resources).get(key, 0) for row in rows) > cap
                   for key, cap in resources.items()):
                continue
            loss = max((-(-1000 * (cap - assigned[key]) // cap)
                        for key, cap in limits.items() if cap > 0), default=0)
            cost = sum(row.travel_minutes for row in rows) if problem.compare_travel else 0
            key = (
                -size, loss,
                -sum(row.preference if row.preference is not None else 50 for row in rows),
                -sum(min(wait[worker], 10080) for worker in people),
                cost, len(set(problem.previous) - set(ids)),
                -sum(row.continuity for row in rows), ids,
            )
            if best is None or key < best:
                best = key
    return best[-1]


class OptimizationTest(unittest.TestCase):
    def test_t01_global_matching(self):
        problem = prepare(sample((
            candidate("W01", "A"), candidate("W01", "B"), candidate("W02", "A"),
        ), capacity=(1, 1)))
        self.assertEqual(solve(problem).option_ids, ("W01-B", "W02-A"))

    def test_f05_adversarial(self):
        problem = prepare(adversarial())
        result = solve(problem)
        self.assertEqual(result.solver_status, "OPTIMAL")
        self.assertEqual(result.bounds, (4, 4))
        self.assertEqual(result.option_ids, ("W01-B", "W02-B", "W03-A", "W04-A"))
        self.assertEqual(result.option_ids, exhaustive(problem))
        # The declared local A-first order picks W01 and W02 first.
        local_a = [row.worker_id for row in problem.options if row.shift_id == "A"][:2]
        local_b = [row for row in problem.options
                   if row.shift_id == "B" and row.worker_id not in local_a][:2]
        self.assertEqual(len(local_a) + len(local_b), 2)

    def test_t02_shared_seat(self):
        problem = prepare(sample((
            candidate("W01", "A", resources=(("BUS", 1),)),
            candidate("W02", "B", resources=(("BUS", 1),)),
        ), resources=(Resource("BUS", 1),)))
        self.assertEqual(solve(problem).coverage, 1)

    def test_t03_simultaneous_shifts(self):
        problem = prepare(sample((candidate("W01", "A"), candidate("W01", "B"))))
        self.assertEqual(solve(problem).coverage, 1)

    def test_t04_full_shift(self):
        problem = prepare(sample((candidate("W01", "A"),), capacity=(1, 1), commitments=(
            Commitment("C01", "W02", "A", WORK),
        )))
        self.assertEqual(solve(problem).deficits, (("A", 0), ("B", 1)))
        self.assertEqual(dict(problem.excluded)["W01-A"], ("SHIFT_FULL",))

    def test_t05_fixed_occupancy_uses_last_seat(self):
        problem = prepare(sample((candidate("W01", "B", resources=(("BUS", 1),)),),
                                 commitments=(Commitment("C01", "W02", "A", WORK, (("BUS", 1),)),),
                                 resources=(Resource("BUS", 1),)))
        self.assertEqual(solve(problem).coverage, 0)
        self.assertIn("TRANSPORT_CAPACITY", dict(problem.excluded)["W01-B"])

    def test_t06_structural_shortage(self):
        problem = prepare(sample(tuple(candidate(f"W{i:02}", "A") for i in range(1, 4)),
                                 capacity=(4, 4), workers=3))
        self.assertEqual(solve(problem).coverage, 3)
        self.assertEqual(dict(solve(problem).deficits), {"A": 1, "B": 4})

    def test_t07_empty_problem_and_zero_capacity(self):
        result = solve(prepare(sample(capacity=(0, 0), workers=0)))
        self.assertEqual((result.solver_status, result.coverage, result.bounds), ("OPTIMAL", 0, (0, 0)))
        self.assertEqual(result.stage_values, (0, 0, 0, 0, 0, 0, 0))

    def test_t08_invalid_input(self):
        original = adversarial()
        invalid = (
            replace(original, candidates=original.candidates * 2),
            replace(original, commitments=(Commitment("C01", "W01", "A", WORK),),
                    shifts=(replace(original.shifts[0], capacity=0), original.shifts[1])),
            replace(original, candidates=(candidate("W01", "A", resources=(("missing", 1),)),)),
            replace(original, candidates=(candidate("W01", "A", preference=101),)),
            replace(original, conflicts=(("W01-A", "missing"),)),
        )
        for snapshot in invalid:
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                prepare(snapshot)
        with self.assertRaisesRegex(ValueError, "offset"):
            Window(BASE.replace(tzinfo=None), WORK.end)

    def test_t09_preferences_never_reduce_coverage(self):
        problem = prepare(sample((
            candidate("W01", "A", preference=100), candidate("W01", "B", preference=0),
            candidate("W02", "A", preference=0),
        ), capacity=(1, 1)))
        self.assertEqual(solve(problem).option_ids, ("W01-B", "W02-A"))

    def test_t10_balance_then_preference(self):
        problem = prepare(sample((
            candidate("W01", "A", preference=100), candidate("W01", "B", preference=0),
            candidate("W02", "A", preference=100), candidate("W02", "B", preference=30),
        )))
        result = solve(problem)
        self.assertEqual(result.option_ids, ("W01-A", "W02-B"))
        self.assertEqual(result.stage_values[:3], (2, 500, 130))

    def test_t11_wait_precedes_continuity(self):
        snap = sample((candidate("W01", "A", continuity=True), candidate("W02", "A")), capacity=(1, 0))
        snap = replace(snap, workers=(snap.workers[0], replace(snap.workers[1], wait_minutes=2)))
        self.assertEqual(solve(prepare(snap)).option_ids, ("W02-A",))

    def test_t12_no_history_stays_eligible(self):
        self.assertEqual(solve(prepare(sample((candidate("W01", "A"),)))).coverage, 1)

    def test_later_objectives_prefer_travel_then_stability_then_continuity(self):
        short = candidate("W01", "A", travel_minutes=20)
        stable = candidate("W01", "A", suffix="-stable", travel_minutes=30)
        continuity = candidate("W01", "A", suffix="-return", travel_minutes=30, continuity=True)
        snap = sample((short, stable, continuity), previous_ids=(stable.id,))
        self.assertEqual(solve(prepare(snap)).option_ids, (short.id,))
        equal_travel = replace(snap, candidates=(replace(short, travel_minutes=30), stable, continuity))
        self.assertEqual(solve(prepare(equal_travel)).option_ids, (stable.id,))
        no_previous = replace(equal_travel, previous_ids=())
        self.assertEqual(solve(prepare(no_previous)).option_ids, (continuity.id,))

    def test_t13_stale_preliminary_option_drops_without_moving_commitment(self):
        snap = sample((candidate("W01", "B"), candidate("W02", "B")),
                      commitments=(Commitment("C01", "W01", "A", WORK),),
                      previous_ids=("W01-B",))
        problem = prepare(snap)
        self.assertFalse(problem.previous)
        self.assertEqual(dict(problem.excluded)["W01-B"], ("ALREADY_COMMITTED",))
        self.assertEqual(solve(problem).option_ids, ("W02-B",))

    def test_t14_certified_opportunity_cost(self):
        problem = prepare(adversarial())
        answer = opportunity_cost(problem, "W01-A")
        self.assertEqual((answer.baseline.coverage, answer.alternative.coverage, answer.coverage_delta),
                         (4, 3, 1))
        self.assertIn("W01-A", answer.alternative.option_ids)
        self.assertEqual(answer.baseline.snapshot_hash, answer.alternative.snapshot_hash)

    def test_t15_timeout_and_no_option_cutoff(self):
        problem = prepare(adversarial())
        timed = solve(problem, timeout_seconds=0)
        self.assertEqual((timed.solver_status, timed.reasons, timed.bounds),
                         ("FEASIBLE", ("TIMEOUT",), (0, 4)))
        validate_plan(timed, problem)
        self.assertIsNone(opportunity_cost(problem, "W01-A", timeout_seconds=0).coverage_delta)
        large = prepare(sample(candidate("W01", "A", suffix=f"-{i:02}") for i in range(25)))
        solved = solve(large)
        self.assertEqual((solved.solver_status, solved.coverage, solved.bounds), ("OPTIMAL", 1, (1, 1)))
        self.assertTrue(all(bound.proven for bound in solved.objective_bounds))
        self.assertFalse(timed.objective_bounds[0].proven)
        self.assertIsNone(timed.objective_bounds[1].upper)
        with self.assertRaises(ValueError):
            solve(problem, timeout_seconds=float("nan"))

    def test_scale_with_many_workers_shared_resource_and_canonical_tie(self):
        problem = prepare(sample(
            (candidate(f"W{i:03}", "A", resources=(("BUS", 1),)) for i in range(100, 200)),
            workers=199, capacity=(20, 0), resources=(Resource("BUS", 10),),
        ))
        result = solve(problem)
        self.assertEqual(result.solver_status, "OPTIMAL")
        self.assertEqual(result.option_ids, tuple(f"W{i}-A" for i in range(100, 110)))
        self.assertTrue(all(bound.proven for bound in result.objective_bounds))

    def test_timeout_bounds_contain_exact_optimum(self):
        problem = prepare(adversarial())
        exact = solve(problem)
        partial = []
        for budget in range(1, 15):
            ticks = iter(range(100))
            with patch("yunta_opt.solver.monotonic", side_effect=lambda: next(ticks)):
                result = solve(problem, timeout_seconds=budget)
            validate_plan(result, problem)
            if result.solver_status == "FEASIBLE":
                partial.append(result)
            for certificate, optimum in zip(result.objective_bounds, exact.stage_values):
                if certificate.lower is not None:
                    self.assertLessEqual(certificate.lower, optimum)
                    self.assertLessEqual(optimum, certificate.upper)
        self.assertTrue(any(result.coverage > 0 for result in partial))
        self.assertTrue(any(result.objective_bounds[0].proven for result in partial))

    def test_scale_balance_with_two_alternatives_per_worker(self):
        problem = prepare(sample(
            (candidate(f"W{i:02}", shift) for i in range(1, 41) for shift in ("A", "B")),
            workers=40, capacity=(60, 60),
        ))
        result = solve(problem)
        self.assertEqual(result.solver_status, "OPTIMAL")
        self.assertEqual(result.deficits, (("A", 40), ("B", 40)))

    def test_t16_what_if_respects_seats_and_preserves_snapshot(self):
        snap = sample(capacity=(0, 3), resources=(Resource("BUS", 2),))
        before = snapshot_hash(snap)
        change = ScenarioChange(tuple(
            candidate(f"W{i:02}", "B", resources=(("BUS", 1),)) for i in range(1, 4)
        ))
        comparison = what_if(snap, change)
        self.assertEqual(comparison.coverage_delta, 2)
        self.assertEqual(comparison.baseline.snapshot_hash, before)
        self.assertNotEqual(comparison.alternative.snapshot_hash, before)
        self.assertEqual(snapshot_hash(snap), before)
        self.assertEqual(snap.candidates, ())

    def test_t17_what_if_recomputes_combined_gain(self):
        snap = sample()
        first, second = candidate("W01", "A"), candidate("W01", "B")
        self.assertEqual(what_if(snap, ScenarioChange((first,))).coverage_delta, 1)
        self.assertEqual(what_if(snap, ScenarioChange((second,))).coverage_delta, 1)
        self.assertEqual(what_if(snap, ScenarioChange((first, second))).coverage_delta, 1)

    def test_canonical_hash_and_deterministic_tie_break(self):
        snap = adversarial()
        same_as_of = BASE.astimezone(timezone(timedelta(hours=-3)))
        reordered = replace(snap, workers=snap.workers[::-1], shifts=snap.shifts[::-1],
                            candidates=snap.candidates[::-1], as_of=same_as_of)
        self.assertEqual(solve(prepare(snap)), solve(prepare(reordered)))
        same_worker = sample((candidate("W01", "A", suffix="-b"), candidate("W01", "A", suffix="-a")))
        self.assertEqual(solve(prepare(same_worker)).option_ids, ("W01-A-a",))
        self.assertNotEqual(snapshot_hash(snap), snapshot_hash(replace(snap, version=2)))

    def test_half_open_window_and_trip_overlap_with_commitment(self):
        second = Window(WORK.end, WORK.end + timedelta(hours=1))
        overlap = Window(WORK.end - timedelta(minutes=10), second.end)
        snap = sample((candidate("W01", "B", occupancy=second),
                       candidate("W01", "B", suffix="-trip", occupancy=overlap)),
                      commitments=(Commitment("C01", "W01", "A", WORK),))
        shifted = replace(snap.shifts[1], window=second, cutoff=second.start)
        problem = prepare(replace(snap, shifts=(snap.shifts[0], shifted)))
        self.assertEqual(solve(problem).option_ids, ("W01-B",))
        self.assertEqual(dict(problem.excluded)["W01-B-trip"], ("ALREADY_COMMITTED",))

    def test_validator_detects_fabricated_plans(self):
        problem = prepare(adversarial())
        plan = solve(problem)
        for forged, reason in (
            (replace(plan, snapshot_hash="stale"), "snapshot hash"),
            (replace(plan, option_ids=("W01-A", "W01-A")), "duplicate"),
            (replace(plan, option_ids=("W01-A", "W01-B")), "multiple proposals"),
            (replace(plan, option_ids=("W01-A", "W02-A", "W03-A")), "shift capacity"),
            (replace(plan, coverage=11), "coverage"),
            (replace(plan, deficits=()), "deficits"),
            (replace(plan, stage_values=()), "stage values"),
            (replace(plan, bounds=(4, 5)), "coverage bounds"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                validate_plan(forged, problem)
        options = (candidate("W01", "A", resources=(("BUS", 1),)),
                   candidate("W02", "B", resources=(("BUS", 1),)))
        for snap, reason in (
            (sample(options, resources=(Resource("BUS", 1),)), "resource capacity"),
            (sample(options, resources=(Resource("BUS", 2),), conflicts=(("W01-A", "W02-B"),)),
             "incompatible options"),
        ):
            problem = prepare(snap)
            self.assertEqual(solve(problem).coverage, 1)
            forged = replace(solve(problem), option_ids=("W01-A", "W02-B"))
            with self.assertRaisesRegex(ValueError, reason):
                validate_plan(forged, problem)

    def test_unknown_data_explained_and_unknown_travel_criterion_neutral(self):
        snap = sample((candidate("W01", "A", occupancy=None), candidate("W02", "A"),
                       candidate("W03", "A", travel_minutes=0)), capacity=(1, 0))
        snap = replace(snap, workers=(replace(snap.workers[0], availability=None), *snap.workers[1:]))
        problem = prepare(snap)
        self.assertEqual(dict(problem.excluded)["W01-A"],
                         ("UNKNOWN_AVAILABILITY", "UNKNOWN_TRANSPORT"))
        self.assertEqual(solve(problem).excluded, problem.excluded)
        self.assertEqual(solve(problem).option_ids, ("W02-A",))
        self.assertEqual(opportunity_cost(problem, "W01-A").alternative.solver_status, "INFEASIBLE")

    def test_exact_matches_enumeration_up_to_sixteen_options(self):
        rng = Random(506)
        for count in (1, 2, 4, 6, 8, 10, 12, 14, 16):
            options = [
                candidate(f"W{i // 2 + 1:02}", ("A", "B")[i % 2],
                          preference=rng.randint(0, 100), travel_minutes=rng.randint(0, 90),
                          continuity=bool(rng.getrandbits(1)), resources=(("BUS", i % 3 + 1),))
                for i in range(count)
            ]
            rng.shuffle(options)
            snap = sample(options, workers=8, capacity=(3, 3), resources=(Resource("BUS", 7),),
                          conflicts=((options[0].id, options[-1].id),) if count > 1 else (),
                          previous_ids=(options[-1].id,))
            snap = replace(snap, workers=tuple(replace(w, wait_minutes=rng.randint(0, 30))
                                                for w in snap.workers))
            problem = prepare(snap)
            with self.subTest(count=count):
                result = solve(problem)
                self.assertEqual(result.solver_status, "OPTIMAL")
                self.assertEqual(result.option_ids, exhaustive(problem))
                validate_plan(result, problem)


if __name__ == "__main__":
    unittest.main()
