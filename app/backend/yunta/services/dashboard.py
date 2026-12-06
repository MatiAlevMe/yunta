"""Proyección del panel operacional: se calcula desde el estado persistido, no desde totales paralelos."""

from __future__ import annotations

import sqlite3


def dashboard(conn: sqlite3.Connection, tenant_id: str) -> dict:
    faenas = conn.execute(
        "SELECT id, title, status, capacity, start_at, end_at FROM faenas WHERE tenant_id = ? "
        "ORDER BY start_at, id",
        (tenant_id,),
    ).fetchall()

    items = []
    for faena in faenas:
        confirmed = conn.execute(
            "SELECT COUNT(*) FROM assignments WHERE faena_id = ? AND state IN "
            "('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
            (faena["id"],),
        ).fetchone()[0]
        waiting = conn.execute(
            "SELECT COUNT(*) FROM waitlist WHERE faena_id = ? AND state = 'EN_ESPERA'", (faena["id"],)
        ).fetchone()[0]
        offers = conn.execute(
            "SELECT COUNT(*) FROM offers o JOIN assignments a ON a.id = o.assignment_id "
            "WHERE a.faena_id = ? AND o.state IN ('PREPARED', 'SENT')",
            (faena["id"],),
        ).fetchone()[0]
        vacancies = conn.execute(
            "SELECT COUNT(*) FROM vacancies WHERE faena_id = ? AND state IN ('OPEN', 'OFFERED')",
            (faena["id"],),
        ).fetchone()[0]
        items.append(
            {
                "faena_id": faena["id"],
                "title": faena["title"],
                "status": faena["status"],
                "capacity": faena["capacity"],
                "confirmed": confirmed,
                "remaining": max(0, faena["capacity"] - confirmed),
                "waiting": waiting,
                "offers_active": offers,
                "vacancies_open": vacancies,
                "start_at": faena["start_at"],
                "end_at": faena["end_at"],
            }
        )
    return {"tenant_id": tenant_id, "faenas": items}
