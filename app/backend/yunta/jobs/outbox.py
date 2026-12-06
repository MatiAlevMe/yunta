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
from yunta.domain import policy
from yunta.services.common import new_id

_RETRY = timedelta(minutes=1)


def offer_suppression_reason(
    conn: sqlite3.Connection,
    outbox_row: sqlite3.Row,
    *,
    now,
) -> str | None:
    """Return why an offer message is no longer authorized or current."""
    if str(outbox_row["template_code"]) not in {"assignment.offered", "recovery.offered"}:
        return None
    event = conn.execute(
        "SELECT aggregate_id, data_minimal FROM operational_events "
        "WHERE id = ? AND tenant_id = ?",
        (outbox_row["event_id"], outbox_row["tenant_id"]),
    ).fetchone()
    if event is None:
        return "ASSIGNMENT_NOT_FOUND"
    try:
        event_data = json.loads(str(event["data_minimal"] or "{}"))
    except (TypeError, ValueError):
        event_data = {}
    assignment_id = str(event_data.get("assignment_id") or event["aggregate_id"])
    assignment = conn.execute(
        "SELECT a.id, a.tenant_id, a.worker_id, a.faena_id, a.state, "
        "f.status AS faena_status, f.terms_version, w.opt_in, w.active AS worker_active "
        "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
        "JOIN workers w ON w.id = a.worker_id "
        "WHERE a.id = ?",
        (assignment_id,),
    ).fetchone()
    if assignment is None:
        return "ASSIGNMENT_NOT_FOUND"
    if (
        str(assignment["tenant_id"]) != str(outbox_row["tenant_id"])
        or str(assignment["worker_id"]) != str(outbox_row["recipient_ref"])
    ):
        return "TENANT_MISMATCH"
    if str(assignment["state"]) != "OFERTA_ENVIADA" or not bool(assignment["worker_active"]):
        return "ASSIGNMENT_NOT_ACTIVE"
    if str(assignment["faena_status"]) != "PUBLISHED":
        return "FAENA_NOT_PUBLISHED"
    offer = conn.execute(
        "SELECT id, vacancy_id, terms_version, expires_at FROM offers WHERE assignment_id = ? "
        "AND state IN ('PREPARED', 'SENT') ORDER BY prepared_at DESC, id DESC LIMIT 1",
        (assignment_id,),
    ).fetchone()
    if offer is None:
        return "OFFER_NOT_ACTIVE"
    event_offer_id = event_data.get("offer_id")
    if event_offer_id is not None:
        if event_offer_id != offer["id"]:
            return "OFFER_NOT_ACTIVE"
    else:
        # Los eventos históricos identificaban la oferta por su vencimiento y su tipo.
        if event_data.get("expires_at") != offer["expires_at"]:
            return "OFFER_NOT_ACTIVE"
        if outbox_row["template_code"] == "recovery.offered":
            if event["aggregate_id"] != offer["vacancy_id"]:
                return "OFFER_NOT_ACTIVE"
        elif offer["vacancy_id"] is not None:
            return "OFFER_NOT_ACTIVE"
    if policy.parse(str(offer["expires_at"])) <= now:
        return "OFFER_EXPIRED"
    if int(offer["terms_version"]) != int(assignment["terms_version"]):
        return "TERMS_CHANGED"
    if not bool(assignment["opt_in"]):
        waitlist = conn.execute(
            "SELECT 1 FROM waitlist WHERE tenant_id = ? AND worker_id = ? AND faena_id = ? "
            "AND state IN ('EN_ESPERA', 'OFRECIDA') LIMIT 1",
            (assignment["tenant_id"], assignment["worker_id"], assignment["faena_id"]),
        ).fetchone()
        if waitlist is None:
            return "CONTACT_NOT_ALLOWED"
    return None


def suppress_outbox(
    conn: sqlite3.Connection,
    clock: Clock,
    outbox_row: sqlite3.Row,
    *,
    reason: str,
) -> None:
    with write_tx(conn, allow_nested=True):
        conn.execute(
            "INSERT INTO outbox_suppressions (outbox_id, tenant_id, reason, recorded_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT (outbox_id) DO NOTHING",
            (outbox_row["id"], outbox_row["tenant_id"], reason, iso(clock.now())),
        )


def pending(conn, now, *, limit: int, tenant_id: str | None = None, templates=None):
    filters = ["(state = 'PENDING' OR (state = 'FAILED' AND next_retry_at <= ?))",
               "NOT EXISTS (SELECT 1 FROM outbox_suppressions s WHERE s.outbox_id = outbox.id)"]
    params = [iso(now)]
    if tenant_id is not None:
        filters.append("tenant_id = ?")
        params.append(tenant_id)
    if templates:
        filters.append("template_code IN (" + ", ".join("?" for _ in templates) + ")")
        params.extend(sorted(templates))
    return conn.execute(
        "SELECT * FROM outbox WHERE " + " AND ".join(filters) + " ORDER BY created_at, id LIMIT ?",
        (*params, limit),
    ).fetchall()


def claim_send(conn, clock: Clock, outbox_id: str) -> bool:
    """Reserva un envío antes de salir a la red. Una interrupción queda ambigua."""
    now = clock.now()
    with write_tx(conn):
        row = conn.execute(
            "SELECT * FROM outbox WHERE id = ? AND (state = 'PENDING' "
            "OR (state = 'FAILED' AND next_retry_at <= ?)) AND NOT EXISTS "
            "(SELECT 1 FROM outbox_suppressions s WHERE s.outbox_id = outbox.id)",
            (outbox_id, iso(now)),
        ).fetchone()
        if row is None:
            return False
        reason = offer_suppression_reason(conn, row, now=now)
        if reason is not None:
            suppress_outbox(conn, clock, row, reason=reason)
            return False
        conn.execute(
            "UPDATE outbox SET state = 'UNKNOWN', attempts = attempts + 1, next_retry_at = NULL WHERE id = ?",
            (outbox_id,),
        )
        return True


def dispatch_pending(
    conn: sqlite3.Connection, clock: Clock, channel: ChannelPort, limit: int = 50, *, tenant_id: str | None = None
) -> dict[str, int]:
    now = clock.now()
    rows = pending(conn, now, limit=limit, tenant_id=tenant_id)

    counts = {"sent": 0, "failed": 0, "unknown": 0}
    for row in rows:
        payload = json.loads(row["payload_minimal"] or "{}")
        if not claim_send(conn, clock, row["id"]):
            continue
        try:
            result = channel.send(row["recipient_ref"], row["template_code"], payload)
        except Exception as exc:  # el fallo del proveedor no crea confirmación
            result = SendResult(DeliveryState.UNKNOWN, error=type(exc).__name__)

        state = _outbox_state(result.state)
        next_retry = iso(now + _RETRY) if state == "FAILED" else None
        with write_tx(conn):
            conn.execute(
                "UPDATE outbox SET state = ?, provider_message_id = ?, "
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
