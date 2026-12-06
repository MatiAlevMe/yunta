"""Rutas HTTP del Pasaporte Laboral Digital (trabajador, contratista autorizado y enlace compartido)."""

from __future__ import annotations

import sqlite3
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.contracts.clock import Clock
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import passport as passport_svc

router = APIRouter(prefix="/api", tags=["passport"])


class PassportProfileUpdateRequest(StrictRequest):
    expected_profile_version: int = Field(ge=1)
    alias: str | None = Field(default=None, min_length=2, max_length=80)
    language: Literal["es", "es-CL", "ht"] | None = None
    zone_label: str | None = Field(default=None, max_length=120)
    opt_in: bool | None = None
    whatsapp_interview_opt_in: bool | None = None
    transport_preferences: list[str] | None = None
    preferred_zones: list[str] | None = None
    max_travel_minutes: int | None = Field(default=None, ge=5, le=240)
    preferred_shift_types: list[str] | None = None
    preferred_schedule: dict[str, Any] | None = None
    min_pay_minor: int | None = Field(default=None, ge=0)
    min_pay_unit: Literal["JORNADA", "HORA", "TRATO"] | None = None
    continuity_opt_in: bool | None = None
    preferred_pickup_zones: list[str] | None = None


class CompetencyUpsertRequest(StrictRequest):
    activity_code: str = Field(min_length=1, max_length=48)
    crop_code: str | None = Field(default=None, max_length=48)
    seasons_declared: int | None = Field(default=None, ge=0, le=80)
    years_declared: float | None = Field(default=None, ge=0, le=80)
    tasks_description: str = Field(default="", max_length=300)


class AvailabilityRuleCreateRequest(StrictRequest):
    rule_kind: Literal["WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"]
    weekday: int | None = Field(default=None, ge=0, le=6)
    start_time: str | None = None
    end_time: str | None = None
    start_at: str | None = None
    end_at: str | None = None
    is_hard_constraint: bool = True
    reason: str = Field(default="", max_length=200)


class PassportShareCreateRequest(StrictRequest):
    sections: list[Literal["basic_info", "competencies", "availability", "preferences", "labor_history", "trust"]] = Field(
        default_factory=lambda: ["basic_info", "competencies", "labor_history", "trust"]
    )
    ttl_hours: int = Field(default=72, ge=1, le=720)


def _min_sample(request: Request) -> int:
    return int(getattr(request.app.state.settings, "evaluation_min_sample", 5))


def _resolve_target_worker(session: Any, requested_worker_id: str | None = None) -> str:
    if session.role == "WORKER":
        return str(session.actor_id)
    if requested_worker_id:
        return requested_worker_id
    raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id` para consultar este pasaporte")


@router.get("/passport/me", operation_id="get_my_labor_passport")
def get_my_passport(
    request: Request,
    worker_id: str | None = None,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    target = _resolve_target_worker(session, worker_id)
    is_self = session.role == "WORKER" or session.role == "SYSTEM"
    return passport_svc.get_worker_passport(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=target,
        include_confidential=is_self,
        evaluation_min_sample=_min_sample(request),
    )


@router.patch("/passport/me/profile", operation_id="update_my_passport_profile")
def update_my_passport_profile(
    body: PassportProfileUpdateRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    changes = body.model_dump(exclude={"expected_profile_version"}, exclude_none=True)
    return passport_svc.update_passport_profile(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        expected_profile_version=body.expected_profile_version,
        changes=changes,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.post("/passport/me/competencies", status_code=201, operation_id="add_my_passport_competency")
def add_my_passport_competency(
    body: CompetencyUpsertRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.upsert_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        activity_code=body.activity_code,
        crop_code=body.crop_code,
        seasons_declared=body.seasons_declared,
        years_declared=body.years_declared,
        tasks_description=body.tasks_description,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.patch("/passport/me/competencies/{competency_id}", operation_id="update_my_passport_competency")
def update_my_passport_competency(
    competency_id: str,
    body: CompetencyUpsertRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.upsert_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
        activity_code=body.activity_code,
        crop_code=body.crop_code,
        seasons_declared=body.seasons_declared,
        years_declared=body.years_declared,
        tasks_description=body.tasks_description,
        actor_type=ActorType.WORKER,
        actor_id=session.actor_id,
    )


@router.delete("/passport/me/competencies/{competency_id}", operation_id="delete_my_passport_competency")
def delete_my_passport_competency(
    competency_id: str,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.delete_worker_competency(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        competency_id=competency_id,
    )


@router.post("/passport/me/availability", status_code=201, operation_id="add_my_passport_availability")
def add_my_passport_availability(
    body: AvailabilityRuleCreateRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.add_availability_rule(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        rule_kind=body.rule_kind,
        weekday=body.weekday,
        start_time=body.start_time,
        end_time=body.end_time,
        start_at=body.start_at,
        end_at=body.end_at,
        is_hard_constraint=body.is_hard_constraint,
        reason=body.reason,
    )


@router.delete("/passport/me/availability/{rule_id}", operation_id="delete_my_passport_availability")
def delete_my_passport_availability(
    rule_id: str,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.delete_availability_rule(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        rule_id=rule_id,
    )


@router.post("/passport/me/shares", status_code=201, operation_id="create_my_passport_share")
def create_my_passport_share(
    body: PassportShareCreateRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.create_passport_share(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        sections=list(body.sections),
        ttl_hours=body.ttl_hours,
    )


@router.delete("/passport/me/shares/{share_id}", operation_id="revoke_my_passport_share")
def revoke_my_passport_share(
    share_id: str,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.revoke_passport_share(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        share_id=share_id,
    )


@router.get("/passport/shared/{token}", operation_id="view_shared_passport")
def view_shared_passport(
    request: Request,
    token: str,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.get_shared_passport_by_token(
        conn,
        clock,
        token,
        tenant_id=session.tenant_id,
        evaluation_min_sample=_min_sample(request),
    )


@router.get("/contractors/workers/{worker_id}/passport", operation_id="get_contractor_worker_passport")
def get_contractor_worker_passport(
    request: Request,
    worker_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return passport_svc.get_contractor_authorized_worker_passport(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=worker_id,
        evaluation_min_sample=_min_sample(request),
    )
