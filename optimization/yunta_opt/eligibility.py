"""Operational reasons for excluding declared alternatives."""

from .contracts import Candidate, Commitment, Shift, Snapshot, Worker


def shift_open(shift: Shift, snapshot: Snapshot) -> bool:
    return shift.published and snapshot.as_of < shift.cutoff and snapshot.horizon.covers(shift.window)


def exclusion_reasons(
    candidate: Candidate,
    worker: Worker,
    shift: Shift,
    snapshot: Snapshot,
    commitments: tuple[Commitment, ...],
    shift_capacity: int,
    resources: dict[str, int],
) -> tuple[str, ...]:
    reasons = []
    if not shift_open(shift, snapshot):
        reasons.append("SHIFT_NOT_OPEN")
    if shift_capacity == 0:
        reasons.append("SHIFT_FULL")
    if not worker.allows_contact:
        reasons.append("CONTACT_NOT_ALLOWED")
    if not candidate.terms_allowed:
        reasons.append("TERMS_NOT_ALLOWED")
    if not set(shift.skills).issubset(worker.skills):
        reasons.append("SKILL_REQUIREMENT")
    if any(units > resources[key] for key, units in candidate.resources):
        reasons.append("TRANSPORT_CAPACITY")
    if worker.availability is None:
        reasons.append("UNKNOWN_AVAILABILITY")
    window = candidate.occupancy
    if window is None:
        reasons.append("UNKNOWN_TRANSPORT")
    else:
        if not window.covers(shift.window) or window.start < snapshot.as_of:
            reasons.append("TRANSPORT_UNAVAILABLE")
        if worker.availability is not None and not any(
            available.covers(window) for available in worker.availability
        ):
            reasons.append("WINDOW_CONFLICT")
        if any(fixed.shift_id == shift.id or fixed.occupancy.overlaps(window)
               for fixed in commitments):
            reasons.append("ALREADY_COMMITTED")
    return tuple(reasons)
