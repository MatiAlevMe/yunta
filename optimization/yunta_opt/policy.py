"""Objective order for the experimental YOE v1.0 policy."""

from collections import Counter
from collections.abc import Iterable, Mapping

from .contracts import Candidate, ObjectiveBound

POLICY_ID = "yoe-v1.0-demo"
STAGES = (
    "coverage",
    "worst_residual_deficit_per_mille",
    "declared_preference",
    "eligible_wait_minutes",
    "travel_minutes",
    "changed_preliminary_proposals",
    "voluntary_continuity",
)
MAX_WAIT_MINUTES = 7 * 24 * 60
NEUTRAL_PREFERENCE = 50


def stage_values(
    selected: Iterable[Candidate],
    residual: Mapping[str, int],
    wait: Mapping[str, int],
    previous: frozenset[str],
    compare_travel: bool,
) -> tuple[int, ...]:
    options = tuple(selected)
    used = Counter(option.shift_id for option in options)
    pressure = max(
        ((1000 * (capacity - used[shift]) + capacity - 1) // capacity
         for shift, capacity in residual.items() if capacity),
        default=0,
    )
    return (
        len(options),
        pressure,
        sum(NEUTRAL_PREFERENCE if option.preference is None else option.preference
            for option in options),
        sum(min(wait[worker], MAX_WAIT_MINUTES)
            for worker in {option.worker_id for option in options}),
        sum(option.travel_minutes for option in options) if compare_travel else 0,
        len(previous.difference(option.id for option in options)),
        sum(option.continuity for option in options),
    )


def comparison_key(values: tuple[int, ...]) -> tuple[int, ...]:
    coverage, pressure, preference, wait, travel, changed, continuity = values
    return coverage, -pressure, preference, wait, -travel, -changed, continuity


def option_contributions(option, wait, previous, compare_travel):
    """Contributions in signed maximization order, after coverage and balance."""
    return (
        NEUTRAL_PREFERENCE if option.preference is None else option.preference,
        min(wait[option.worker_id], MAX_WAIT_MINUTES),
        -option.travel_minutes if compare_travel else 0,
        int(option.id in previous),
        int(option.continuity),
    )


def certify(values: tuple[int, ...], upper_key: tuple[int, ...]) -> tuple[ObjectiveBound, ...]:
    # An optimistic lexicographic bound constrains stages through the first
    # unresolved stage. Later coordinates only apply at that optimistic prefix.
    optimistic = comparison_key(upper_key)
    prefix_proven = True
    bounds = []
    for name, value, limit in zip(STAGES, values, optimistic):
        lower, upper = sorted((value, limit)) if prefix_proven else (None, None)
        bound = ObjectiveBound(name, value, lower, upper)
        bounds.append(bound)
        prefix_proven = bound.proven
    return tuple(bounds)
