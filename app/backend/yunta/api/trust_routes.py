"""Rutas HTTP de la etapa de confianza (F09/F13/F10/F16, ADR 0009).

Se mantienen en un módulo propio para no ampliar `engines_routes.py` y coordinar con su dueño
(Agente 1). El actor siempre viene de la sesión; nunca del payload.
"""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query, Request

from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.schemas import (
    EvaluationAppealResolveRequest,
    EvidenceCreateRequest,
    EvidenceReviewRequest,
    EvidenceRevokeRequest,
    ProofCodeIssueRequest,
    ProofResolveRequest,
    ProofSyncRequest,
)
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.engines import confidence_adapter, trust_metrics
from yunta.services import proof_sync

router = APIRouter(prefix="/api", tags=["trust"])


# --- F09 evidencia: solicitud, revisión, revocación e historial ---


@router.post("/evidence/requests", status_code=201, operation_id="request_evidence")
def request_evidence_endpoint(
    body: EvidenceCreateRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.request_evidence(
        conn,
        clock,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        subject_type=body.subject_type,
        subject_id=body.subject_id,
        kind=body.kind,
        purpose=body.purpose,
        summary=body.summary,
        source_provider=body.source_provider,
        source_title=body.source_title,
        source_reference=body.source_reference,
        source_provenance=body.source_provenance,
        scope=body.scope,
        valid_from=body.valid_from,
        valid_until=body.valid_until,
        limitations=tuple(body.limitations),
        responsible_ref=body.responsible_ref,
    )


@router.post("/evidence/{evidence_id}/review", operation_id="review_evidence")
def review_evidence_endpoint(
    evidence_id: str,
    body: EvidenceReviewRequest,
    session=Depends(require_role("REVIEWER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.review_evidence(
        conn,
        clock,
        tenant_id=session.tenant_id,
        evidence_id=evidence_id,
        reviewer_ref=session.actor_id,
        summary=body.summary,
        valid_from=body.valid_from,
        valid_until=body.valid_until,
        limitations=tuple(body.limitations),
    )


@router.post("/evidence/{evidence_id}/revoke", operation_id="revoke_evidence")
def revoke_evidence_endpoint(
    evidence_id: str,
    body: EvidenceRevokeRequest,
    session=Depends(require_role("REVIEWER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.revoke_evidence_record(
        conn,
        clock,
        tenant_id=session.tenant_id,
        evidence_id=evidence_id,
        reason=body.reason,
        reviewer_ref=session.actor_id,
    )


@router.get("/evidence/id/{evidence_id}/history", operation_id="get_evidence_history")
def get_evidence_history_endpoint(
    evidence_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.list_evidence_history(
        conn, clock, tenant_id=session.tenant_id, evidence_id=evidence_id
    )


# --- F13 Yunta Proof: código, resolución de disputa, historial laboral ---


@router.post("/proof/{assignment_id}/code", operation_id="issue_proof_code")
def issue_proof_code_endpoint(
    assignment_id: str,
    request: Request,
    body: ProofCodeIssueRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if request.app.state.settings.proof_challenge_required:
        raise YuntaError(ErrorCode.CONFLICT, "La política requiere un desafío QR/OTP para Proof")
    confidence_adapter.assert_proof_access(
        conn, tenant_id=session.tenant_id, assignment_id=assignment_id,
        actor_role=session.role, actor_id=session.actor_id,
    )
    return confidence_adapter.issue_proof_code(
        conn,
        clock,
        tenant_id=session.tenant_id,
        assignment_id=assignment_id,
        worker_id=body.worker_id,
        issued_by=session.actor_id,
        ttl_hours=body.ttl_hours,
    )


@router.post("/proof/{assignment_id}/resolve", operation_id="resolve_proof_dispute")
def resolve_proof_dispute_endpoint(
    assignment_id: str,
    body: ProofResolveRequest,
    session=Depends(require_role("REVIEWER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    confidence_adapter.assert_proof_access(
        conn, tenant_id=session.tenant_id, assignment_id=assignment_id,
        actor_role=session.role, actor_id=session.actor_id,
    )
    return confidence_adapter.resolve_proof_dispute(
        conn,
        clock,
        tenant_id=session.tenant_id,
        assignment_id=assignment_id,
        reviewer_ref=session.actor_id,
        reason=body.reason,
        new_checkin=body.new_checkin,
        new_checkout=body.new_checkout,
    )


@router.get("/workers/{worker_id}/labor-history", operation_id="get_worker_labor_history")
def get_worker_labor_history_endpoint(
    worker_id: str,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    if session.role == "WORKER" and worker_id != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo puedes consultar tu propio historial laboral")
    return trust_metrics.get_worker_labor_history(
        conn, clock, tenant_id=session.tenant_id, worker_id=worker_id
    )


# --- F16 sincronización offline de Proof (check-in / check-out) ---


@router.post("/sync/proof-events", operation_id="sync_proof_events")
def sync_proof_events_endpoint(
    body: ProofSyncRequest,
    request: Request,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return proof_sync.sync_proof_events(
        conn,
        clock,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        actor_role=session.role,
        events=[item.model_dump(mode="json") for item in body.events],
        challenge_required=request.app.state.settings.proof_challenge_required,
    )


# --- F10 resolución de apelación y métricas verificadas ---


@router.post("/evaluations/{evaluation_id}/resolve-appeal", operation_id="resolve_evaluation_appeal")
def resolve_evaluation_appeal_endpoint(
    evaluation_id: str,
    body: EvaluationAppealResolveRequest,
    session=Depends(require_role("REVIEWER", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return confidence_adapter.resolve_evaluation_appeal(
        conn,
        clock,
        tenant_id=session.tenant_id,
        evaluation_id=evaluation_id,
        reviewer_ref=session.actor_id,
        uphold=body.uphold,
        reason=body.reason,
    )


@router.get("/trust/metrics", operation_id="get_trust_metrics")
def get_trust_metrics_endpoint(
    faena_id: str | None = Query(default=None),
    min_sample: int = Query(default=5, ge=1, le=50),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return trust_metrics.get_proof_metrics(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=faena_id,
        evaluation_min_sample=min_sample,
    )
