"""Agente de interpretación de evaluaciones bilaterales (F10): relato libre → propuesta estructurada.

Contrato ``evaluation_proposal.v1`` (entregado al flujo de evaluación): la propuesta **no se guarda**. La persona
la revisa y la envía ella misma a ``POST /api/evaluations`` (o ``/rectify``) con ``submit_body``. Este módulo no
cierra jornadas, no puntúa y no escribe en ``evaluations``.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Literal

from pydantic import Field

from yunta.agents.llm_client import LLMStrictModel, MistralLLMClient, sanitize_untrusted_text
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import passport as passport_svc
from yunta.services.common import load_assignment
from yunta.services.evaluation_catalog import EVALUATION_ANSWER_VALUES, questions_for

CONTRACT_VERSION = "evaluation_proposal.v1"
_CLOSED_PROOF = {"AWAITING_ACK", "VERIFIED_BILATERAL", "CLOSED_UNVERIFIED"}


class EvaluationAnswerLLM(LLMStrictModel):
    question: str
    answer: Literal["SI", "NO", "NO_APLICA", "NO_SE", "PREFIERO_NO_RESPONDER"]


class EvaluationParseLLM(LLMStrictModel):
    answers: list[EvaluationAnswerLLM] = Field(default_factory=list)
    observed_competencies: list[str] = Field(default_factory=list)
    contextual_reference: str = Field(default="", max_length=300)
    summary_for_confirmation: str = Field(default="", max_length=500)
    rejected_unsafe_request: bool = False


def _assert_participant(
    conn: sqlite3.Connection, *, tenant_id: str, assignment_id: str, direction: str, actor_role: str, actor_id: str
) -> sqlite3.Row:
    """Mismas reglas de autoría que el envío: solo quien participó, en su dirección, dentro de su tenant."""
    if direction not in {"WORKER_TO_CONTRACTOR", "CONTRACTOR_TO_WORKER"}:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Dirección de evaluación inválida")
    if actor_role == "WORKER" and direction != "WORKER_TO_CONTRACTOR":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un trabajador solo puede evaluar al contratista")
    if actor_role == "CONTRACTOR" and direction != "CONTRACTOR_TO_WORKER":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un contratista solo puede evaluar al trabajador")
    try:
        asg = load_assignment(conn, assignment_id)
    except YuntaError:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada") from None
    if str(asg["tenant_id"]) != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    faena = conn.execute("SELECT contractor_id FROM faenas WHERE id = ?", (asg["faena_id"],)).fetchone()
    if actor_role == "WORKER" and actor_id != str(asg["worker_id"]):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador participante puede evaluar esta asignación")
    if actor_role == "CONTRACTOR" and (faena is None or actor_id != str(faena["contractor_id"])):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el contratista participante puede evaluar esta asignación")
    return asg


def propose_evaluation(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    assignment_id: str,
    direction: str,
    text: str,
    actor_role: str,
    actor_id: str,
    llm_client: MistralLLMClient | None,
) -> dict[str, Any]:
    cleaned = (text or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El relato de la evaluación no puede estar vacío")
    if llm_client is None:
        raise YuntaError(
            ErrorCode.PROVIDER_UNAVAILABLE,
            "Asistente LLM (Mistral) no configurado; registra la evaluación con las respuestas manuales.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True, "mutates_state": False},
        )
    asg = _assert_participant(
        conn, tenant_id=tenant_id, assignment_id=assignment_id, direction=direction, actor_role=actor_role,
        actor_id=actor_id,
    )
    allowed = [q["key"] for q in questions_for(direction)]
    proof = conn.execute(
        "SELECT status FROM proof_summaries WHERE tenant_id = ? AND assignment_id = ?", (tenant_id, assignment_id)
    ).fetchone()
    proof_status = str(proof["status"]) if proof else None
    existing = conn.execute(
        "SELECT id FROM evaluations WHERE tenant_id = ? AND assignment_id = ? AND direction = ? "
        "AND status != 'WITHDRAWN' ORDER BY version DESC LIMIT 1",
        (tenant_id, assignment_id, direction),
    ).fetchone()

    res = llm_client.complete_structured(
        agent_name="evaluation_parse",
        template_key="evaluation_parse.v2",
        user_prompt=(
            f"Dirección={direction}\n"
            f"Preguntas permitidas (clave → respuesta SI, NO, NO_APLICA, NO_SE o PREFIERO_NO_RESPONDER): "
            f"{', '.join(allowed)}\n"
            f"Relato del evaluador:\n{sanitize_untrusted_text(cleaned)}"
        ),
        response_model=EvaluationParseLLM,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
        actor_id=actor_id,
        subject_id=str(asg["worker_id"]),
    )
    parsed: EvaluationParseLLM = res.parsed  # type: ignore[assignment]
    if parsed.rejected_unsafe_request:
        raise YuntaError(
            ErrorCode.FORBIDDEN, "El relato intentó una acción no autorizada y fue bloqueado.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED", "mutates_state": False},
        )

    answers: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in parsed.answers:
        if item.question in allowed and item.question not in seen and item.answer in EVALUATION_ANSWER_VALUES:
            seen.add(item.question)
            answers.append({"question": item.question, "answer": item.answer})
    catalog = {c["code"] for c in passport_svc.list_competency_catalog(conn)}
    observed = (
        list(dict.fromkeys(c.strip().lower() for c in parsed.observed_competencies if c.strip().lower() in catalog))
        if direction == "CONTRACTOR_TO_WORKER"
        else []
    )
    return {
        "contract_version": CONTRACT_VERSION,
        "assignment_id": assignment_id,
        "direction": direction,
        "proposed_answers": answers,
        "unanswered_questions": [q for q in allowed if q not in seen],
        "observed_competencies": observed,
        "contextual_reference": parsed.contextual_reference,
        "summary_for_confirmation": parsed.summary_for_confirmation,
        "action_hint": "RECTIFY" if existing else "SUBMIT",
        "existing_evaluation_id": str(existing["id"]) if existing else None,
        "shift_closed": proof_status in _CLOSED_PROOF,
        "proof_status": proof_status,
        "submit_body": {"assignment_id": assignment_id, "direction": direction, "answers": answers},
        "requires_confirmation": True,
        "prompt_version": res.prompt_version,
        "llm_trace_id": res.trace_id,
        "llm_metrics": res.metrics(),
        "mutates_state": False,
    }
