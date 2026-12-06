"""Yunta's independent mathematical engine for synthetic scenarios."""

from .diagnostics import opportunity_cost, what_if
from .options import prepare
from .recovery import (
    RecoveryAttempt,
    RecoveryDecision,
    Vacancy,
    advance_recovery,
    assess_recovery,
    plan_recovery,
    rank_recovery_candidates,
    recommend_continuity,
    start_recovery_attempt,
)
from .solver import solve
from .validator import validate_plan

__all__ = [
    "opportunity_cost", "prepare", "solve", "validate_plan", "what_if",
    "RecoveryAttempt", "RecoveryDecision", "Vacancy", "advance_recovery",
    "assess_recovery", "plan_recovery", "rank_recovery_candidates",
    "recommend_continuity", "start_recovery_attempt",
]
