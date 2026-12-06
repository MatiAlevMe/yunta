"""DTO estrictos del núcleo (INTEGRACION_BACKEND §4.1).

Reglas: ``extra="forbid"``, horas con zona obligatoria, dinero entero en unidad mínima
y ninguna lista editable duplicada. Los DTO de extensión viven aquí cuando se autoricen;
F02–F16 permanecen como propuesta (ADR 0004 D5).
"""

from __future__ import annotations

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from yunta.contracts.enums import (
    ActorType,
    AssignmentState,
    AvailabilityState,
    FaenaStatus,
    OfferState,
    PayUnit,
    Provenance,
    VacancyState,
    WaitlistState,
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Tenant(StrictModel):
    id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    country_pack: str = Field(min_length=1)
    timezone: str = Field(min_length=1)
    demo_mode: bool = True


class Worker(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    alias: str = Field(min_length=1)
    language: str = Field(min_length=2)
    profile_version: int = Field(ge=1)
    active: bool = True
    opt_in: bool = False
    skills_declared: tuple[str, ...] = ()
    transport_options: tuple[str, ...] = ()


class AvailabilityInterval(StrictModel):
    worker_id: str = Field(min_length=1)
    start_at: AwareDatetime
    end_at: AwareDatetime
    state: AvailabilityState
    source_event_id: str = Field(min_length=1)

    @model_validator(mode="after")
    def _interval(self) -> AvailabilityInterval:
        if self.end_at <= self.start_at:
            raise ValueError("end_at debe ser posterior a start_at")
        return self


class TransportResource(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    mode: str = Field(min_length=1)
    label: str = Field(min_length=1)
    capacity: int = Field(ge=1)


class TransportOption(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    faena_id: str = Field(min_length=1)
    mode: str = Field(min_length=1)
    pickup_zone: str = Field(min_length=1)
    departure_at: AwareDatetime
    seats: int = Field(ge=1)
    resource_id: str | None = None


class Faena(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    contractor_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    location_label: str = Field(min_length=1)
    start_at: AwareDatetime
    end_at: AwareDatetime
    timezone: str = Field(min_length=1)
    capacity: int = Field(ge=0)
    terms_version: int = Field(ge=1)
    version: int = Field(ge=1)
    status: FaenaStatus
    currency: str = Field(min_length=3, max_length=3)
    declared_pay_minor: int = Field(ge=0)
    pay_unit: PayUnit
    required_skills: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _interval(self) -> Faena:
        if self.end_at <= self.start_at:
            raise ValueError("end_at debe ser posterior a start_at")
        return self


class FaenaTerms(StrictModel):
    faena_id: str = Field(min_length=1)
    terms_version: int = Field(ge=1)
    terms_hash: str = Field(min_length=1)
    snapshot: dict[str, object]
    reviewed_by: str = Field(min_length=1)
    published_at: AwareDatetime


class Assignment(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    worker_id: str = Field(min_length=1)
    faena_id: str = Field(min_length=1)
    state: AssignmentState
    version: int = Field(ge=1)
    reason_code: str | None = None
    confirmed_at: AwareDatetime | None = None
    acceptance_receipt_id: str | None = None
    transport_option_id: str | None = None
    replaced_assignment_id: str | None = None


class Offer(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    assignment_id: str = Field(min_length=1)
    terms_version: int = Field(ge=1)
    prepared_at: AwareDatetime
    expires_at: AwareDatetime
    state: OfferState
    vacancy_id: str | None = None
    sent_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _interval(self) -> Offer:
        if self.expires_at <= self.prepared_at:
            raise ValueError("expires_at debe ser posterior a prepared_at")
        return self


class AcceptanceReceipt(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    assignment_id: str = Field(min_length=1)
    offer_id: str = Field(min_length=1)
    worker_id: str = Field(min_length=1)
    terms_version: int = Field(ge=1)
    terms_hash: str = Field(min_length=1)
    response_event_id: str = Field(min_length=1)
    received_at: AwareDatetime
    accepted_at: AwareDatetime


class WaitlistEntry(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    worker_id: str = Field(min_length=1)
    faena_id: str = Field(min_length=1)
    state: WaitlistState
    tie_break_id: str = Field(min_length=1)
    first_yes_received_at: AwareDatetime | None = None
    current_offer_id: str | None = None


class Vacancy(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    faena_id: str = Field(min_length=1)
    cancelled_assignment_id: str = Field(min_length=1)
    opened_at: AwareDatetime
    cutoff_at: AwareDatetime
    state: VacancyState
    reason: str = Field(min_length=1)
    recovered_assignment_id: str | None = None


class Arrival(StrictModel):
    id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    local_id: str = Field(min_length=1)
    assignment_id: str = Field(min_length=1)
    actor_id: str = Field(min_length=1)
    client_occurred_at: AwareDatetime
    server_recorded_at: AwareDatetime
    demo_run_id: str = Field(min_length=1)
    version: int = Field(ge=1)


class Actor(StrictModel):
    type: ActorType
    id: str = Field(min_length=1)


class ProvenanceRecord(StrictModel):
    provenance: Provenance
    demo_run_id: str | None = None
