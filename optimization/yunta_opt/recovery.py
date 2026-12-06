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
    )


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
