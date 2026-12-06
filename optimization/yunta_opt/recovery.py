"""Read-only F07 decisions for the Core's future RecoveryService."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass, replace
from datetime import datetime

from .contracts import Candidate, Snapshot, integer, utc
from .diagnostics import Comparison, opportunity_cost
from .options import prepare
from .solver import DEFAULT_TIMEOUT_SECONDS


TERMINAL_OUTCOMES = frozenset({"DECLINED", "EXPIRED", "FAILED", "ACCEPTED"})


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
    vacancy_id: str | None = None
    tenant_id: str | None = None


@dataclass(frozen=True)
class RecoveryAttempt:
    """Immutable attempt facts read from the Core transaction log."""

    worker_id: str
    attempt_no: int
    outcome: str = "OFFERED"
    expires_at: datetime | None = None
    offered_at: datetime | None = None

    def __post_init__(self):
        integer(self.attempt_no, "attempt number", 1)
        if self.expires_at is not None:
            object.__setattr__(self, "expires_at", utc(self.expires_at))
        if self.offered_at is not None:
            object.__setattr__(self, "offered_at", utc(self.offered_at))
            if self.expires_at is None or self.offered_at >= self.expires_at:
                raise ValueError("offer opening must precede expiry")
        if self.outcome != "OFFERED" and self.outcome not in TERMINAL_OUTCOMES:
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
        pending = [attempt for attempt in self.attempts if attempt.outcome == "OFFERED"]
        if pending:
            if (len(pending) != 1 or pending[0].attempt_no != max(numbers)
                    or self.status != "OFFERING"
                    or self.active_offer_worker_id != pending[0].worker_id):
                raise ValueError("active offer must match the latest pending attempt")
        elif self.status == "OFFERING" or self.active_offer_worker_id is not None:
            raise ValueError("active offer requires a pending attempt")
        if any(attempt.outcome == "ACCEPTED" for attempt in self.attempts):
            if self.status != "RECOVERED":
                raise ValueError("accepted attempt requires a recovered vacancy")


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
    include_diagnostic: bool = True,
    tie_break_ids: Mapping[str, str] | None = None,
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
    tie_break_ids = {} if tie_break_ids is None else tie_break_ids
    if any(not isinstance(key, str) or not key for key in tie_break_ids.values()):
        raise ValueError("FIFO tie-break identifiers must be nonempty strings")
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
        return (timestamp is None, timestamp or snapshot.as_of,
                tie_break_ids.get(row.worker_id, row.worker_id), row.worker_id, row.id)

    eligible.sort(key=fifo)
    option, valid_until = eligible[0]
    diagnostic = (opportunity_cost(problem, option.id, timeout_seconds=timeout_seconds)
                  if include_diagnostic else None)
    return RecoveryDecision(
        problem.snapshot_hash, "FIFO_COMPATIBLE", option, valid_until, diagnostic, exclusions,
        attempt_no=attempt_count + 1,
        candidate_order=tuple(row.id for row, _ in eligible),
    )


def plan_recovery(
    snapshot: Snapshot,
    vacancy: Vacancy,
    *,
    first_yes: Mapping[str, datetime],
    expected_snapshot_hash: str | None = None,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    include_diagnostic: bool = True,
    tie_break_ids: Mapping[str, str] | None = None,
) -> RecoveryDecision:
    """Plan the next offer from a vacancy read model, without side effects.

    This is the complete pure decision boundary used by a future RecoveryService:
    callers persist the returned attempt/offer atomically and re-check the hash.
    """
    if vacancy.status != "OPEN":
        problem = prepare(snapshot)
        reason = vacancy.status
        if expected_snapshot_hash is not None and expected_snapshot_hash != problem.snapshot_hash:
            reason = "STALE_SNAPSHOT"
        if not any(shift.id == vacancy.shift_id for shift in snapshot.shifts):
            raise ValueError("unknown shift")
        return RecoveryDecision(problem.snapshot_hash, reason, vacancy_id=vacancy.id,
                                tenant_id=snapshot.tenant_id)
    attempted = {attempt.worker_id for attempt in vacancy.attempts}
    decision = assess_recovery(
        snapshot,
        vacancy.shift_id,
        cutoff_at=vacancy.cutoff_at,
        first_yes=first_yes,
        attempted=attempted,
        attempt_count=len(vacancy.attempts),
        max_attempts=vacancy.max_attempts,
        has_active_offer=False,
        expected_snapshot_hash=expected_snapshot_hash,
        timeout_seconds=timeout_seconds,
        include_diagnostic=include_diagnostic,
        tie_break_ids=tie_break_ids,
    )
    if decision.option is None:
        return replace(decision, vacancy_id=vacancy.id, tenant_id=snapshot.tenant_id)
    next_no = max((attempt.attempt_no for attempt in vacancy.attempts), default=0) + 1
    return replace(decision, attempt_no=next_no, vacancy_id=vacancy.id, tenant_id=snapshot.tenant_id)


def start_recovery_attempt(
    snapshot: Snapshot,
    vacancy: Vacancy,
    proposal: RecoveryDecision,
    *,
    first_yes: Mapping[str, datetime],
    expires_at: datetime,
    tie_break_ids: Mapping[str, str] | None = None,
) -> Vacancy:
    """Recheck a proposal against current facts and return prospective offer state.

    The caller must supply a current snapshot and persist the returned state
    atomically with the offer. A rejected proposal raises ValueError.
    """
    if (proposal.tenant_id != snapshot.tenant_id or proposal.vacancy_id != vacancy.id
            or proposal.option is None):
        raise ValueError("proposal does not belong to this vacancy")
    current = plan_recovery(snapshot, vacancy, first_yes=first_yes,
                            tie_break_ids=tie_break_ids, include_diagnostic=False)
    if (current.option != proposal.option or current.attempt_no != proposal.attempt_no
            or current.valid_until != proposal.valid_until):
        raise ValueError("recovery proposal is stale")
    expiry = utc(expires_at)
    if not snapshot.as_of < expiry <= current.valid_until:
        raise ValueError("offer must expire within the proposal's validity window")
    worker_id = current.option.worker_id
    attempt = RecoveryAttempt(worker_id, current.attempt_no, expires_at=expiry, offered_at=snapshot.as_of)
    return replace(vacancy, status="OFFERING", active_offer_worker_id=worker_id,
                   attempts=vacancy.attempts + (attempt,))


def advance_recovery(
    vacancy: Vacancy, outcome: str, *, attempt_no: int, observed_at: datetime,
) -> Vacancy:
    """Apply a Core-validated outcome only to its own active attempt.

    The caller correlates the event to this vacancy and validates offer expiry
    and acceptance against authoritative state before applying the outcome.
    """
    if outcome not in TERMINAL_OUTCOMES:
        raise ValueError("outcome must be terminal")
    integer(attempt_no, "attempt number", 1)
    observed_at = utc(observed_at)
    current = next((attempt for attempt in vacancy.attempts if attempt.attempt_no == attempt_no), None)
    if vacancy.status != "OFFERING" or current is None or current.outcome != "OFFERED":
        return vacancy
    if current.offered_at is not None and observed_at < current.offered_at:
        return vacancy
    if current.expires_at is not None:
        expired = observed_at >= current.expires_at
        if (outcome == "EXPIRED" and not expired) or (outcome == "ACCEPTED" and expired):
            return vacancy
    updated = tuple(
        replace(attempt, outcome=outcome)
        if attempt.attempt_no == current.attempt_no else attempt
        for attempt in vacancy.attempts
    )
    status = "RECOVERED" if outcome == "ACCEPTED" else (
        "UNFILLED" if len(updated) >= vacancy.max_attempts or observed_at >= vacancy.cutoff_at else "OPEN"
    )
    return replace(
        vacancy,
        status=status,
        attempts=updated,
        active_offer_worker_id=None,
    )


def rank_recovery_candidates(
    snapshot: Snapshot,
    shift_id: str,
    *,
    first_yes: Mapping[str, datetime],
    attempted: Collection[str] = (),
    tie_break_ids: Mapping[str, str] | None = None,
) -> tuple[Candidate, ...]:
    """Expose deterministic FIFO-compatible ordering for diagnostics and UI."""
    shift = next((row for row in snapshot.shifts if row.id == shift_id), None)
    if shift is None:
        raise ValueError("unknown shift")
    decision = assess_recovery(
        snapshot, shift_id, cutoff_at=shift.cutoff,
        first_yes=first_yes, attempted=attempted, attempt_count=len(set(attempted)),
        max_attempts=len(set(attempted)) + 1, has_active_offer=False,
        include_diagnostic=False,
        tie_break_ids=tie_break_ids,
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
