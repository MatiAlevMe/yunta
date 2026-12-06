"""Small integration ports. They keep the Core independent of this implementation."""

from typing import Protocol

from .contracts import ScenarioRequest, ScenarioResult
from .economics import EconomicInput, EconomicResult


class ScenarioPort(Protocol):
    def simulate(self, request: ScenarioRequest) -> ScenarioResult:
        ...


class EconomicsPort(Protocol):
    def evaluate(self, request: EconomicInput) -> EconomicResult:
        ...


def scenario_port() -> ScenarioPort:
    from .engine import simulate
    return _ScenarioAdapter(simulate)


def economics_port() -> EconomicsPort:
    from .economics import evaluate_economics
    return _EconomicsAdapter(evaluate_economics)


class _ScenarioAdapter:
    def __init__(self, function):
        self._function = function

    def simulate(self, request):
        return self._function(request)


class _EconomicsAdapter:
    def __init__(self, function):
        self._function = function

    def evaluate(self, request):
        return self._function(request)
