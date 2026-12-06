"""Prepare a validated mathematical problem from a consistent snapshot."""

from collections import defaultdict
from dataclasses import dataclass

from .contracts import Candidate, Snapshot
from .eligibility import exclusion_reasons, shift_open
from .snapshot import normalize, residual_capacity, snapshot_hash


@dataclass(frozen=True)
class Problem:
    snapshot_hash: str
    options: tuple[Candidate, ...]
    residual: tuple[tuple[str, int], ...]
    resources: tuple[tuple[str, int], ...]
    conflicts: tuple[tuple[str, str], ...]
    wait: tuple[tuple[str, int], ...]
    previous: frozenset[str]
    compare_travel: bool
    excluded: tuple[tuple[str, tuple[str, ...]], ...]


def prepare(snapshot: Snapshot) -> Problem:
    snapshot = normalize(snapshot)
    shift_capacity, resources = residual_capacity(snapshot)
    workers = {row.id: row for row in snapshot.workers}
    shifts = {row.id: row for row in snapshot.shifts}
    fixed_by_worker = defaultdict(list)
    for row in snapshot.commitments:
        fixed_by_worker[row.worker_id].append(row)

    options = []
    excluded = []
    for row in snapshot.candidates:
        reasons = exclusion_reasons(
            row, workers[row.worker_id], shifts[row.shift_id], snapshot,
            tuple(fixed_by_worker[row.worker_id]), shift_capacity[row.shift_id], resources,
        )
        if reasons:
            excluded.append((row.id, reasons))
        else:
            options.append(row)

    ids = {row.id for row in options}
    return Problem(
        snapshot_hash(snapshot),
        tuple(options),
        tuple((key, capacity) for key, capacity in shift_capacity.items()
              if shift_open(shifts[key], snapshot)),
        tuple(resources.items()),
        tuple(pair for pair in snapshot.conflicts if set(pair) <= ids),
        tuple((row.id, row.wait_minutes) for row in snapshot.workers),
        frozenset(snapshot.previous_ids).intersection(ids),
        all(row.travel_minutes is not None for row in options),
        tuple(excluded),
    )
