"""Trabajos autónomos en segundo plano: expiración, Smart Recovery y drenaje de outbox."""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from typing import Any

from yunta.contracts.clock import Clock, SystemClock, iso
from yunta.contracts.ports import ChannelPort
from yunta.db import connect
from yunta.jobs import outbox as outbox_job
from yunta.services import assignments, recovery

logger = logging.getLogger("yunta.jobs.worker")


def run_maintenance_cycle(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str | None = None,
    channel: ChannelPort | None = None,
) -> dict[str, Any]:
    """Ejecuta un ciclo determinista de mantenimiento sin depender de llamadas manuales."""
    expired_offers = assignments.expire_due(conn, clock, tenant_id=tenant_id)

    query = "SELECT DISTINCT tenant_id, faena_id FROM vacancies WHERE state IN ('OPEN', 'OFFERED')"
    params: list[object] = []
    if tenant_id is not None:
        query += " AND tenant_id = ?"
        params.append(tenant_id)
    query += " ORDER BY tenant_id, faena_id"

    vacancy_pairs = conn.execute(query, params).fetchall()
    recovered_vacancies: list[dict[str, Any]] = []
    for pair in vacancy_pairs:
        res = recovery.recover(
            conn,
            clock,
            tenant_id=str(pair["tenant_id"]),
            faena_id=str(pair["faena_id"]),
        )
        recovered_vacancies.extend(res)

    outbox_counts = (
        outbox_job.dispatch_pending(conn, clock, channel, tenant_id=tenant_id)
        if channel is not None
        else {"sent": 0, "failed": 0, "unknown": 0}
    )

    return {
        "expired_offers": expired_offers,
        "faenas_checked": len(vacancy_pairs),
        "recovered_vacancies": recovered_vacancies,
        "outbox": outbox_counts,
    }


async def run_maintenance_cycle_async(
    app_state: Any,
    *,
    clock: Clock | None = None,
    tenant_id: str | None = None,
) -> dict[str, Any]:
    """Ejecuta mantenimiento Core y luego drena el outbox vía ``CoreOutboxDispatcher`` fuera de transacciones."""
    active_clock = clock or SystemClock()
    settings = app_state.settings
    conn = connect(settings.database_path)
    try:
        core_summary = run_maintenance_cycle(
            conn,
            active_clock,
            tenant_id=tenant_id,
            channel=None,
        )
    finally:
        conn.close()

    dispatcher = getattr(app_state, "outbox_dispatcher", None)
    if dispatcher is not None:
        core_summary["outbox"] = await dispatcher.dispatch_pending(
            settings.database_path,
            clock=active_clock,
            include_tts_audio=settings.voice_tts_reply_enabled,
            tenant_id=tenant_id,
        )
    return core_summary


async def background_worker_loop(app_state: Any, stop_event: asyncio.Event) -> None:
    """Bucle periódico opcional (`BACKGROUND_JOBS_ENABLED=true`) con apagado limpio."""
    poll_seconds = max(5, int(app_state.settings.jobs_poll_seconds))
    logger.info("Worker autónomo iniciado (cada %ss)", poll_seconds)
    while not stop_event.is_set():
        try:
            await run_maintenance_cycle_async(app_state)
            app_state.jobs_last_success_at = iso(SystemClock().now())
        except Exception as exc:  # noqa: BLE001
            app_state.jobs_last_error_at = iso(SystemClock().now())
            logger.warning("Error no fatal en ciclo del worker autónomo (%s)", type(exc).__name__)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=poll_seconds)
        except asyncio.TimeoutError:
            continue
    logger.info("Worker autónomo detenido limpiamente")
