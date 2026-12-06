from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest import TestCase

from yunta_opt.contracts import Candidate, Resource, Shift, Snapshot, Window, Worker
from yunta_opt.snapshot import snapshot_hash
from yunta_what_if import EconomicInput, Intervention, ScenarioRequest, evaluate_economics, simulate


BASE = datetime(2026, 12, 6, 8, tzinfo=timezone.utc)
WORK = Window(BASE + timedelta(hours=1), BASE + timedelta(hours=3))


def sample(candidates=(), resources=()):
    return Snapshot(
        "T_DEMO", 1, BASE, Window(BASE, BASE + timedelta(hours=8)),
        tuple(Worker(f"W{i:02}", (Window(BASE, BASE + timedelta(hours=8)),)) for i in range(1, 5)),
        (Shift("A", WORK, 2, WORK.start), Shift("B", WORK, 3, WORK.start)),
        resources=resources, candidates=tuple(candidates),
    )


def candidate(worker, shift, suffix="", **kwargs):
    return Candidate(f"{worker}-{shift}{suffix}", worker, shift, WORK, **kwargs)


class WhatIfTest(TestCase):
    def test_simulation_isolation_and_structured_output(self):
        snapshot = sample(resources=(Resource("BUS", 2),))
        intervention = Intervention(
            "north-stop", "ADD_PICKUP",
            (candidate("W01", "B", resources=(("BUS", 1),)),),
            assumptions=("synthetic pickup",),
        )
        before = snapshot_hash(snapshot)
        result = simulate(ScenarioRequest("S01", snapshot, (intervention,)))
        self.assertEqual(result.coverage_delta, 1)
        self.assertEqual(result.base_snapshot_hash, before)
        self.assertNotEqual(result.proposed_snapshot_hash, before)
        self.assertEqual(snapshot.candidates, ())
        self.assertEqual(result.to_dict()["schema_version"], 1)

    def test_combined_interventions_do_not_double_count_worker(self):
        snapshot = sample()
        one = Intervention("a", "ADD_PICKUP", (candidate("W01", "A"),))
        two = Intervention("b", "ADD_PICKUP", (candidate("W01", "B"),))
        result = simulate(ScenarioRequest("S01", snapshot, (one, two)))
        self.assertEqual(result.coverage_delta, 1)

    def test_economics_uses_exact_decimal_and_edge_cases(self):
        value = EconomicInput("S01", 1, "CLP", 3, 50000, 80000, 8000, "SYNTHETIC", "fixture")
        result = evaluate_economics(value)
        self.assertEqual(result.expected_journeys, Decimal("2.4"))
        self.assertEqual(result.expected_contribution_minor, Decimal("120000.0"))
        self.assertEqual(result.net_benefit_minor, Decimal("40000.0"))
        self.assertEqual(result.roi_bps, 5000)
        self.assertEqual(result.break_even_completed_journeys, 2)
        self.assertEqual(result.break_even_rate_bps, 5334)

    def test_economics_rejects_invalid_rate_and_marks_no_delta(self):
        with self.assertRaises(ValueError):
            evaluate_economics(EconomicInput("S01", 1, "CLP", 1, 10, 1, 10001, "DECLARED", "x"))
        result = evaluate_economics(EconomicInput("S01", 1, "CLP", 0, 10, 1, 10000, "DECLARED", "x"))
        self.assertIn("NO_COVERAGE_DELTA", result.reasons)


if __name__ == "__main__":
    import unittest
    unittest.main()
