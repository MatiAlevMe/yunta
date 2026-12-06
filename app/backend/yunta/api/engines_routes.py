"""Rutas HTTP de los motores integrados: Optimizador (F05), Smart Recovery (F07), What-If (F08/F14) y Confianza (F09/F13/F10/F03)."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import (
    EvaluationCreateRequest,
    EvidenceAppealRequest,
    EvidenceCorrectRequest,
    EvidenceCreateRequest,
    OpportunityCostRequest,
    OptimizationProposeRequest,
    ProofEventRequest,
    ScenarioCreateRequest,
    ScenarioEconomicsRequest,
)
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.engines import confidence_adapter, optimizer_adapter, recovery_adapter, what_if_adapter

router = APIRouter(prefix="/api", tags=["engines"])


# --- F05: Optimizador Multifaena (solo lectura) ---


@router.post("/optimization/propose", operation_id="propose_optimization")
def propose_optimization(
    body: OptimizationProposeRequest | None = None,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    timeout = body.timeout_seconds if body else 2.0
    return optimizer_adapter.propose_for_tenant(
        conn, clock, session.tenant_id, timeout_seconds=timeout
    )


@router.post("/optimization/opportunity-cost", operation_id="optimization_opportunity_cost")
def optimization_opportunity_cost(
    body: OpportunityCostRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return optimizer_adapter.evaluate_opportunity_cost(
        conn, clock, session.tenant_id, body.option_id, timeout_seconds=body.timeout_seconds
    )


# --- F07: Smart Recovery & Continuidad ---


@router.get("/faenas/{faena_id}/recovery-plan", operation_id="get_faena_recovery_plan")
def get_faena_recovery_plan(
    faena_id: str,
    include_diagnostic: bool = Query(default=True),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return recovery_adapter.plan_faena_recovery(
        conn,
        clock,
        session.tenant_id,
        faena_id,
        include_diagnostic=include_diagnostic,
    )


@router.get("/workers/me/continuity", operation_id="get_worker_continuity")
def get_worker_continuity(
    worker_id: str | None = Query(default=None),
    requested: bool = Query(default=True),
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    target_worker = session.actor_id if session.role == "WORKER" else (worker_id or session.actor_id)
    if session.role == "WORKER" and worker_id and worker_id != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "No puedes consultar rutas de otra persona")
    return recovery_adapter.recommend_worker_continuity(
        conn, clock, session.tenant_id, target_worker, requested=requested
    )


# --- F08 / F14: What-If Prescriptivo y Económico ---


@router.post("/scenarios/diagnose", operation_id="diagnose_scenario")
def diagnose_scenario(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return what_if_adapter.diagnose_tenant(conn, clock, session.tenant_id)


@router.post("/scenarios", status_code=201, operation_id="create_scenario")
def create_scenario(
    body: ScenarioCreateRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return what_if_adapter.run_scenario(
        conn,
        clock,
        session.tenant_id,
        actor_id=session.actor_id,
        scenario_id=body.scenario_id,
        interventions_data=[item.model_dump(mode="json") for item in body.interventions],
        expected_snapshot_hash=body.expected_snapshot_hash,
        timeout_seconds=body.timeout_seconds,
    )


@router.get("/scenarios/{scenario_id}", operation_id="get_scenario")
def get_scenario(
    scenario_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return what_if_adapter.get_scenario(conn, session.tenant_id, scenario_id)


@router.post("/scenarios/{scenario_id}/economics", operation_id="evaluate_scenario_economics")
def evaluate_scenario_economics(
    scenario_id: str,
    body: ScenarioEconomicsRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return what_if_adapter.evaluate_scenario_economics(
        conn,
        session.tenant_id,
        scenario_id,
        currency=body.currency,
        contribution_per_journey_minor=body.contribution_per_journey_minor,
        incremental_action_cost_minor=body.incremental_action_cost_minor,
        realization_rate_bps=body.realization_rate_bps,
        assumptions_source=body.assumptions_source,
        note=body.note,
        existing_cost_minor=body.existing_cost_minor,
        additional_journeys_override=body.additional_journeys_override,
    )


# --- F09 / F13 / F10 / F03: Motor de Confianza ---


@router.post("/evidence", status_code=201, operation_id="create_evidence")
def create_evidence_endpoint(
    body: EvidenceCreateRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.create_evidence(
        conn,
        clock,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        kind=body.kind,
        status=body.status,
        purpose=body.purpose,
        summary=body.summary,
        source_provider=body.source_provider,
        source_title=body.source_title,
        source_reference=body.source_reference,
        source_provenance=body.source_provenance,
        valid_from=body.valid_from,
        valid_until=body.valid_until,
        limitations=tuple(body.limitations),
    )


@router.get("/evidence/{subject_type}/{subject_id}", operation_id="list_subject_evidence")
def list_subject_evidence(
    subject_type: str,
    subject_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if session.role == "WORKER" and (subject_type != "WORKER" or subject_id != session.actor_id):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo puedes consultar tu propia evidencia")
    return confidence_adapter.list_evidence_with_alerts(
        conn, clock, tenant_id=session.tenant_id, subject_type=subject_type, subject_id=subject_id
    )


@router.post("/evidence/{evidence_id}/correct", operation_id="correct_evidence")
def correct_evidence_endpoint(
    evidence_id: str,
    body: EvidenceCorrectRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.correct_evidence_record(
        conn,
        clock,
        tenant_id=session.tenant_id,
        evidence_id=evidence_id,
        new_summary=body.new_summary,
        reason=body.reason,
        reviewer_ref=session.actor_id,
    )


@router.post("/evidence/{evidence_id}/appeal", operation_id="appeal_evidence")
def appeal_evidence_endpoint(
    evidence_id: str,
    body: EvidenceAppealRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.appeal_evidence_record(
        conn, clock, tenant_id=session.tenant_id, evidence_id=evidence_id, reason=body.reason
    )


@router.post("/proof/{assignment_id}/event", operation_id="record_proof_event")
def record_proof_event_endpoint(
    assignment_id: str,
    body: ProofEventRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    actor = "WORKER" if session.role == "WORKER" else "CONTRACTOR"
    return confidence_adapter.record_proof_event(
        conn,
        clock,
        tenant_id=session.tenant_id,
        assignment_id=assignment_id,
        actor=actor,
        kind=body.kind,
        occurred_at=body.occurred_at,
        summary_version=body.summary_version,
        client_event_id=body.client_event_id,
        reason=body.reason,
    )


@router.get("/proof/{assignment_id}", operation_id="get_proof_summary")
def get_proof_summary_endpoint(
    assignment_id: str,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.get_proof_summary(conn, clock, session.tenant_id, assignment_id)


@router.post("/evaluations", status_code=201, operation_id="submit_evaluation")
def submit_evaluation_endpoint(
    body: EvaluationCreateRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if session.role == "WORKER" and body.direction != "WORKER_TO_CONTRACTOR":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un trabajador solo envía WORKER_TO_CONTRACTOR")
    if session.role == "CONTRACTOR" and body.direction != "CONTRACTOR_TO_WORKER":
        raise YuntaError(ErrorCode.FORBIDDEN, "Un contratista solo envía CONTRACTOR_TO_WORKER")
    return confidence_adapter.submit_evaluation(
        conn,
        clock,
        tenant_id=session.tenant_id,
        assignment_id=body.assignment_id,
        direction=body.direction,
        answers=[(item.question, item.answer) for item in body.answers],
    )


@router.get("/evaluations/aggregates/{subject_id}", operation_id="get_evaluation_aggregates")
def get_evaluation_aggregates_endpoint(
    subject_id: str,
    min_sample: int = Query(default=5, ge=1, le=50),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return confidence_adapter.get_evaluation_aggregates(
        conn, session.tenant_id, subject_id, min_sample=min_sample
    )


@router.get("/trust-card/{subject_type}/{subject_id}", operation_id="get_trust_card")
def get_trust_card_endpoint(
    subject_type: str,
    subject_id: str,
    min_sample: int = Query(default=5, ge=1, le=50),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if session.role == "WORKER" and (subject_type != "WORKER" or subject_id != session.actor_id):
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo puedes consultar tu propia tarjeta laboral")
    return confidence_adapter.get_trust_card(
        conn,
        clock,
        tenant_id=session.tenant_id,
        subject_type=subject_type,
        subject_id=subject_id,
        min_sample=min_sample,
    )
