"""Despacho de outbox y callbacks (C10/C11).

El envío ocurre fuera de la transacción. Un resultado ambiguo queda ``UNKNOWN`` y no se
reintenta a ciegas; un callback de entrega no confirma una asignación.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import DeliveryState
from yunta.contracts.ports import ChannelPort, SendResult
from yunta.db import write_tx
from yunta.services.common import new_id

_RETRY = timedelta(minutes=1)


def dispatch_pending(
    conn: sqlite3.Connection, clock: Clock, channel: ChannelPort, limit: int = 50
) -> dict[str, int]:
    now = clock.now()
    rows = conn.execute(
        "SELECT * FROM outbox WHERE state = 'PENDING' "
        "OR (state = 'FAILED' AND (next_retry_at IS NULL OR next_retry_at <= ?)) "
        "ORDER BY created_at, id LIMIT ?",
        (iso(now), limit),
    ).fetchall()

    counts = {"sent": 0, "failed": 0, "unknown": 0}
    for row in rows:
        payload = json.loads(row["payload_minimal"] or "{}")
        try:
            result = channel.send(row["recipient_ref"], row["template_code"], payload)
        except Exception as exc:  # el fallo del proveedor no crea confirmación
            result = SendResult(DeliveryState.FAILED, error=type(exc).__name__)

        state = _outbox_state(result.state)
        next_retry = iso(now + _RETRY) if state == "FAILED" else None
        with write_tx(conn):
            conn.execute(
                "UPDATE outbox SET state = ?, attempts = attempts + 1, provider_message_id = ?, "
                "next_retry_at = ? WHERE id = ?",
                (state, result.provider_message_id, next_retry, row["id"]),
            )
        if state == "SENT":
            counts["sent"] += 1
        elif state == "FAILED":
            counts["failed"] += 1
        else:
            counts["unknown"] += 1
    return counts


def _outbox_state(state: DeliveryState) -> str:
    if state in {DeliveryState.DELIVERED, DeliveryState.READ, DeliveryState.SENT}:
        return "SENT"
    if state is DeliveryState.FAILED:
        return "FAILED"
    return "UNKNOWN"


def handle_callback(
    conn: sqlite3.Connection,
    *,
    provider: str,
    provider_event_id: str,
    tenant_id: str | None,
    payload_hash: str,
    received_at,
) -> dict:
    """Registra el callback una sola vez. No cambia el estado de la asignación."""
    existing = conn.execute(
        "SELECT id FROM provider_inbox WHERE provider = ? AND provider_event_id = ?",
        (provider, provider_event_id),
    ).fetchone()
    if existing is not None:
        return {"id": existing["id"], "duplicate": True}
    identifier = new_id("IN-")
    with write_tx(conn):
        conn.execute(
            "INSERT INTO provider_inbox (id, provider, provider_event_id, tenant_id, received_at, payload_hash) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (identifier, provider, provider_event_id, tenant_id, iso(received_at), payload_hash),
        )
    return {"id": identifier, "duplicate": False}
