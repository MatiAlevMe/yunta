"""Rutas HTTP de agentes conversacionales (F02/F03/F04/F08) y catálogo de habilidades."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from yunta.agents import smart_enrichment, smart_filter, smart_profile
from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError

router = APIRouter(prefix="/api", tags=["agents"])


class ProfileInterviewRequest(StrictRequest):
    worker_id: str | None = None
    message: str = Field(min_length=1, max_length=1000)
    channel: str = "web"
    language: str | None = None
    session_id: str | None = None


class ProfileConfirmRequest(StrictRequest):
    worker_id: str | None = None
    confirm: bool = False


class FilterParseRequest(StrictRequest):
    query: str = Field(min_length=1, max_length=1000)
    language: str = "es"


class EnrichmentPlanRequest(StrictRequest):
    faena_id: str | None = None


class EnrichmentAnswerRequest(StrictRequest):
    worker_id: str = Field(min_length=1)
    approve: bool = False
    skills_add: list[str] = Field(default_factory=list)
    transport_add: list[str] = Field(default_factory=list)
    available_next_days: int | None = Field(default=None, ge=1, le=14)


@router.get("/skills/catalog", operation_id="get_skills_catalog")
def get_skills_catalog(
    session=Depends(require_role("CONTRACTOR", "WORKER", "SYSTEM", "REVIEWER")),
):
    return {
        "catalog": [
            {
                "code": item["code"],
                "label_es": item["label_es"],
                "label_ht": item["label_ht"],
                "aliases": list(item["aliases"]),
            }
            for item in smart_filter.SKILLS_CATALOG
        ]
    }


@router.post("/agents/profile/interview", operation_id="smart_profile_interview")
def smart_profile_interview(
    body: ProfileInterviewRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    target_worker = session.actor_id if session.role == "WORKER" else body.worker_id
    if not target_worker:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id` para la entrevista")
    return smart_profile.run_interview_turn(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=target_worker,
        message=body.message,
        channel=body.channel,
        language=body.language,
        session_id=body.session_id,
    )


@router.post("/agents/profile/interview/{session_id}/confirm", operation_id="smart_profile_confirm")
def smart_profile_confirm(
    session_id: str,
    body: ProfileConfirmRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    target_worker = session.actor_id if session.role == "WORKER" else body.worker_id
    if not target_worker:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id` para confirmar el perfil")
    return smart_profile.confirm_interview_session(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=target_worker,
        session_id=session_id,
        confirm=body.confirm,
        actor_id=session.actor_id,
    )


@router.post("/agents/filter/parse", operation_id="smart_filter_parse")
def smart_filter_parse(
    request: Request,
    body: FilterParseRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_filter.query_and_rank_workers(
        conn,
        clock,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        raw_query=body.query,
        language=body.language,
        settings=request.app.state.settings,
    )


@router.post("/agents/enrichment/plan", operation_id="smart_enrichment_plan")
def smart_enrichment_plan(
    body: EnrichmentPlanRequest | None = None,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_enrichment.create_enrichment_plan(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=body.faena_id if body else None,
    )


@router.post("/agents/enrichment/{plan_id}/answer", operation_id="smart_enrichment_answer")
def smart_enrichment_answer(
    plan_id: str,
    body: EnrichmentAnswerRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_enrichment.apply_enrichment_answer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        plan_id=plan_id,
        worker_id=body.worker_id,
        actor_id=session.actor_id,
        approve=body.approve,
        skills_add=body.skills_add,
        transport_add=body.transport_add,
        available_next_days=body.available_next_days,
    )
