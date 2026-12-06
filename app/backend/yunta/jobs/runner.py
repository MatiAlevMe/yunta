"""Job runner de expiración, recuperación y outbox (H3)."""

from __future__ import annotations

import sqlite3

from yunta.contracts.clock import Clock
from yunta.contracts.ports import ChannelPort
from yunta.jobs.outbox import dispatch_pending
from yunta.services.assignments import expire_due
from yunta.services.recovery import recover


def run_once(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    channel: ChannelPort | None = None,
    tenant_id: str | None = None,
) -> dict:
    expired = expire_due(conn, clock)

    query = "SELECT DISTINCT tenant_id, faena_id FROM vacancies WHERE state IN ('OPEN', 'OFFERED')"
    params: list[object] = []
    if tenant_id is not None:
        query += " AND tenant_id = ?"
        params.append(tenant_id)
    recovered: list[dict] = []
    for row in conn.execute(query, params).fetchall():
        recovered.extend(recover(conn, clock, tenant_id=row["tenant_id"], faena_id=row["faena_id"]))

    outbox = dispatch_pending(conn, clock, channel) if channel is not None else None
    return {"expired": expired, "recovered": recovered, "outbox": outbox}
