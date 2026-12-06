"""Read-only F07 decisions for the Core's future RecoveryService."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime

from .contracts import Candidate, Snapshot, integer, utc
from .diagnostics import Comparison, opportunity_cost
from .options import prepare
from .solver import DEFAULT_TIMEOUT_SECONDS


@dataclass(frozen=True)
class RecoveryDecision:
    snapshot_hash: str
    reason: str
    option: Candidate | None = None
    valid_until: datetime | None = None
    diagnostic: Comparison | None = None
    exclusions: tuple[tuple[str, tuple[str, ...]], ...] = ()
    attempt_no: int | None = None
    candidate_order: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecoveryAttempt:
    """Immutable attempt facts read from the Core transaction log."""

    worker_id: str
    attempt_no: int
    outcome: str = "OFFERED"

    def __post_init__(self):
        integer(self.attempt_no, "attempt number", 1)
        if self.outcome not in {"OFFERED", "DECLINED", "EXPIRED", "FAILED", "ACCEPTED"}:
            raise ValueError("unknown recovery attempt outcome")


@dataclass(frozen=True)
class Vacancy:
    """Read model for one F07 vacancy; persistence remains the Core's job."""

    id: str
    shift_id: str
    cutoff_at: datetime
    status: str = "OPEN"
    attempts: tuple[RecoveryAttempt, ...] = ()
    max_attempts: int = 5
    active_offer_worker_id: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "cutoff_at", utc(self.cutoff_at))
        integer(self.max_attempts, "maximum attempts", 1)
        if self.status not in {"OPEN", "OFFERING", "RECOVERED", "UNFILLED", "CLOSED"}:
            raise ValueError("unknown vacancy status")
        numbers = [attempt.attempt_no for attempt in self.attempts]
        if len(numbers) != len(set(numbers)):
            raise ValueError("duplicate recovery attempt number")


def assess_recovery(
    snapshot: Snapshot,
    shift_id: str,
    *,
    cutoff_at: datetime,
    first_yes: Mapping[str, datetime],
    attempted: Collection[str],
    attempt_count: int,
    max_attempts: int,
    has_active_offer: bool,
    expected_snapshot_hash: str | None = None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> RecoveryDecision:
    """Evaluate one open vacancy using state already read by the Core.

    The caller scopes the snapshot to the tenant and supplies the target queue.
    Alternatives going into F05 must include travel and margins in occupancy.
    `first_yes` carries persisted reception times, never client timestamps.
    """
    integer(attempt_count, "attempt count")
    integer(max_attempts, "maximum attempts", 1)
    if attempt_count < len(set(attempted)):
        raise ValueError("attempt count is smaller than attempted workers")
    if type(has_active_offer) is not bool:
        raise ValueError("active offer flag must be boolean")
    cutoff = utc(cutoff_at)
    problem = prepare(snapshot)
    shifts = {shift.id: shift for shift in snapshot.shifts}
    if shift_id not in shifts:
        raise ValueError("unknown shift")
    target = shifts[shift_id]
    cutoff = min(cutoff, target.cutoff)
    received = {worker_id: utc(timestamp) for worker_id, timestamp in first_yes.items()}
    if any(timestamp > snapshot.as_of for timestamp in received.values()):
        raise ValueError("response received after snapshot time")

    if expected_snapshot_hash is not None and expected_snapshot_hash != problem.snapshot_hash:
        return RecoveryDecision(problem.snapshot_hash, "STALE_SNAPSHOT")
    if snapshot.as_of >= cutoff:
        return RecoveryDecision(problem.snapshot_hash, "CUTOFF_PASSED")
    if shift_id not in dict(problem.residual):
        return RecoveryDecision(problem.snapshot_hash, "SHIFT_CLOSED")
    if dict(problem.residual)[shift_id] == 0:
        return RecoveryDecision(problem.snapshot_hash, "NO_RESIDUAL_CAPACITY")
    if has_active_offer:
        return RecoveryDecision(problem.snapshot_hash, "ACTIVE_OFFER")
    if attempt_count >= max_attempts:
        return RecoveryDecision(problem.snapshot_hash, "ATTEMPT_LIMIT")

    target_ids = {row.id for row in snapshot.candidates if row.shift_id == shift_id}
    exclusions = [(key, reasons) for key, reasons in problem.excluded if key in target_ids]
    eligible = []
    for row in problem.options:
        if row.shift_id != shift_id:
            continue
        valid_until = min(cutoff, row.occupancy.start)
        reasons = []
        if row.worker_id in attempted:
            reasons.append("ALREADY_ATTEMPTED")
        if snapshot.as_of >= valid_until:
            reasons.append("TRAVEL_CUTOFF_PASSED")
        if reasons:
            exclusions.append((row.id, tuple(reasons)))
        else:
            eligible.append((row, valid_until))
    exclusions = tuple(sorted(exclusions))
    if not eligible:
        return RecoveryDecision(problem.snapshot_hash, "NO_ELIGIBLE_CANDIDATE", exclusions=exclusions)

    def fifo(item):
        row, _ = item
        timestamp = received.get(row.worker_id)
        return timestamp is None, timestamp or snapshot.as_of, row.worker_id, row.id

    option, valid_until = min(eligible, key=fifo)
    diagnostic = opportunity_cost(problem, option.id, timeout_seconds=timeout_seconds)
    return RecoveryDecision(
        problem.snapshot_hash, "FIFO_COMPATIBLE", option, valid_until, diagnostic, exclusions,
        attempt_no=attempt_count + 1,
        candidate_order=tuple(row.id for row, _ in sorted(eligible, key=fifo)),
    )


def plan_recovery(
    snapshot: Snapshot,
    vacancy: Vacancy,
    *,
    first_yes: Mapping[str, datetime],
    expected_snapshot_hash: str | None = None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> RecoveryDecision:
    """Plan the next offer from a vacancy read model, without side effects.

    This is the complete pure decision boundary used by a future RecoveryService:
    callers persist the returned attempt/offer atomically and re-check the hash.
    """
    if vacancy.status != "OPEN":
        problem = prepare(snapshot)
        return RecoveryDecision(problem.snapshot_hash, vacancy.status)
    attempted = {attempt.worker_id for attempt in vacancy.attempts}
    offered = vacancy.active_offer_worker_id is not None
    return assess_recovery(
        snapshot,
        vacancy.shift_id,
        cutoff_at=vacancy.cutoff_at,
        first_yes=first_yes,
        attempted=attempted,
        attempt_count=len(vacancy.attempts),
        max_attempts=vacancy.max_attempts,
        has_active_offer=offered or vacancy.status == "OFFERING",
        expected_snapshot_hash=expected_snapshot_hash,
        timeout_seconds=timeout_seconds,
    )


def advance_recovery(vacancy: Vacancy, outcome: str) -> Vacancy:
    """Apply one idempotent terminal outcome to an immutable vacancy read model."""
    if outcome not in {"DECLINED", "EXPIRED", "FAILED", "ACCEPTED"}:
        raise ValueError("outcome must be terminal")
    if not vacancy.attempts:
        raise ValueError("vacancy has no attempt to advance")
    current = max(vacancy.attempts, key=lambda attempt: attempt.attempt_no)
    if current.outcome != "OFFERED":
        return vacancy
    updated = tuple(
        RecoveryAttempt(attempt.worker_id, attempt.attempt_no, outcome)
        if attempt.attempt_no == current.attempt_no else attempt
        for attempt in vacancy.attempts
    )
    status = "RECOVERED" if outcome == "ACCEPTED" else (
        "UNFILLED" if len(updated) >= vacancy.max_attempts else "OPEN"
    )
    return Vacancy(
        vacancy.id,
        vacancy.shift_id,
        vacancy.cutoff_at,
        status=status,
        attempts=updated,
        max_attempts=vacancy.max_attempts,
        active_offer_worker_id=None,
    )


def rank_recovery_candidates(
    snapshot: Snapshot,
    shift_id: str,
    *,
    first_yes: Mapping[str, datetime],
    attempted: Collection[str] = (),
) -> tuple[Candidate, ...]:
    """Expose deterministic FIFO-compatible ordering for diagnostics and UI."""
    shift = next((row for row in snapshot.shifts if row.id == shift_id), None)
    if shift is None:
        raise ValueError("unknown shift")
    decision = assess_recovery(
        snapshot, shift_id, cutoff_at=shift.cutoff,
        first_yes=first_yes, attempted=attempted, attempt_count=len(set(attempted)),
        max_attempts=max(1, len(snapshot.candidates) + 1), has_active_offer=False,
    )
    if decision.option is None:
        return ()
    options = {row.id: row for row in snapshot.candidates}
    return tuple(options[row_id] for row_id in decision.candidate_order if row_id in options)


def recommend_continuity(
    snapshot: Snapshot, commitment_id: str, *, requested: bool,
) -> tuple[Candidate, ...]:
    """Return feasible future routes for the requesting worker on a fixed commitment."""
    if requested is not True:
        return ()
    problem = prepare(snapshot)
    commitment = next((row for row in snapshot.commitments if row.id == commitment_id), None)
    if commitment is None:
        raise ValueError("unknown commitment")
    return tuple(sorted(
        (option for option in problem.options
         if option.worker_id == commitment.worker_id
         and option.occupancy.start >= commitment.occupancy.end
         and option.occupancy.start > snapshot.as_of),
        key=lambda option: (option.occupancy.start, option.id),
    ))
