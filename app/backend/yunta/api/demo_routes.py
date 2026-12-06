"""Rutas de solo lectura para la demo web (`/api/demo/*`).

Se mantienen separadas de `/api/*` para no cambiar el contrato del Core. Toda lectura exige
`X-Demo-Access`; el actor y el tenant salen de la sesión, nunca del payload.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request

from yunta.api.demo_projections import (
    assignment_record,
    dashboard_snapshot,
    faena_detail,
    faenas as list_faenas_projection,
    worker_assignments,
)
from yunta.api.deps import get_clock, get_db, require_role
from yunta.api.runtime_status import runtime_status
from yunta.api.schemas import AcceptRequest, CancelRequest, DeclineRequest, RecoverRequest
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import read_tx
from yunta.integrations.core_bridge import schedule_outbox_dispatch
from yunta.services import assignments as cupos
from yunta.services import recovery as recovery_svc
from yunta.services.common import load_faena
from yunta.services.dashboard import dashboard as operational_dashboard
from yunta.services.idempotency import IdempotencyScope, lookup, store

router = APIRouter(prefix="/api/demo", tags=["demo"])


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _channel_mode(request: Request) -> str:
    settings = getattr(request.app.state, "settings", None)
    return str(getattr(settings, "channel_mode", "") or "simulated")


def _demo_run_id(conn: sqlite3.Connection) -> str | None:
    row = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
    return row["demo_run_id"] if row else None


def _require_assignment(conn: sqlite3.Connection, assignment_id: str, tenant_id: str) -> dict:
    assignment = cupos.get_assignment(conn, assignment_id)
    if assignment["tenant_id"] != tenant_id:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada")
    return assignment


def _idempotent(
    conn: sqlite3.Connection,
    *,
    tenant_id: str,
    actor_id: str,
    command: str,
    key: str | None,
    payload: dict,
    action,
) -> None:
    """Ejecuta una mutación una sola vez por clave. El llamador vuelve a proyectar el estado."""
    scope = IdempotencyScope(tenant_id, actor_id, command, key, "demo") if key else None
    if scope is not None and lookup(conn, scope, payload) is not None:
        return
    action()
    if scope is not None:
        store(conn, scope, payload, {"ok": True})


def _capability(report) -> dict:
    return {
        "status": report.status.value,
        "mode": report.mode,
        "reason_code": report.reason_code,
        "checked_at": report.checked_at.isoformat(),
    }


@router.get("/dashboard", operation_id="demo_dashboard")
def demo_dashboard(
    request: Request,
    date: str | None = Query(default=None),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    with read_tx(conn):
        legacy = dashboard_snapshot(conn, session.tenant_id, date, channel_mode=_channel_mode(request))
        operational = operational_dashboard(conn, session.tenant_id, clock)
    return {**legacy, "operational": {**operational, "capabilities": runtime_status(request.app.state)}}


def _worker_view(session) -> str | None:
    """Acota la proyección al propio trabajador cuando la sesión es de rol WORKER."""
    return session.actor_id if getattr(session, "role", None) == "WORKER" else None


@router.get("/faenas", operation_id="demo_list_faenas")
def demo_list_faenas(
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return list_faenas_projection(
        conn,
        session.tenant_id,
        channel_mode=_channel_mode(request),
        worker_view=_worker_view(session),
    )


@router.get("/faenas/{faena_id}", operation_id="demo_get_faena")
def demo_get_faena(
    faena_id: str,
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    row = load_faena(conn, faena_id, session.tenant_id)
    return faena_detail(
        conn,
        row,
        channel_mode=_channel_mode(request),
        worker_view=_worker_view(session),
    )


@router.get("/workers/{worker_id}/assignments", operation_id="demo_worker_assignments")
def demo_worker_assignments(
    worker_id: str,
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    if session.role == "WORKER" and session.actor_id != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La vista pertenece a otra persona")
    return worker_assignments(
        conn,
        session.tenant_id,
        worker_id,
        channel_mode=_channel_mode(request),
    )


@router.post("/assignments/{assignment_id}/accept", operation_id="demo_accept_assignment")
def demo_accept_assignment(
    assignment_id: str,
    body: AcceptRequest,
    request: Request,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    cupos.accept(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=session.actor_id,
        tenant_id=session.tenant_id,
        terms_version=body.terms_version,
        expected_version=body.expected_version,
        opt_in_waitlist=body.opt_in_waitlist,
        transport_option_id=body.transport_option_id,
        explicit_acceptance=body.explicit_acceptance,
        idempotency_key=body.idempotency_key,
        demo_run_id=_demo_run_id(conn),
    )
    return assignment_record(
        conn,
        assignment_id,
        session.tenant_id,
        channel_mode=_channel_mode(request),
    )


@router.post("/assignments/{assignment_id}/decline", operation_id="demo_decline_assignment")
def demo_decline_assignment(
    assignment_id: str,
    body: DeclineRequest,
    request: Request,
    session=Depends(require_role("WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    _require_assignment(conn, assignment_id, session.tenant_id)
    payload = {
        "assignment_id": assignment_id,
        "expected_version": body.expected_version,
        "reason": body.reason,
    }
    _idempotent(
        conn,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        command="decline",
        key=body.idempotency_key,
        payload=payload,
        action=lambda: cupos.decline(
            conn,
            clock,
            assignment_id=assignment_id,
            worker_id=session.actor_id,
            tenant_id=session.tenant_id,
            reason=body.reason,
            expected_version=body.expected_version,
        ),
    )
    return assignment_record(
        conn,
        assignment_id,
        session.tenant_id,
        channel_mode=_channel_mode(request),
    )


@router.post("/assignments/{assignment_id}/cancel", operation_id="demo_cancel_assignment")
def demo_cancel_assignment(
    assignment_id: str,
    body: CancelRequest,
    request: Request,
    session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    assignment = _require_assignment(conn, assignment_id, session.tenant_id)
    actor_role = body.actor_role or (
        "WORKER" if session.role == "WORKER" else "CONTRACTOR"
    )
    if actor_role == "WORKER":
        if session.role != "WORKER":
            raise YuntaError(ErrorCode.FORBIDDEN, "El rol de la sesión no es trabajador")
        if body.explicit_confirmation != "SI CANCELO":
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Se requiere confirmación explícita 'SI CANCELO'",
            )
        action = lambda: cupos.cancel(  # noqa: E731
            conn,
            clock,
            assignment_id=assignment_id,
            worker_id=session.actor_id,
            tenant_id=session.tenant_id,
            reason=body.reason,
            actor_role="WORKER",
            expected_version=body.expected_version,
        )
    elif actor_role == "CONTRACTOR":
        if session.role not in {"CONTRACTOR", "SYSTEM"}:
            raise YuntaError(ErrorCode.FORBIDDEN, "El rol de la sesión no es contratista")
        if not (body.reason or "").strip():
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "La cancelación del contratista requiere un motivo",
            )
        action = lambda: cupos.cancel(  # noqa: E731
            conn,
            clock,
            assignment_id=assignment_id,
            tenant_id=session.tenant_id,
            reason=body.reason,
            actor_role="CONTRACTOR",
            actor_id=session.actor_id,
            expected_version=body.expected_version,
        )
    else:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR, "actor_role debe ser CONTRACTOR o WORKER"
        )
    payload = {
        "assignment_id": assignment_id,
        "worker_id": assignment["worker_id"],
        "actor_role": actor_role,
        "reason": body.reason,
        "expected_version": body.expected_version,
    }
    _idempotent(
        conn,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        command=f"cancel:{actor_role}",
        key=body.idempotency_key,
        payload=payload,
        action=action,
    )
    return assignment_record(
        conn,
        assignment_id,
        session.tenant_id,
        channel_mode=_channel_mode(request),
    )


@router.post("/faenas/{faena_id}/recover", operation_id="demo_recover_faena")
def demo_recover_faena(
    faena_id: str,
    body: RecoverRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    session=Depends(require_role("CONTRACTOR", "SYSTEM")),
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    faena = load_faena(conn, faena_id, session.tenant_id)
    if faena["version"] != body.expected_faena_version:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "La faena cambió; recarga antes de recuperar",
            {"actual": faena["version"], "esperado": body.expected_faena_version},
        )
    payload = {
        "faena_id": faena_id,
        "expected_faena_version": body.expected_faena_version,
    }
    _idempotent(
        conn,
        tenant_id=session.tenant_id,
        actor_id=session.actor_id,
        command="recover",
        key=body.idempotency_key,
        payload=payload,
        action=lambda: recovery_svc.recover(
            conn,
            clock,
            tenant_id=session.tenant_id,
            faena_id=faena_id,
            demo_run_id=_demo_run_id(conn),
        ),
    )
    background_tasks.add_task(
        schedule_outbox_dispatch,
        request.app.state,
        clock,
        only_templates={"recovery.offered"},
        tenant_id=session.tenant_id,
    )
    return faena_detail(
        conn,
        load_faena(conn, faena_id, session.tenant_id),
        channel_mode=_channel_mode(request),
    )


@router.get("/capabilities", operation_id="demo_capabilities")
async def demo_capabilities(
    request: Request,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
):
    channel = getattr(request.app.state, "channel_adapter", None)
    voice = getattr(request.app.state, "voice_adapter", None)
    channel_report = channel.capability_report() if channel is not None else None
    voice_report = (
        getattr(request.app.state, "voice_capability_cached", None)
        or (await voice.capability_report(verify_provider=False) if voice is not None else None)
    )
    settings = request.app.state.settings
    return {
        "mode": "http",
        "provenance": "synthetic",
        "feature_flags": {
            "optimized_waves_enabled": settings.optimized_waves_enabled,
            "what_if_apply_enabled": settings.what_if_apply_enabled,
            "llm_enabled": bool(settings.llm_enabled and settings.llm_api_key),
            "background_jobs_enabled": settings.background_jobs_enabled,
            "croma_enabled": bool(settings.croma_enabled and settings.croma_api_key),
        },
        "capabilities": {
            "core_quotas": {
                "status": "LIVE_VERIFIED",
                "mode": "core-http",
                "reason_code": "CORE_HTTP_ACTIVE",
                "checked_at": _now_iso(),
            },
            "whatsapp_channel": _capability(channel_report)
            if channel_report is not None
            else {
                "status": "DISABLED",
                "mode": "no-configurado",
                "reason_code": "CHANNEL_DISABLED",
                "checked_at": _now_iso(),
            },
            "sms_fallback": {
                "status": "DISABLED",
                "mode": "no-disponible",
                "reason_code": "ADR_0003_D7",
                "checked_at": _now_iso(),
            },
            "offline_arrivals": {
                "status": "LIVE_UNVERIFIED",
                "mode": "sqlite-sync-http",
                "reason_code": "HTTP_SYNC_READY",
                "checked_at": _now_iso(),
            },
            "voice_extra": _capability(voice_report)
            if voice_report is not None
            else {
                "status": "DISABLED",
                "mode": "apagado-por-defecto",
                "reason_code": "ADR_0003_D23",
                "checked_at": _now_iso(),
            },
            "future_legal_docs": {
                "status": "NOT_IMPLEMENTED",
                "mode": "solo-rotulo-sin-validez",
                "reason_code": "OUT_OF_P0_SCOPE",
                "checked_at": _now_iso(),
            },
        },
    }
