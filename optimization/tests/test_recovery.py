from dataclasses import replace
from datetime import timedelta
import unittest

from test_engine import BASE, WORK, adversarial, candidate, sample
from yunta_opt.contracts import Commitment, Resource, Window
from yunta_opt.options import prepare
from yunta_opt.recovery import (
    RecoveryAttempt,
    Vacancy,
    advance_recovery,
    assess_recovery,
    plan_recovery,
    rank_recovery_candidates,
    recommend_continuity,
)


def assess(snapshot, **kwargs):
    defaults = dict(cutoff_at=WORK.start, first_yes={}, attempted=(),
                    attempt_count=0, max_attempts=5, has_active_offer=False)
    return assess_recovery(snapshot, "A", **(defaults | kwargs))


class RecoveryTest(unittest.TestCase):
    def test_fifo_survives_counterfactual_coverage_loss(self):
        snapshot = adversarial()
        result = assess(snapshot, first_yes={"W01": BASE, "W03": BASE})
        self.assertEqual(result.option.id, "W01-A")
        self.assertEqual(result.valid_until, WORK.start)
        self.assertEqual(result.reason, "FIFO_COMPATIBLE")
        self.assertEqual(result.diagnostic.baseline.coverage, 4)
        self.assertEqual(result.diagnostic.alternative.coverage, 3)
        self.assertEqual(result.diagnostic.coverage_delta, 1)
        self.assertEqual(result.snapshot_hash, result.diagnostic.alternative.snapshot_hash)
        self.assertEqual(assess(snapshot, first_yes={"W03": BASE, "W01": BASE}), result)

    def test_fifo_by_persisted_reception_then_without_response(self):
        snapshot = adversarial()
        result = assess(snapshot, first_yes={"W03": BASE, "W04": BASE - timedelta(minutes=1)})
        self.assertEqual(result.option.worker_id, "W04")
        advanced = assess(snapshot, first_yes={"W04": BASE}, attempted=("W04",), attempt_count=1)
        self.assertEqual(advanced.option.worker_id, "W01")
        self.assertIn(("W04-A", ("ALREADY_ATTEMPTED",)), advanced.exclusions)

    def test_guards_for_active_cutoff_attempts_stale_and_full(self):
        snapshot = adversarial()
        cases = (
            (snapshot, {"has_active_offer": True}, "ACTIVE_OFFER"),
            (snapshot, {"cutoff_at": BASE}, "CUTOFF_PASSED"),
            (snapshot, {"attempt_count": 5}, "ATTEMPT_LIMIT"),
            (snapshot, {"expected_snapshot_hash": "old"}, "STALE_SNAPSHOT"),
            (sample(capacity=(0, 2)), {}, "NO_RESIDUAL_CAPACITY"),
        )
        for source, changes, reason in cases:
            with self.subTest(reason=reason):
                decision = assess(source, **changes)
                self.assertEqual(decision.reason, reason)
                self.assertIsNone(decision.option)
                self.assertIsNone(decision.diagnostic)

    def test_travel_cutoff_and_shared_resource(self):
        cutoff_now = Window(BASE, WORK.end)
        snapshot = sample(
            (candidate("W01", "A", occupancy=cutoff_now),
             candidate("W02", "A", resources=(("BUS", 1),))),
            resources=(Resource("BUS", 1),),
            commitments=(Commitment("C01", "W03", "B", WORK, (("BUS", 1),)),),
        )
        result = assess(snapshot)
        self.assertEqual(result.reason, "NO_ELIGIBLE_CANDIDATE")
        self.assertIn(("W01-A", ("TRAVEL_CUTOFF_PASSED",)), result.exclusions)
        self.assertIn(("W02-A", ("TRANSPORT_CAPACITY",)), result.exclusions)

    def test_timeout_retains_fifo_and_honest_bounds(self):
        snapshot = adversarial()
        result = assess(snapshot, timeout_seconds=0,
                        expected_snapshot_hash=prepare(snapshot).snapshot_hash)
        self.assertEqual(result.option.id, "W01-A")
        self.assertEqual(result.diagnostic.baseline.solver_status, "FEASIBLE")
        self.assertIsNone(result.diagnostic.coverage_delta)

    def test_invalid_queue_facts(self):
        with self.assertRaisesRegex(ValueError, "after snapshot"):
            assess(adversarial(), first_yes={"W01": BASE + timedelta(seconds=1)})
        with self.assertRaisesRegex(ValueError, "attempt count"):
            assess(adversarial(), attempted=("W01",))

    def test_continuity_requires_request_and_nonoverlapping_travel(self):
        next_work = Window(WORK.end + timedelta(hours=1), WORK.end + timedelta(hours=2))
        feasible = Window(WORK.end, next_work.end)
        overlapping = Window(WORK.end - timedelta(minutes=1), next_work.end)
        snapshot = sample(
            (candidate("W01", "B", occupancy=feasible),
             candidate("W01", "B", occupancy=overlapping, suffix="-early"),
             candidate("W02", "B", occupancy=feasible)),
            commitments=(Commitment("C01", "W01", "A", WORK),),
        )
        snapshot = replace(snapshot, shifts=(
            snapshot.shifts[0],
            replace(snapshot.shifts[1], window=next_work, cutoff=next_work.start),
        ))
        self.assertEqual(recommend_continuity(snapshot, "C01", requested=False), ())
        options = recommend_continuity(snapshot, "C01", requested=True)
        self.assertEqual(tuple(option.id for option in options), ("W01-B",))

    def test_vacancy_plan_and_terminal_advancement_are_idempotent(self):
        snapshot = adversarial()
        vacancy = Vacancy("V01", "A", WORK.start, attempts=(RecoveryAttempt("W01", 1),))
        decision = plan_recovery(snapshot, vacancy, first_yes={"W01": BASE})
        self.assertEqual(decision.option.worker_id, "W02")
        self.assertEqual(decision.attempt_no, 2)
        declined = advance_recovery(vacancy, "DECLINED")
        self.assertEqual(declined.status, "OPEN")
        self.assertIsNone(declined.active_offer_worker_id)
        self.assertEqual(advance_recovery(declined, "DECLINED"), declined)

    def test_vacancy_guards_status_and_attempt_limit(self):
        snapshot = adversarial()
        closed = plan_recovery(snapshot, Vacancy("V01", "A", WORK.start, status="CLOSED"), first_yes={})
        self.assertEqual(closed.reason, "CLOSED")
        exhausted = Vacancy(
            "V01", "A", WORK.start, max_attempts=1,
            attempts=(RecoveryAttempt("W01", 1, "DECLINED"),),
        )
        self.assertEqual(plan_recovery(snapshot, exhausted, first_yes={}).reason, "ATTEMPT_LIMIT")

    def test_candidate_order_is_deterministic_and_excludes_attempted_workers(self):
        snapshot = adversarial()
        ranked = rank_recovery_candidates(snapshot, "A", first_yes={"W03": BASE})
        self.assertEqual(tuple(row.id for row in ranked), ("W03-A", "W01-A", "W02-A", "W04-A"))
        ranked_again = rank_recovery_candidates(snapshot, "A", first_yes={"W03": BASE})
        self.assertEqual(ranked, ranked_again)
