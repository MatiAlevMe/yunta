"""Yunta's independent mathematical engine for synthetic scenarios."""

from .diagnostics import opportunity_cost, what_if
from .options import prepare
from .solver import solve
from .validator import validate_plan

__all__ = ["opportunity_cost", "prepare", "solve", "validate_plan", "what_if"]
