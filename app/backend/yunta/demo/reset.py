"""Reinicio protegido de la demo (D13, C15).

Nunca hay ruta HTTP. Solo opera con ``DEMO_MODE`` activo, una base llamada
``demo.sqlite`` y confirmación explícita. Conserva el esquema aplicado y reemplaza los
datos por los fixtures sintéticos con una época nueva.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from yunta.contracts.clock import Clock
from yunta.db import connect, write_tx
from yunta.demo.fixtures import demo_epoch, logical_state_hash, seed_demo
from yunta.persistence.migrator import apply_migrations

_DELETE_ORDER = (
    "evaluation_audit",
    "llm_traces",
    "passport_shares",
    "worker_availability_rules",
    "worker_competencies",
    "worker_passport_profiles",
    "scenario_applications",
    "enrichment_plans",
    "match_queries",
    "interview_sessions",
    "scenarios",
    "proof_metrics_snapshots",
    "offline_sync_events",
    "proof_challenge_audit",
    "proof_codes",
    "evidence_alerts",
    "evaluations",
    "proof_events",
    "proof_summaries",
    "evidence_records",
    "outbox",
    "provider_inbox",
    "processed_events",
    "idempotency_keys",
    "operational_events",
    "arrivals",
    "recovery_attempts",
    "vacancies",
    "waitlist",
    "acceptance_receipts",
    "offers",
    "assignments",
    "transport_options",
    "transport_resources",
    "faena_terms",
    "faenas",
    "worker_channels",
    "worker_availability",
    "sessions",
    "users",
    "workers",
    "demo_meta",
    "tenants",
)


class ResetRefused(Exception):
    """El reinicio no cumple las condiciones de seguridad de la demo."""


def reset_demo(
    path: Path,
    clock: Clock,
    *,
    demo_mode: bool,
    force: bool = False,
    run_id: str | None = None,
    access_code: str | None = None,
    passwords: dict[str, str] | None = None,
) -> dict:
    if not demo_mode:
        raise ResetRefused("DEMO_MODE debe estar activo")
    if not force:
        raise ResetRefused("El reinicio exige confirmación explícita")
    if path.name != "demo.sqlite":
        raise ResetRefused("Solo se reinicia una base llamada demo.sqlite")

    conn = connect(path)
    try:
        apply_migrations(conn)
        with write_tx(conn):
            for table in _DELETE_ORDER:
                conn.execute(f"DELETE FROM {table}")
        seeded = seed_demo(
            conn,
            clock,
            run_id=run_id,
            access_code=access_code,
            passwords=passwords,
        )
        seeded["hash"] = logical_state_hash(conn)
        seeded["epoch"] = demo_epoch(conn)
        return seeded
    finally:
        conn.close()


def inspect_demo(conn: sqlite3.Connection) -> dict:
    def count(table: str) -> int:
        return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

    return {
        "epoch": demo_epoch(conn),
        "hash": logical_state_hash(conn),
        "counts": {
            "tenants": count("tenants"),
            "users": count("users"),
            "workers": count("workers"),
            "faenas": count("faenas"),
            "assignments": count("assignments"),
            "offers": count("offers"),
            "receipts": count("acceptance_receipts"),
            "waitlist": count("waitlist"),
            "vacancies": count("vacancies"),
            "arrivals": count("arrivals"),
            "outbox": count("outbox"),
            "events": count("operational_events"),
        },
    }
