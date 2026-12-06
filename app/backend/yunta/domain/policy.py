"""Reglas puras de cupos, plazos y cambios materiales (ADR 0003 D1–D4, D18).

Sin acceso a red ni a proveedores. Los servicios pasan el reloj y la conexión.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta

from yunta.contracts.clock import iso

CAPACITY_STATES = ("CONFIRMADA", "ASISTIO", "NO_ASISTIO")
OFFER_TTL = timedelta(minutes=3)
CUTOFF_BEFORE_START = timedelta(minutes=30)

MATERIAL_FIELDS = frozenset(
    {"start_at", "end_at", "location_label", "declared_pay_minor", "pay_unit", "required_skills"}
)


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


def offer_expiry(
    now: datetime,
    start_at: datetime,
    ttl: timedelta = OFFER_TTL,
    cutoff: timedelta = CUTOFF_BEFORE_START,
) -> datetime | None:
    """``min(enviada + X, inicio − Y)``. ``None`` si ya no hay tiempo para ofrecer."""
    expiry = min(now + ttl, start_at - cutoff)
    return expiry if expiry > now else None


def remaining_capacity(conn: sqlite3.Connection, faena_id: str) -> int:
    capacity = conn.execute("SELECT capacity FROM faenas WHERE id = ?", (faena_id,)).fetchone()
    if capacity is None:
        return 0
    used = conn.execute(
        "SELECT COUNT(*) FROM assignments "
        "WHERE faena_id = ? AND state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
        (faena_id,),
    ).fetchone()[0]
    return int(capacity[0]) - int(used)


def has_overlapping_commitment(
    conn: sqlite3.Connection, worker_id: str, faena_id: str, exclude_assignment_id: str | None = None,
    *, departure_at: datetime | None = None,
) -> bool:
    row = conn.execute(
        """
        SELECT 1
        FROM assignments a
        JOIN faenas f1 ON f1.id = ?
        JOIN faenas f2 ON f2.id = a.faena_id
        LEFT JOIN transport_options t ON t.id = a.transport_option_id AND t.managed = 1
        WHERE a.worker_id = ?
          AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
          AND a.faena_id <> ?
          AND (? IS NULL OR a.id <> ?)
          AND COALESCE(?, f1.start_at) < f2.end_at
          AND COALESCE(t.departure_at, f2.start_at) < f1.end_at
        LIMIT 1
        """,
        (faena_id, worker_id, faena_id, exclude_assignment_id, exclude_assignment_id,
         iso(departure_at) if departure_at else None),
    ).fetchone()
    return row is not None


def material_change(old: sqlite3.Row, changes: dict[str, object]) -> bool:
    for field in MATERIAL_FIELDS:
        if field not in changes:
            continue
        if field == "required_skills":
            current = json.loads(old["required_skills"] or "[]")
            if sorted(map(str, changes[field])) != sorted(map(str, current)):
                return True
            continue
        if changes[field] != old[field]:
            return True
    return False
