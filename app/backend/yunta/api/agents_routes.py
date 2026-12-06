"""Rutas HTTP de los agentes LLM (F02/F03/F04/F08/F10). Todos **proponen**; ninguno confirma ni muta por sí solo.

Las rutas que mutan el Pasaporte (``…/confirm`` y ``…/answer``) exigen una confirmación explícita de una
persona autenticada; el actor siempre sale de la sesión, nunca del payload. Sin proveedor LLM disponible
responden 503 ``LLM_UNAVAILABLE`` con ``manual_edit_available=true`` (fail-closed, sin heurísticas).
"""

from __future__ import annotations

import sqlite3
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from yunta.agents import evaluation_parser, smart_enrichment, smart_filter, smart_profile
from yunta.agents.llm_client import MistralLLMClient
from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import evaluation_catalog
from yunta.services import passport as passport_svc

router = APIRouter(prefix="/api", tags=["agents"])

TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class ProfileInterviewRequest(StrictRequest):
    worker_id: str | None = None  # solo lo usa SYSTEM; un trabajador siempre habla por sí mismo
    message: str = Field(min_length=1, max_length=1500)
    channel: Literal["web", "whatsapp", "voice"] = "web"
    language: Literal["es", "ht"] | None = None
    session_id: str | None = None


class ProfileConfirmRequest(StrictRequest):
    confirm: bool = False


class FilterParseRequest(StrictRequest):
    query: str = Field(min_length=1, max_length=1000)
    language: Literal["es", "ht"] = "es"


class EnrichmentPlanRequest(StrictRequest):
    faena_id: str | None = None


class WindowIn(StrictRequest):
    start_at: str = Field(min_length=10, max_length=40)
    end_at: str = Field(min_length=10, max_length=40)


class EnrichmentProposeRequest(StrictRequest):
    worker_id: str | None = None  # un trabajador responde por sí mismo
    text: str = Field(min_length=1, max_length=1000)


class EnrichmentAnswerRequest(StrictRequest):
    worker_id: str | None = None
    approve: bool = False
    from_proposal: bool = False
    skills_add: list[str] = Field(default_factory=list, max_length=20)
    transport_add: list[str] = Field(default_factory=list, max_length=10)
    availability_windows: list[WindowIn] = Field(default_factory=list, max_length=14)
    available_next_days: int | None = Field(default=None, ge=1, le=14)
    day_start_time: str | None = Field(default=None, pattern=TIME_PATTERN)
    day_end_time: str | None = Field(default=None, pattern=TIME_PATTERN)


class EvaluationParseRequest(StrictRequest):
    assignment_id: str = Field(min_length=1)
    direction: Literal["WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"]
    text: str = Field(min_length=1, max_length=1500)


class EvaluationProposalDTO(BaseModel):
    """Contrato ``evaluation_proposal.v1`` entregado al flujo de evaluación bilateral."""

    model_config = ConfigDict(extra="allow")

    contract_version: Literal["evaluation_proposal.v1"]
    assignment_id: str
    direction: Literal["WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"]
    proposed_answers: list[dict[str, str]]
    unanswered_questions: list[str]
    observed_competencies: list[str]
    action_hint: Literal["SUBMIT", "RECTIFY"]
    existing_evaluation_id: str | None = None
    shift_closed: bool
    proof_status: str | None = None
    submit_body: dict[str, Any]
    requires_confirmation: Literal[True]
    mutates_state: Literal[False]
    llm_trace_id: str | None = None
    prompt_version: str


def _llm_client(request: Request) -> MistralLLMClient | None:
    return getattr(request.app.state, "llm_client", None)


def _self_or_system(session: Any, requested: str | None) -> str:
    """Un trabajador actúa sobre sí mismo; SYSTEM debe indicar a quién. Nunca un tercero por payload."""
    if session.role == "WORKER":
        if requested and requested != session.actor_id:
            raise YuntaError(ErrorCode.FORBIDDEN, "Un trabajador solo puede operar sobre su propio Pasaporte.")
        return str(session.actor_id)
    if not requested:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id`")
    return requested


@router.get("/skills/catalog", operation_id="get_skills_catalog")
def get_skills_catalog(
    session=Depends(require_role("CONTRACTOR", "WORKER", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return {"catalog": passport_svc.list_competency_catalog(conn)}


@router.get("/agents/evaluations/questions", operation_id="get_evaluation_question_catalog")
def get_evaluation_question_catalog(session=Depends(require_role("CONTRACTOR", "WORKER", "SYSTEM", "REVIEWER"))):
    """Preguntas F10 por dirección (es/ht) y respuestas válidas: fuente única para clientes y agentes."""
    return evaluation_catalog.catalog()


# -- Smart Profile -------------------------------------------------------------------------------


@router.post("/agents/profile/interview", operation_id="smart_profile_interview")
def smart_profile_interview(
    request: Request,
    body: ProfileInterviewRequest,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_profile.run_interview_turn(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=_self_or_system(session, body.worker_id),
        message=body.message,
        channel=body.channel,
        language=body.language,
        session_id=body.session_id,
        llm_client=_llm_client(request),
    )


@router.get("/agents/profile/interview/{session_id}", operation_id="get_profile_interview_session")
def get_profile_interview_session(
    session_id: str,
    worker_id: str | None = None,
    session=Depends(require_role("WORKER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return smart_profile.get_interview_session(
        conn, tenant_id=session.tenant_id, worker_id=_self_or_system(session, worker_id), session_id=session_id
    )


@router.post("/agents/profile/interview/{session_id}/cancel", operation_id="smart_profile_cancel")
def smart_profile_cancel(
    session_id: str,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_profile.cancel_interview_session(
        conn, clock, tenant_id=session.tenant_id, worker_id=session.actor_id, session_id=session_id
    )


@router.post("/agents/profile/interview/{session_id}/confirm", operation_id="smart_profile_confirm")
def smart_profile_confirm(
    session_id: str,
    body: ProfileConfirmRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return smart_profile.confirm_interview_session(
        conn,
        clock,
        tenant_id=session.tenant_id,
        worker_id=session.actor_id,
        session_id=session_id,
        confirm=body.confirm,
        actor_id=session.actor_id,
    )


# -- Smart Filter --------------------------------------------------------------------------------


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
        llm_client=_llm_client(request),
    )


# -- Smart Enrichment ----------------------------------------------------------------------------


@router.post("/agents/enrichment/plan", operation_id="smart_enrichment_plan")
def smart_enrichment_plan(
    request: Request,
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
        llm_client=_llm_client(request),
        actor_id=session.actor_id,
    )


@router.post("/agents/enrichment/{plan_id}/propose", operation_id="smart_enrichment_propose")
def smart_enrichment_propose(
    request: Request,
    plan_id: str,
    body: EnrichmentProposeRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Interpreta la respuesta libre de un trabajador y deja una propuesta sin guardarla en el Pasaporte."""
    return smart_enrichment.propose_enrichment_answer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        plan_id=plan_id,
        worker_id=_self_or_system(session, body.worker_id) if session.role != "CONTRACTOR" else _required(body.worker_id),
        text=body.text,
        actor_id=session.actor_id,
        actor_role=session.role,
        llm_client=_llm_client(request),
    )


def _required(worker_id: str | None) -> str:
    if not worker_id:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `worker_id`")
    return worker_id


@router.post("/agents/enrichment/{plan_id}/answer", operation_id="smart_enrichment_answer")
def smart_enrichment_answer(
    request: Request,
    plan_id: str,
    body: EnrichmentAnswerRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Confirma (``approve=true``) datos de enriquecimiento: los de una propuesta o los ingresados explícitamente."""
    return smart_enrichment.apply_enrichment_answer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        plan_id=plan_id,
        worker_id=_self_or_system(session, body.worker_id) if session.role != "CONTRACTOR" else _required(body.worker_id),
        actor_id=session.actor_id,
        actor_role=session.role,
        approve=body.approve,
        from_proposal=body.from_proposal,
        skills_add=body.skills_add,
        transport_add=body.transport_add,
        availability_windows=[w.model_dump() for w in body.availability_windows],
        available_next_days=body.available_next_days,
        day_start_time=body.day_start_time,
        day_end_time=body.day_end_time,
        llm_client=_llm_client(request),
    )


# -- Interpretación de evaluaciones ---------------------------------------------------------------


@router.post(
    "/agents/evaluations/parse",
    operation_id="parse_evaluation_proposal",
    response_model=EvaluationProposalDTO,
)
def parse_evaluation_proposal(
    request: Request,
    body: EvaluationParseRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Convierte un relato libre en propuesta F10 (sin persistir); la persona la envía a ``/api/evaluations``."""
    return evaluation_parser.propose_evaluation(
        conn,
        clock,
        tenant_id=session.tenant_id,
        assignment_id=body.assignment_id,
        direction=body.direction,
        text=body.text,
        actor_role=session.role,
        actor_id=session.actor_id,
        llm_client=_llm_client(request),
    )
