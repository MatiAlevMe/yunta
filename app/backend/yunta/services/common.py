"""Utilidades compartidas de servicios: eventos, outbox y carga de agregados."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType, Provenance
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType


def new_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex}"


def dump(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, default=str)


def load_list(value: str | None) -> list[str]:
    if not value:
        return []
    parsed = json.loads(value)
    return [str(item) for item in parsed]


def emit(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    event_type: EventType,
    aggregate_id: str,
    aggregate_version: int,
    actor_type: ActorType,
    actor_id: str,
    data: dict[str, Any] | None = None,
    provenance: Provenance = Provenance.SYNTHETIC,
    demo_run_id: str | None = None,
    correlation_id: str | None = None,
    recipient_ref: str | None = None,
    template_code: str | None = None,
) -> str:
    now = clock.now()
    event_id = new_id()
    conn.execute(
        "INSERT INTO operational_events (id, tenant_id, type, schema_version, aggregate_id, "
        "aggregate_version, actor_type, actor_id, occurred_at, recorded_at, correlation_id, causation_id, "
        "provenance, demo_run_id, data_minimal) "
        "VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)",
        (
            event_id,
            tenant_id,
            event_type.value,
            aggregate_id,
            aggregate_version,
            actor_type.value,
            actor_id,
            iso(now),
            iso(now),
            correlation_id or aggregate_id,
            provenance.value,
            demo_run_id,
            dump(data or {}),
        ),
    )
    if recipient_ref is not None:
        conn.execute(
            "INSERT INTO outbox (id, tenant_id, event_id, recipient_ref, template_code, payload_minimal, "
            "dedupe_key, state, attempts, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', 0, ?)",
            (
                new_id(),
                tenant_id,
                event_id,
                recipient_ref,
                template_code or event_type.value,
                dump(data or {}),
                new_id(),
                iso(now),
            ),
        )
    return event_id


def require_tenant(conn: sqlite3.Connection, tenant_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Tenant no encontrado", {"tenant_id": tenant_id})
    return row


def load_faena(conn: sqlite3.Connection, faena_id: str, tenant_id: str | None = None) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM faenas WHERE id = ?", (faena_id,)).fetchone()
    if row is None or (tenant_id is not None and row["tenant_id"] != tenant_id):
        raise YuntaError(ErrorCode.NOT_FOUND, "Faena no encontrada", {"faena_id": faena_id})
    return row


def load_worker(conn: sqlite3.Connection, worker_id: str, tenant_id: str | None = None) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    if row is None or (tenant_id is not None and row["tenant_id"] != tenant_id):
        raise YuntaError(ErrorCode.NOT_FOUND, "Trabajador no encontrado", {"worker_id": worker_id})
    return row


def load_assignment(conn: sqlite3.Connection, assignment_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM assignments WHERE id = ?", (assignment_id,)).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Asignación no encontrada", {"assignment_id": assignment_id})
    return row


def now(clock: Clock) -> datetime:
    return clock.now()
