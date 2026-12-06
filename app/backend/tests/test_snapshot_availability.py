"""Snapshot availability source-of-truth regressions for recurring passport rules."""

from __future__ import annotations

import json
from datetime import timedelta
from zoneinfo import ZoneInfo

from yunta.contracts.clock import iso
from yunta.db import connect
from yunta.demo.reset import reset_demo
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services.passport import add_availability_rule, delete_availability_rule
from yunta_opt.options import prepare


SECRET = "snapshot-availability-synthetic-secret"


def test_weekly_rule_renews_and_deleted_materialization_is_not_used(tmp_path, clock):
    path = tmp_path / "demo.sqlite"
    reset_demo(path, clock, demo_mode=True, force=True, access_code=SECRET)
    conn = connect(path)
    try:
        conn.execute("DELETE FROM worker_availability WHERE tenant_id = 'T01' AND worker_id = 'W03'")
        saturday = (clock.now() + timedelta(days=2)).astimezone(ZoneInfo("America/Santiago")).weekday()
        add_availability_rule(
            conn,
            clock,
            tenant_id="T01",
            worker_id="W03",
            rule_kind="WEEKLY",
            weekday=saturday,
            start_time="00:00",
            end_time="23:59",
        )
        rule_id = conn.execute(
            "SELECT id FROM worker_availability_rules WHERE worker_id = 'W03' AND rule_kind = 'WEEKLY'"
        ).fetchone()[0]
        before = build_snapshot(conn, clock, "T01", realtime_clock=True).snapshot
        shift = next(row for row in before.shifts if row.id == "A")
        worker = next(row for row in before.workers if row.id == "W03")
        assert any(window.covers(shift.window) for window in worker.availability)

        # Simulate a materialized WEEKLY row left by an older deployment. It must
        # never become availability after the declarative rule is deleted.
        event_id = "EV-STALE-WEEKLY-W03"
        conn.execute(
            "INSERT INTO operational_events "
            "(id, tenant_id, type, schema_version, aggregate_id, aggregate_version, actor_type, actor_id, "
            "occurred_at, recorded_at, correlation_id, provenance, data_minimal) "
            "VALUES (?, 'T01', 'worker.updated', 1, 'W03', 999, 'WORKER', 'W03', ?, ?, ?, 'declared', ?)",
            (
                event_id,
                iso(clock.now()),
                iso(clock.now()),
                event_id,
                json.dumps({"source": "passport_availability", "rule_id": rule_id, "rule_kind": "WEEKLY"}),
            ),
        )
        conn.execute(
            "INSERT INTO worker_availability "
            "(id, tenant_id, worker_id, start_at, end_at, state, source_event_id, confirmed_at) "
            "VALUES ('AV-STALE-WEEKLY-W03', 'T01', 'W03', ?, ?, 'AVAILABLE', ?, ?)",
            (iso(shift.window.start), iso(shift.window.end), event_id, iso(clock.now())),
        )
        conn.commit()

        delete_availability_rule(
            conn, clock, tenant_id="T01", worker_id="W03", rule_id=str(rule_id)
        )
        after = build_snapshot(conn, clock, "T01", realtime_clock=True).snapshot
        deleted_worker = next(row for row in after.workers if row.id == "W03")
        assert not deleted_worker.availability
        problem = prepare(after)
        assert any(
            option_id.startswith("OPT-W03-A-") and "WINDOW_CONFLICT" in reasons
            for option_id, reasons in problem.excluded
        )
    finally:
        conn.close()
