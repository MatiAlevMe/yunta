"""Esquemas de salida del read model operacional."""

from typing import Literal

from pydantic import BaseModel


class Coverage(BaseModel):
    requested: int
    confirmed: int
    deficit: int
    rate: float | None


class OfferCounts(BaseModel):
    active: int
    accepted: int
    rejected: int
    expired: int


class ProofCounts(BaseModel):
    attended: int
    completed: int
    verified_bilateral: int
    disputed: int


class RecoveryMetrics(BaseModel):
    open: int
    resolved: int
    recovered: int
    timed: int
    total_seconds: float | None
    mean_seconds: float | None
    rate: float | None


class TransportConstraint(BaseModel):
    id: str
    mode: str
    pickup_zone: str
    departure_at: str
    resource_id: str | None
    seats: int
    seats_occupied: int
    seats_available: int
    requires_self_transport: bool


class DeclaredPay(BaseModel):
    status: Literal["DECLARED"]
    currency: str
    pay_per_journey_minor: int
    requested_pay_budget_minor: int


class UnavailableMetric(BaseModel):
    status: Literal["UNAVAILABLE"]
    reason: str


class DashboardFaena(BaseModel):
    faena_id: str
    title: str
    status: str
    capacity: int
    start_at: str
    end_at: str
    confirmed: int
    remaining: int
    coverage: Coverage
    available: int
    waiting: int
    offers_active: int
    offers: OfferCounts
    vacancies_open: int
    recovery: RecoveryMetrics
    transport_constraints: list[TransportConstraint]
    transport_status: Literal["CONFIGURED", "UNAVAILABLE"]
    cancellations: int
    no_shows: int
    proof_counts: ProofCounts
    economic_indicators: DeclaredPay | UnavailableMetric


class DashboardSummary(BaseModel):
    coverage: Coverage
    waiting: int
    offers: OfferCounts
    cancellations: int
    no_shows: int
    proof_counts: ProofCounts
    recovery: RecoveryMetrics


class DocumentAlert(BaseModel):
    faena_id: str
    evidence_id: str
    status: str
    days_thresholds: list[int]


class OperationalDashboard(BaseModel):
    tenant_id: str
    as_of: str
    provenance: Literal["synthetic", "operational"]
    date: str | None
    snapshot_version: int
    demo_run_id: str | None
    summary: DashboardSummary
    faenas: list[DashboardFaena]
    documentary_alerts: list[DocumentAlert]
    outbox_by_state: dict[str, int]
    what_if: dict[str, str]
    economic_outcomes: UnavailableMetric
    capabilities: dict
