"""Esquemas HTTP estrictos de H3. Sin campos de actor: el actor viene de la sesión."""

from __future__ import annotations

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from yunta.contracts.enums import PayUnit


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class WorkerCreate(StrictRequest):
    alias: str = Field(min_length=1)
    language: str = Field(default="es-CL", min_length=2)
    skills: tuple[str, ...] = ()
    transport_preferences: tuple[str, ...] = ()
    opt_in: bool = False


class FaenaCreate(StrictRequest):
    title: str = Field(min_length=1)
    location_label: str = Field(min_length=1)
    start_at: AwareDatetime
    end_at: AwareDatetime
    timezone: str = Field(min_length=1)
    capacity: int = Field(ge=1)
    currency: str = Field(min_length=3, max_length=3)
    declared_pay_minor: int = Field(ge=0)
    pay_unit: PayUnit
    required_skills: tuple[str, ...] = ()


class FaenaUpdate(StrictRequest):
    expected_version: int = Field(ge=1)
    title: str | None = None
    location_label: str | None = None
    start_at: AwareDatetime | None = None
    end_at: AwareDatetime | None = None
    timezone: str | None = None
    capacity: int | None = Field(default=None, ge=0)
    declared_pay_minor: int | None = Field(default=None, ge=0)
    pay_unit: PayUnit | None = None
    required_skills: tuple[str, ...] | None = None


class PublishRequest(StrictRequest):
    expected_version: int = Field(ge=1)


class OfferRequest(StrictRequest):
    faena_id: str = Field(min_length=1)
    worker_id: str = Field(min_length=1)
    idempotency_key: str | None = None


class AcceptRequest(StrictRequest):
    terms_version: int = Field(ge=1)
    explicit_acceptance: bool = True
    opt_in_waitlist: bool = False
    transport_option_id: str | None = None
    expected_version: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = None


class DeclineRequest(StrictRequest):
    reason: str | None = None
    expected_version: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = None


class CancelRequest(StrictRequest):
    reason: str | None = None
    expected_version: int | None = Field(default=None, ge=1)
    explicit_confirmation: bool | str | None = None
    idempotency_key: str | None = None


class WaitlistRequest(StrictRequest):
    expected_version: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = None


class RecoverRequest(StrictRequest):
    expected_faena_version: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = None


class ArrivalSyncItem(StrictRequest):
    local_id: str = Field(min_length=1)
    assignment_id: str = Field(min_length=1)
    client_occurred_at: AwareDatetime
    demo_run_id: str = Field(min_length=1)
    expected_assignment_version: int | None = Field(default=None, ge=1)


class ArrivalSyncRequest(StrictRequest):
    events: list[ArrivalSyncItem] = Field(min_length=1, max_length=200)
