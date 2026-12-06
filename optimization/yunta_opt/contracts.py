"""Immutable inputs and outputs for the local mathematical model."""

from dataclasses import dataclass
from datetime import datetime, timezone


def utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("timestamps must include an explicit UTC offset")
    return value.astimezone(timezone.utc)


def integer(value: int, name: str, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime

    def __post_init__(self):
        object.__setattr__(self, "start", utc(self.start))
        object.__setattr__(self, "end", utc(self.end))
        if self.start >= self.end:
            raise ValueError("window start must precede end")

    def overlaps(self, other: "Window") -> bool:
        return self.start < other.end and other.start < self.end

    def covers(self, other: "Window") -> bool:
        return self.start <= other.start and other.end <= self.end


@dataclass(frozen=True)
class Worker:
    id: str
    availability: tuple[Window, ...] | None
    skills: tuple[str, ...] = ()
    allows_contact: bool = True
    wait_minutes: int = 0


@dataclass(frozen=True)
class Shift:
    id: str
    window: Window
    capacity: int
    cutoff: datetime
    skills: tuple[str, ...] = ()
    published: bool = True

    def __post_init__(self):
        object.__setattr__(self, "cutoff", utc(self.cutoff))
        if self.cutoff > self.window.start:
            raise ValueError("cutoff must be at or before shift start")


@dataclass(frozen=True)
class Resource:
    id: str
    capacity: int


@dataclass(frozen=True)
class Candidate:
    """Declared alternative. Occupancy covers the shift and round trip."""

    id: str
    worker_id: str
    shift_id: str
    occupancy: Window | None
    resources: tuple[tuple[str, int], ...] = ()
    preference: int | None = None
    travel_minutes: int | None = None
    continuity: bool = False
    terms_allowed: bool = True


@dataclass(frozen=True)
class Commitment:
    """Fixed occupancy supplied by the caller from a consistent read."""

    id: str
    worker_id: str
    shift_id: str
    occupancy: Window
    resources: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class Snapshot:
    tenant_id: str
    version: int
    as_of: datetime
    horizon: Window
    workers: tuple[Worker, ...]
    shifts: tuple[Shift, ...]
    resources: tuple[Resource, ...] = ()
    candidates: tuple[Candidate, ...] = ()
    commitments: tuple[Commitment, ...] = ()
    conflicts: tuple[tuple[str, str], ...] = ()
    previous_ids: tuple[str, ...] = ()

    def __post_init__(self):
        object.__setattr__(self, "as_of", utc(self.as_of))


@dataclass(frozen=True)
class ObjectiveBound:
    """Interval conditioned on all preceding objectives reaching their optimum."""

    name: str
    value: int
    lower: int | None
    upper: int | None

    @property
    def proven(self) -> bool:
        return self.lower is not None and self.lower == self.upper


@dataclass(frozen=True)
class Plan:
    snapshot_hash: str
    solver_status: str
    option_ids: tuple[str, ...]
    coverage: int | None
    deficits: tuple[tuple[str, int], ...]
    stage_values: tuple[int, ...]
    bounds: tuple[int, int] | None
    reasons: tuple[str, ...] = ()
    forced_option_id: str | None = None
    excluded: tuple[tuple[str, tuple[str, ...]], ...] = ()
    objective_bounds: tuple[ObjectiveBound, ...] = ()
