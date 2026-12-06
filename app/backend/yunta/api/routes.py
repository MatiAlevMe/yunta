"""Rutas HTTP mínimas de H3. El contrato se congela en H5; aquí no hay voz ni estáticos."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Header, Request

from yunta.api.demo_projections import faena_detail
from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.openapi import FUTURE_FUNCTIONS
from yunta.api.schemas import (
    AcceptRequest,
    ArrivalSyncRequest,
    CancelRequest,
    DeclineRequest,
    FaenaCreate,
    FaenaUpdate,
    OfferRequest,
    PublishRequest,
    RecoverRequest,
    WaitlistRequest,
    WorkerCreate,
)
from yunta.contracts.clock import Clock
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.services import arrivals as arrivals_svc
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
from yunta.services import recovery as recovery_svc
from yunta.services import workers as workers_svc
from yunta.services.common import load_faena
from yunta.services.dashboard import dashboard as dashboard_projection
from yunta.services.idempotency import IdempotencyScope, lookup, store

router = APIRouter(prefix="/api")


def _demo_epoch(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    return str(row["demo_run_id"]) if row is not None and row["demo_run_id"] else "demo"


@router.post("/workers", status_code=201, operation_id="create_worker")
def create_worker(
    body: WorkerCreate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return workers_svc.create_worker(
        conn,
        clock,
        tenant_id=session.tenant_id,
        alias=body.alias,
        language=body.language,
        skills=body.skills,
        transport_preferences=body.transport_preferences,
        opt_in=body.opt_in,
    )


@router.post("/faenas", status_code=201, operation_id="create_faena")
def create_faena(
    body: FaenaCreate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.create_faena(
        conn,
        clock,
        tenant_id=session.tenant_id,
        contractor_id=session.actor_id,
        title=body.title,
        location_label=body.location_label,
        start_at=body.start_at,
        end_at=body.end_at,
        timezone=body.timezone,
        capacity=body.capacity,
        currency=body.currency,
        declared_pay_minor=body.declared_pay_minor,
        pay_unit=body.pay_unit,
        required_skills=body.required_skills,
    )


@router.get("/faenas", operation_id="list_faenas")
def list_faenas(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return {"faenas": faenas_svc.list_faenas(conn, session.tenant_id)}


@router.get("/faenas/{faena_id}", operation_id="get_faena")
def get_faena(
    faena_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return faenas_svc.get_faena(conn, faena_id, session.tenant_id)


@router.patch("/faenas/{faena_id}", operation_id="update_faena")
def update_faena(
    faena_id: str,
    body: FaenaUpdate,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    changes = body.model_dump(exclude_none=True)
    expected_version = changes.pop("expected_version")
    return faenas_svc.update_faena(
        conn,
        clock,
        faena_id=faena_id,
        tenant_id=session.tenant_id,
        expected_version=expected_version,
        changes=changes,
        actor_id=session.actor_id,
    )


@router.post("/faenas/{faena_id}/publish", operation_id="publish_faena")
def publish_faena(
    faena_id: str,
    body: PublishRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return faenas_svc.publish_faena(
        conn,
        clock,
        faena_id=faena_id,
        tenant_id=session.tenant_id,
        expected_version=body.expected_version,
        actor_id=session.actor_id,
    )


@router.post("/assignments/offer", status_code=201, operation_id="offer_assignment")
def offer(
    body: OfferRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    return cupos.offer(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=body.faena_id,
        worker_id=body.worker_id,
        actor_id=session.actor_id,
        demo_run_id=epoch,
        idempotency_key=body.idempotency_key or idempotency_header,
        epoch=epoch,
    )


@router.get("/assignments/{assignment_id}", operation_id="get_assignment")
def get_assignment(
    assignment_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    assignment = cupos.get_assignment(conn, assignment_id)
    if assignment["tenant_id"] != session.tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    if session.role == "WORKER" and assignment["worker_id"] != session.actor_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La asignación pertenece a otra persona")
    return assignment


@router.post("/assignments/{assignment_id}/accept", operation_id="accept_assignment")
def accept(
    assignment_id: str,
    body: AcceptRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    return cupos.accept(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        terms_version=body.terms_version,
        opt_in_waitlist=body.opt_in_waitlist,
        transport_option_id=body.transport_option_id,
        explicit_acceptance=body.explicit_acceptance,
        expected_version=body.expected_version,
        demo_run_id=epoch,
        idempotency_key=body.idempotency_key or idempotency_header,
        epoch=epoch,
    )


@router.post("/assignments/{assignment_id}/decline", operation_id="decline_assignment")
def decline(
    assignment_id: str,
    body: DeclineRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    return cupos.decline(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        reason=body.reason,
        expected_version=body.expected_version,
        idempotency_key=body.idempotency_key or idempotency_header,
        epoch=epoch,
        demo_run_id=epoch,
    )


@router.post("/assignments/{assignment_id}/cancel", operation_id="cancel_assignment")
def cancel(
    assignment_id: str,
    body: CancelRequest,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    effective_key = body.idempotency_key or idempotency_header
    if session.role == "WORKER":
        if body.explicit_confirmation != "SI CANCELO":
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                'Se requiere confirmación explícita "SI CANCELO" (D4)',
            )
        return cupos.cancel(
            conn,
            clock,
            assignment_id=assignment_id,
            worker_id=session.actor_id,
            tenant_id=session.tenant_id,
            reason=body.reason,
            actor_type=ActorType.WORKER,
            actor_id=session.actor_id,
            expected_version=body.expected_version,
            idempotency_key=effective_key,
            epoch=epoch,
            demo_run_id=epoch,
        )

    clean_reason = (body.reason or "").strip()
    if len(clean_reason) < 3:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "El contratista debe registrar un motivo obligatorio de al menos 3 caracteres",
        )
    if body.explicit_confirmation not in (True, "SI CANCELO"):
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Se requiere confirmación explícita del contratista para cancelar",
        )
    actor_type = ActorType.CONTRACTOR if session.role == "CONTRACTOR" else ActorType.SYSTEM
    return cupos.cancel(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=None,
        tenant_id=session.tenant_id,
        reason=clean_reason,
        actor_type=actor_type,
        actor_id=session.actor_id,
        expected_version=body.expected_version,
        idempotency_key=effective_key,
        epoch=epoch,
        demo_run_id=epoch,
    )


@router.post("/assignments/{assignment_id}/waitlist", operation_id="join_waitlist")
def join_waitlist(
    assignment_id: str,
    body: WaitlistRequest,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    return cupos.join_waitlist(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        expected_version=body.expected_version,
        idempotency_key=body.idempotency_key or idempotency_header,
        epoch=epoch,
        demo_run_id=epoch,
    )


@router.post("/faenas/{faena_id}/recover", operation_id="recover_faena")
def recover_faena(
    faena_id: str,
    body: RecoverRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
):
    epoch = _demo_epoch(conn)
    effective_key = body.idempotency_key or idempotency_header
    scope = (
        IdempotencyScope(session.tenant_id, session.actor_id, "recover", effective_key, epoch)
        if effective_key
        else None
    )
    payload: dict[str, object] = {
        "faena_id": faena_id,
        "expected_faena_version": body.expected_faena_version,
    }
    if scope is not None:
        found = lookup(conn, scope, payload)
        if found is not None:
            return found

    faena = load_faena(conn, faena_id, session.tenant_id)
    if body.expected_faena_version is not None and faena["version"] != body.expected_faena_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La faena cambió en el servidor; recarga antes de ejecutar recuperación",
            {"actual": faena["version"], "esperada": body.expected_faena_version},
        )

    results = recovery_svc.recover(
        conn,
        clock,
        tenant_id=session.tenant_id,
        faena_id=faena_id,
        demo_run_id=epoch,
    )
    detail = faena_detail(conn, load_faena(conn, faena_id, session.tenant_id))
    detail["recovery_results"] = results
    if scope is not None:
        with write_tx(conn):
            store(conn, scope, payload, detail)
    return detail


@router.post("/arrivals/sync", operation_id="sync_arrivals")
def sync_arrivals(
    body: ArrivalSyncRequest,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    return arrivals_svc.sync_batch(
        conn,
        clock,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        actor_role=session.role,
        events=[item.model_dump() for item in body.events],
    )


@router.get("/dashboard", operation_id="get_dashboard")
def dashboard(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return dashboard_projection(conn, session.tenant_id)


@router.get("/capabilities", operation_id="get_capabilities")
async def capabilities(
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
):
    """Capacidades reales de esta instancia; las funciones futuras no se anuncian como disponibles."""
    registry = getattr(request.app.state, "ports", None)
    payload: dict = {
        "capabilities": registry.capabilities() if registry is not None else {},
        "future_functions": list(FUTURE_FUNCTIONS),
    }
    voice_adapter = getattr(request.app.state, "voice_adapter", None)
    channel_adapter = getattr(request.app.state, "channel_adapter", None)
    translator = getattr(request.app.state, "translator", None)
    if voice_adapter is not None and channel_adapter is not None and translator is not None:
        cached_voice = getattr(request.app.state, "voice_capability_cached", None)
        voice_report = cached_voice or await voice_adapter.capability_report(verify_provider=False)
        payload["integrations"] = {
            "voice": voice_report.model_dump(mode="json"),
            "channel": channel_adapter.capability_report().model_dump(mode="json"),
            "translation": translator.capability_report().model_dump(mode="json"),
        }
    return payload
