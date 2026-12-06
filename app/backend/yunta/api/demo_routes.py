"""Rutas de solo lectura para la demo web (`/api/demo/*`).

Se mantienen separadas de `/api/*` para no cambiar el contrato del Core. Toda lectura exige
`X-Demo-Access`; el actor y el tenant salen de la sesión, nunca del payload.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Request

from yunta.api.demo_projections import (
    dashboard_snapshot,
    faena_detail,
    faenas as list_faenas_projection,
    worker_assignments,
)
from yunta.api.deps import get_db, require_role
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services.common import load_faena

router = APIRouter(prefix="/api/demo", tags=["demo"])


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _capability(report) -> dict:
    return {
        "status": report.status.value,
        "mode": report.mode,
        "reason_code": report.reason_code,
        "checked_at": report.checked_at.isoformat(),
    }


@router.get("/dashboard", operation_id="demo_dashboard")
def demo_dashboard(
    date: str | None = Query(default=None),
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return dashboard_snapshot(conn, session.tenant_id, date)


@router.get("/faenas", operation_id="demo_list_faenas")
def demo_list_faenas(
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    return list_faenas_projection(conn, session.tenant_id)


@router.get("/faenas/{faena_id}", operation_id="demo_get_faena")
def demo_get_faena(
    faena_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    row = load_faena(conn, faena_id, session.tenant_id)
    return faena_detail(conn, row)


@router.get("/workers/{worker_id}/assignments", operation_id="demo_worker_assignments")
def demo_worker_assignments(
    worker_id: str,
    session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER", "WORKER")),
    conn: sqlite3.Connection = Depends(get_db),
):
    if session.role == "WORKER" and session.actor_id != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "La vista pertenece a otra persona")
    return worker_assignments(conn, session.tenant_id, worker_id)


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
    return {
        "mode": "http",
        "provenance": "synthetic",
        "capabilities": {
            "core_quotas": {
                "status": "LIVE_UNVERIFIED",
                "mode": "core-http",
                "reason_code": "E2E_PENDING",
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
