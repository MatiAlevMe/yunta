"""Validate, account for fixed commitments and hash an input snapshot."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict, replace
from datetime import datetime
from itertools import combinations

from .contracts import Snapshot, Window, integer
from .policy import POLICY_ID


def unique_ids(values, label: str) -> set[str]:
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"invalid {label} ID")
    ids = set(values)
    if len(ids) != len(values):
        raise ValueError(f"duplicate {label} ID")
    return ids


def sorted_tokens(values, label):
    if not isinstance(values, tuple):
        raise ValueError(f"{label} must be a tuple")
    unique_ids(values, label)
    return tuple(sorted(values))


def usage(rows, resources):
    if not isinstance(rows, tuple):
        raise ValueError("resource consumption must be a tuple")
    ids = unique_ids([key for key, _ in rows], "resource consumption")
    if ids - resources:
        raise ValueError("unknown resource in consumption")
    for _, units in rows:
        integer(units, "resource consumption", 1)
    return tuple(sorted(rows))


def normalize(snapshot: Snapshot) -> Snapshot:
    unique_ids([snapshot.tenant_id], "tenant")
    integer(snapshot.version, "snapshot version", 1)
    if not isinstance(snapshot.horizon, Window) or snapshot.as_of >= snapshot.horizon.end:
        raise ValueError("invalid snapshot horizon")
    for field in ("workers", "shifts", "resources", "candidates", "commitments", "conflicts"):
        if not isinstance(getattr(snapshot, field), tuple):
            raise ValueError(f"{field} must be a tuple")
    workers = unique_ids([row.id for row in snapshot.workers], "worker")
    shifts = {row.id: row for row in snapshot.shifts}
    unique_ids([row.id for row in snapshot.shifts], "shift")
    resources = unique_ids([row.id for row in snapshot.resources], "resource")
    candidates = unique_ids([row.id for row in snapshot.candidates], "candidate")
    unique_ids([row.id for row in snapshot.commitments], "commitment")

    normalized_workers = []
    for worker in snapshot.workers:
        integer(worker.wait_minutes, "wait minutes")
        if type(worker.allows_contact) is not bool:
            raise ValueError("contact permission must be boolean")
        windows = worker.availability
        if windows is not None:
            if not isinstance(windows, tuple) or any(not isinstance(w, Window) for w in windows):
                raise ValueError("invalid availability windows")
            windows = tuple(sorted(set(windows), key=lambda w: (w.start, w.end)))
        normalized_workers.append(replace(
            worker, availability=windows, skills=sorted_tokens(worker.skills, "skill"),
        ))
    normalized_shifts = []
    for shift in snapshot.shifts:
        integer(shift.capacity, "shift capacity")
        if type(shift.published) is not bool or not isinstance(shift.window, Window):
            raise ValueError("invalid shift")
        normalized_shifts.append(replace(shift, skills=sorted_tokens(shift.skills, "skill")))
    for resource in snapshot.resources:
        integer(resource.capacity, "resource capacity")

    normalized_candidates = []
    for row in snapshot.candidates:
        if row.worker_id not in workers or row.shift_id not in shifts:
            raise ValueError("unknown worker or shift in candidate")
        if row.occupancy is not None and not isinstance(row.occupancy, Window):
            raise ValueError("invalid candidate occupancy")
        if row.preference is not None:
            integer(row.preference, "preference")
            if row.preference > 100:
                raise ValueError("preference must be <= 100")
        if row.travel_minutes is not None:
            integer(row.travel_minutes, "travel minutes")
        if type(row.continuity) is not bool or type(row.terms_allowed) is not bool:
            raise ValueError("candidate declarations must be boolean")
        normalized_candidates.append(replace(row, resources=usage(row.resources, resources)))

    normalized_fixed = []
    for row in snapshot.commitments:
        if row.worker_id not in workers or row.shift_id not in shifts:
            raise ValueError("unknown worker or shift in commitment")
        if not isinstance(row.occupancy, Window) or not row.occupancy.covers(shifts[row.shift_id].window):
            raise ValueError("invalid commitment occupancy")
        normalized_fixed.append(replace(row, resources=usage(row.resources, resources)))
    for first, second in combinations(normalized_fixed, 2):
        if first.worker_id == second.worker_id and (
            first.shift_id == second.shift_id or first.occupancy.overlaps(second.occupancy)
        ):
            raise ValueError("incompatible fixed commitments")

    conflicts = set()
    for first, second in snapshot.conflicts:
        if first == second or first not in candidates or second not in candidates:
            raise ValueError("invalid conflict pair")
        conflicts.add(tuple(sorted((first, second))))

    def by_id(row):
        return row.id

    normalized = replace(
        snapshot,
        workers=tuple(sorted(normalized_workers, key=by_id)),
        shifts=tuple(sorted(normalized_shifts, key=by_id)),
        resources=tuple(sorted(snapshot.resources, key=by_id)),
        candidates=tuple(sorted(normalized_candidates, key=by_id)),
        commitments=tuple(sorted(normalized_fixed, key=by_id)),
        conflicts=tuple(sorted(conflicts)),
        previous_ids=sorted_tokens(snapshot.previous_ids, "previous proposal"),
    )
    residual_capacity(normalized)
    return normalized


def residual_capacity(snapshot: Snapshot) -> tuple[dict[str, int], dict[str, int]]:
    occupied = Counter(row.shift_id for row in snapshot.commitments)
    used = Counter()
    for row in snapshot.commitments:
        used.update(dict(row.resources))
    shifts = {row.id: row.capacity - occupied[row.id] for row in snapshot.shifts}
    resources = {row.id: row.capacity - used[row.id] for row in snapshot.resources}
    if min((*shifts.values(), *resources.values()), default=0) < 0:
        raise ValueError("negative residual capacity")
    return shifts, resources


def snapshot_hash(snapshot: Snapshot) -> str:
    def encode(value):
        if isinstance(value, datetime):
            return value.isoformat()
        raise TypeError(f"unsupported snapshot value: {type(value).__name__}")

    data = {"schema": 1, "policy": POLICY_ID, "snapshot": asdict(normalize(snapshot))}
    canonical = json.dumps(data, default=encode, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
