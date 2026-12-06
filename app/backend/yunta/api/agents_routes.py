"""Rutas HTTP de agentes LLM (F02/F03/F04/F08/F10) y catálogo extensible de competencias."""

from __future__ import annotations

import sqlite3
from typing import Any, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from yunta.agents import smart_enrichment, smart_filter, smart_profile
from yunta.agents.llm_client import MistralLLMClient, sanitize_untrusted_text
from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import StrictRequest
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import passport as passport_svc

router = APIRouter(prefix="/api", tags=["agents"])


class ProfileInterviewRequest(StrictRequest):
    worker_id: str | None = None
    message: str = Field(min_length=1, max_length=1500)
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


class EvaluationParseRequest(StrictRequest):
    assignment_id: str = Field(min_length=1)
    direction: Literal["WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"]
    text: str = Field(min_length=1, max_length=1500)


class EvaluationAnswerItemLLM(BaseModel):
    question: str
    answer: Literal["SI", "NO"]


class EvaluationParseLLM(BaseModel):
    answers: list[EvaluationAnswerItemLLM] = Field(default_factory=list)
    observed_competencies: list[str] = Field(default_factory=list)
    contextual_reference: str = ""
    summary_for_confirmation: str = ""


def _llm_client(request: Request) -> MistralLLMClient | None:
    return getattr(request.app.state, "llm_client", None)


@router.get("/skills/catalog", operation_id="get_skills_catalog")
def get_skills_catalog(
    session=Depends(require_role("CONTRACTOR", "WORKER", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    rows = passport_svc.list_competency_catalog(conn)
    return {"catalog": rows}


@router.post("/agents/profile/interview", operation_id="smart_profile_interview")
def smart_profile_interview(
    request: Request,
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
        llm_client=_llm_client(request),
    )


@router.post("/agents/profile/interview/{session_id}/confirm", operation_id="smart_profile_confirm")
def smart_profile_confirm(
    session_id: str,
    body: ProfileConfirmRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    target_worker = session.actor_id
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
        llm_client=_llm_client(request),
    )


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
    )


@router.post("/agents/enrichment/{plan_id}/answer", operation_id="smart_enrichment_answer")
def smart_enrichment_answer(
    request: Request,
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
        llm_client=_llm_client(request),
    )


@router.post("/agents/evaluations/parse", operation_id="parse_evaluation_proposal")
def parse_evaluation_proposal(
    request: Request,
    body: EvaluationParseRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Convierte texto/transcripción libre en propuesta estructurada F10 vía Mistral (sin persistir)."""
    client = _llm_client(request)
    if client is None:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Asistente LLM (Mistral) no configurado; registra la evaluación con botones SI/NO manuales.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
        )
    if body.direction == "WORKER_TO_CONTRACTOR":
        questions = [
            "cumplio_pago",
            "cumplio_horario",
            "transporte_cumplido",
            "condiciones_informadas",
            "servicios_basicos",
            "buen_trato",
        ]
    else:
        questions = [
            "actividad_realizada",
            "competencia_observada",
            "volveria_a_convocar",
        ]

    res = client.complete_structured(
        agent_name="evaluation_parse",
        template_key="evaluation_parse.v1",
        user_prompt=(
            f"Dirección={body.direction}\n"
            f"Preguntas permitidas (respuestas estrictas SI o NO): {', '.join(questions)}\n"
            f"Relato del evaluador:\n{sanitize_untrusted_text(body.text)}"
        ),
        response_model=EvaluationParseLLM,
        conn=conn,
        clock=clock,
        tenant_id=session.tenant_id,
    )
    parsed: EvaluationParseLLM = res.parsed  # type: ignore[assignment]
    return {
        "assignment_id": body.assignment_id,
        "direction": body.direction,
        "proposed_answers": [a.model_dump() for a in parsed.answers if a.question in questions],
        "observed_competencies": parsed.observed_competencies,
        "contextual_reference": parsed.contextual_reference,
        "summary_for_confirmation": parsed.summary_for_confirmation,
        "llm_trace_id": res.trace_id,
        "mutates_state": False,
    }
