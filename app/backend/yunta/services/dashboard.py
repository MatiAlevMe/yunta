"""Lectura consistente del estado operacional y sus denominadores."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from yunta.contracts.clock import Clock, SystemClock, iso
from yunta.db import read_tx
from yunta.engines import confidence_adapter


def _by_faena(conn, tenant_id, query, **params):
    return {row["faena_id"]: dict(row) for row in conn.execute(query, {"tenant_id": tenant_id, **params})}


def dashboard(conn: sqlite3.Connection, tenant_id: str, clock: Clock | None = None, day: date | None = None) -> dict:
    now = (clock or SystemClock()).now()
    moment = iso(now)
    with read_tx(conn):
        tenant = conn.execute("SELECT demo_mode, timezone FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
        faenas = conn.execute(
            "SELECT * FROM faenas WHERE tenant_id = ? ORDER BY start_at, id", (tenant_id,)
        ).fetchall()
        if day is not None:
            timezone = ZoneInfo(tenant["timezone"]) if tenant else ZoneInfo("UTC")
            faenas = [row for row in faenas if _local_day(row, timezone) == day]
        assignments = _by_faena(conn, tenant_id, """
            SELECT a.faena_id,
                   SUM(a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')) AS confirmed,
                   SUM(a.state = 'CANCELADA' AND a.acceptance_receipt_id IS NOT NULL) AS cancellations,
                   SUM(a.state = 'NO_ASISTIO') AS no_shows,
                   SUM(a.state = 'ASISTIO' OR p.checkin_at IS NOT NULL) AS attended,
                   SUM(CASE WHEN p.checkout_at IS NOT NULL AND p.status != 'DISPUTED' THEN 1 ELSE 0 END) AS completed,
                   SUM(CASE WHEN p.status = 'VERIFIED_BILATERAL' THEN 1 ELSE 0 END) AS verified_bilateral,
                   SUM(CASE WHEN p.status = 'DISPUTED' THEN 1 ELSE 0 END) AS disputed
            FROM assignments a
            LEFT JOIN proof_summaries p ON p.assignment_id = a.id AND p.tenant_id = a.tenant_id
            WHERE a.tenant_id = :tenant_id GROUP BY a.faena_id
        """)
        waits = _by_faena(conn, tenant_id, """
            SELECT faena_id, COUNT(*) AS waiting FROM waitlist
            WHERE tenant_id = :tenant_id AND state = 'EN_ESPERA' GROUP BY faena_id
        """)
        offers = _by_faena(conn, tenant_id, """
            SELECT a.faena_id, SUM(o.state IN ('PREPARED', 'SENT') AND o.expires_at > :now) AS active,
                   SUM(o.state = 'ACCEPTED') AS accepted, SUM(o.state = 'DECLINED') AS rejected,
                   SUM(o.state = 'EXPIRED' OR (o.state IN ('PREPARED', 'SENT') AND o.expires_at <= :now)) AS expired
            FROM offers o JOIN assignments a ON a.id = o.assignment_id AND a.tenant_id = o.tenant_id
            WHERE o.tenant_id = :tenant_id GROUP BY a.faena_id
        """, now=moment)
        recovery = _by_faena(conn, tenant_id, """
            SELECT v.faena_id, SUM(v.state IN ('OPEN', 'OFFERED')) AS open,
                   SUM(v.state IN ('FILLED', 'UNFILLED', 'CLOSED')) AS resolved,
                   SUM(v.state = 'FILLED') AS recovered,
                   COUNT(CASE WHEN v.state = 'FILLED' AND a.confirmed_at >= v.opened_at THEN 1 END) AS timed,
                   SUM(CASE WHEN v.state = 'FILLED' AND a.confirmed_at >= v.opened_at
                       THEN (julianday(a.confirmed_at) - julianday(v.opened_at)) * 86400 END) AS total_seconds
            FROM vacancies v LEFT JOIN assignments a
                ON a.id = v.recovered_assignment_id AND a.tenant_id = v.tenant_id
            WHERE v.tenant_id = :tenant_id GROUP BY v.faena_id
        """)
        transport = _transport(conn, tenant_id, moment)
        ids = {row["id"] for row in faenas}
        alerts = confidence_adapter.dashboard_document_alerts(conn, tenant_id, ids, now)
        provenance = "synthetic" if tenant and tenant["demo_mode"] else "operational"
        items = [
            _faena(row, moment, assignments.get(row["id"], {}), waits.get(row["id"], {}),
                   offers.get(row["id"], {}), recovery.get(row["id"], {}), transport.get(row["id"], []))
            for row in faenas
        ]
        outbox = {row["effective_state"]: row["total"] for row in conn.execute(
            "SELECT CASE WHEN s.outbox_id IS NULL THEN o.state ELSE 'SUPPRESSED' END AS effective_state, "
            "COUNT(*) AS total FROM outbox o LEFT JOIN outbox_suppressions s ON o.id = s.outbox_id "
            "WHERE o.tenant_id = ? GROUP BY effective_state", (tenant_id,)
        )}
        epoch = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone() if provenance == "synthetic" else None
        event_count = conn.execute("SELECT COUNT(*) FROM operational_events WHERE tenant_id = ?", (tenant_id,)).fetchone()[0]
    current = [item for item in items if item["status"] == "PUBLISHED" and item["end_at"] > moment]
    return {
        "tenant_id": tenant_id, "as_of": moment, "provenance": provenance,
        "date": day.isoformat() if day else None, "snapshot_version": event_count + 1,
        "demo_run_id": epoch["demo_run_id"] if epoch else None,
        "summary": {
            "coverage": _coverage(sum(item["capacity"] for item in current),
                                  sum(item["confirmed"] for item in current)),
            "waiting": sum(item["waiting"] for item in items),
            "offers": _sum_counts(items, "offers", ("active", "accepted", "rejected", "expired")),
            "cancellations": sum(item["cancellations"] for item in items),
            "no_shows": sum(item["no_shows"] for item in items),
            "proof_counts": _sum_counts(items, "proof_counts", ("attended", "completed", "verified_bilateral", "disputed")),
            "recovery": _sum_recovery(items),
        },
        "faenas": items, "documentary_alerts": alerts, "outbox_by_state": outbox,
        "what_if": {"provenance": "projection", "status": "SEPARATE_SCENARIOS"},
        "economic_outcomes": {"status": "UNAVAILABLE", "reason": "NO_RECORDED_ACTUAL_COSTS_OR_REVENUE"},
    }


def _local_day(row: sqlite3.Row, fallback: ZoneInfo) -> date:
    try:
        timezone = ZoneInfo(row["timezone"])
    except (ValueError, ZoneInfoNotFoundError):
        timezone = fallback
    return datetime.fromisoformat(row["start_at"]).astimezone(timezone).date()


def _coverage(capacity: int, confirmed: int) -> dict:
    return {"requested": capacity, "confirmed": confirmed, "deficit": max(0, capacity - confirmed),
            "rate": round(confirmed / capacity, 6) if capacity else None}


def _sum_counts(items, key, names):
    return {name: sum(item[key][name] for item in items) for name in names}


def _sum_recovery(items):
    counts = _sum_counts(items, "recovery", ("open", "resolved", "recovered", "timed"))
    total_seconds = sum(item["recovery"]["total_seconds"] or 0 for item in items)
    return _recovery({**counts, "total_seconds": total_seconds})


def _recovery(row):
    result = {key: row.get(key, 0) for key in ("open", "resolved", "recovered", "timed")}
    seconds = round(row.get("total_seconds") or 0, 3) if result["timed"] else None
    return {
        **result, "total_seconds": seconds,
        "rate": round(result["recovered"] / result["resolved"], 6) if result["resolved"] else None,
        "mean_seconds": round(seconds / result["timed"], 3) if seconds is not None else None,
    }


def _transport(conn, tenant_id, moment):
    result = defaultdict(list)
    for row in conn.execute("""
        WITH occupied AS (
            SELECT transport_option_id, COUNT(*) AS total FROM assignments
            WHERE tenant_id = :tenant AND state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')
            GROUP BY transport_option_id
        ), shared AS (
            SELECT o.resource_id, o.departure_at, SUM(occupied.total) AS total
            FROM transport_options o JOIN occupied ON occupied.transport_option_id = o.id
            WHERE o.tenant_id = :tenant AND o.resource_id IS NOT NULL GROUP BY o.resource_id, o.departure_at
        )
        SELECT o.*, COALESCE(occupied.total, 0) AS occupied, r.capacity AS shared_capacity,
               COALESCE(shared.total, 0) AS shared_occupied
        FROM transport_options o LEFT JOIN occupied ON occupied.transport_option_id = o.id
        LEFT JOIN transport_resources r ON r.id = o.resource_id AND r.tenant_id = o.tenant_id
        LEFT JOIN shared ON shared.resource_id = o.resource_id AND shared.departure_at = o.departure_at
        WHERE o.tenant_id = :tenant AND o.active = 1 ORDER BY o.faena_id, o.departure_at, o.id
    """, {"tenant": tenant_id}):
        seats_left = row["seats"] - row["occupied"]
        if row["shared_capacity"] is not None:
            seats_left = min(seats_left, row["shared_capacity"] - row["shared_occupied"])
        if row["departure_at"] <= moment:
            seats_left = 0
        result[row["faena_id"]].append({
            **{key: row[key] for key in ("id", "mode", "pickup_zone", "departure_at", "resource_id", "seats")},
            "seats_occupied": row["occupied"], "seats_available": max(0, seats_left),
            "requires_self_transport": row["mode"] == "SELF",
        })
    return result


def _faena(row, moment, assignment, wait, offers, vacancies, transport):
    coverage = _coverage(row["capacity"], assignment.get("confirmed", 0))
    offer_counts = {key: offers.get(key, 0) for key in ("active", "accepted", "rejected", "expired")}
    recovery = _recovery(vacancies)
    economics = {"status": "UNAVAILABLE", "reason": "PAY_UNIT_REQUIRES_ADDITIONAL_INPUT"}
    if row["pay_unit"] == "JORNADA":
        economics = {"status": "DECLARED", "currency": row["currency"],
                     "pay_per_journey_minor": row["declared_pay_minor"],
                     "requested_pay_budget_minor": row["declared_pay_minor"] * row["capacity"]}
    return {
        "faena_id": row["id"], **{key: row[key] for key in ("title", "status", "capacity", "start_at", "end_at")},
        "confirmed": coverage["confirmed"], "remaining": coverage["deficit"], "coverage": coverage,
        "available": coverage["deficit"] if row["status"] == "PUBLISHED" and row["start_at"] > moment else 0,
        "waiting": wait.get("waiting", 0), "offers_active": offer_counts["active"], "offers": offer_counts,
        "vacancies_open": recovery["open"], "recovery": recovery, "transport_constraints": transport,
        "transport_status": "CONFIGURED" if transport else "UNAVAILABLE",
        "cancellations": assignment.get("cancellations", 0), "no_shows": assignment.get("no_shows", 0),
        "proof_counts": {key: assignment.get(key, 0) for key in ("attended", "completed", "verified_bilateral", "disputed")},
        "economic_indicators": economics,
    }
