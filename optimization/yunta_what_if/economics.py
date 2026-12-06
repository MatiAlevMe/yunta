"""Exact F14 calculations. Values are minor currency units and declared assumptions."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP


@dataclass(frozen=True)
class EconomicInput:
    scenario_id: str
    scenario_version: int
    currency: str
    additional_journeys_potential: int
    contribution_per_journey_minor: int
    incremental_action_cost_minor: int
    realization_rate_bps: int
    assumptions_source: str
    note: str
    existing_cost_minor: int = 0


@dataclass(frozen=True)
class EconomicResult:
    scenario_id: str
    status: str
    currency: str
    potential_journeys: int
    realization_rate_bps: int
    expected_journeys: Decimal | None
    expected_contribution_minor: Decimal | None
    total_cost_minor: int | None
    net_benefit_minor: Decimal | None
    roi_bps: int | None
    cost_per_expected_journey_minor: Decimal | None
    break_even_completed_journeys: int | None
    break_even_rate_bps: int | None
    reasons: tuple[str, ...] = ()

    def to_dict(self):
        return {key: str(value) if isinstance(value, Decimal) else value
                for key, value in self.__dict__.items()}


def _validate(value: EconomicInput) -> None:
    if not value.scenario_id or value.scenario_version < 1:
        raise ValueError("invalid scenario reference")
    if not value.currency or value.currency != value.currency.upper():
        raise ValueError("currency must be an uppercase code")
    if type(value.additional_journeys_potential) is not int:
        raise ValueError("potential journeys must be an integer")
    if value.incremental_action_cost_minor < 0 or value.existing_cost_minor < 0:
        raise ValueError("costs must be nonnegative")
    if not 0 <= value.realization_rate_bps <= 10000:
        raise ValueError("realization rate must be between 0 and 10000 bps")
    if value.assumptions_source not in {"DECLARED", "SYNTHETIC"}:
        raise ValueError("invalid assumptions source")
    if not value.note.strip():
        raise ValueError("economic note is required")


def evaluate_economics(value: EconomicInput) -> EconomicResult:
    _validate(value)
    d = Decimal(value.additional_journeys_potential)
    q = Decimal(value.realization_rate_bps) / Decimal(10000)
    margin = Decimal(value.contribution_per_journey_minor)
    cost = value.incremental_action_cost_minor + value.existing_cost_minor
    expected = d * q
    contribution = expected * margin
    net = contribution - Decimal(cost)
    reasons = []
    if d == 0:
        reasons.append("NO_COVERAGE_DELTA")
    if margin <= 0:
        reasons.append("NON_POSITIVE_CONTRIBUTION")
    roi = None if cost == 0 else int((net / Decimal(cost) * 10000).to_integral_value(rounding=ROUND_FLOOR))
    cost_per = None if expected <= 0 else Decimal(cost) / expected
    equilibrium = None if margin <= 0 else int((Decimal(cost) / margin).to_integral_value(rounding=ROUND_CEILING))
    rate = None if d <= 0 or margin <= 0 else int(
        (Decimal(cost) / (d * margin) * 10000).to_integral_value(rounding=ROUND_CEILING)
    )
    return EconomicResult(
        value.scenario_id, "ESTIMATED", value.currency, value.additional_journeys_potential,
        value.realization_rate_bps, expected, contribution, cost, net, roi, cost_per,
        equilibrium, rate, tuple(reasons),
    )
