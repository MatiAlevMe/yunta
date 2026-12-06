"""Construcción consistente de ``Snapshot`` y ``Vacancy`` desde SQLite para los motores."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo

from yunta.contracts.clock import Clock
from yunta.domain import policy
from yunta.engines import ensure_optimization_on_path
from yunta.services.transport import declares_self

ensure_optimization_on_path()

from yunta_opt.contracts import (  # noqa: E402
    Candidate,
    Commitment,
    Resource,
    Shift,
    Snapshot,
    Window,
    Worker,
)
from yunta_opt.recovery import RecoveryAttempt, Vacancy  # noqa: E402


def _utc_dt(raw: str) -> datetime:
    dt = policy.parse(raw)
    return dt.astimezone(timezone.utc)


def _load_json_list(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return ()
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return tuple(str(item) for item in parsed)
    except ValueError:
        pass
    return ()


def subtract_unavailability(windows: list[Window], blocks: list[Window]) -> tuple[Window, ...]:
    """Recorta bloqueos explícitos de las ventanas positivas declaradas."""
    result = list(windows)
    for blk in blocks:
        next_res: list[Window] = []
        for win in result:
            if blk.end <= win.start or blk.start >= win.end:
                next_res.append(win)
                continue
            if blk.start > win.start:
                next_res.append(Window(win.start, blk.start))
            if blk.end < win.end:
                next_res.append(Window(blk.end, win.end))
        result = next_res
    return tuple(result)


@dataclass(frozen=True)
class BuiltSnapshot:
    snapshot: Snapshot
    first_yes: dict[str, datetime]
    tie_break_ids: dict[str, str]
    faena_ids: tuple[str, ...]
    candidate_meta: dict[str, dict[str, str]]


def _latest_db_timestamp(conn: sqlite3.Connection, tenant_id: str, fallback: datetime) -> datetime:
    queries = (
        ("SELECT MAX(updated_at) FROM faenas WHERE tenant_id = ?", (tenant_id,)),
        ("SELECT MAX(updated_at) FROM workers WHERE tenant_id = ?", (tenant_id,)),
        ("SELECT MAX(updated_at) FROM assignments WHERE tenant_id = ?", (tenant_id,)),
        ("SELECT MAX(prepared_at) FROM offers WHERE tenant_id = ?", (tenant_id,)),
        ("SELECT MAX(opened_at) FROM vacancies WHERE tenant_id = ?", (tenant_id,)),
        ("SELECT MAX(first_yes_received_at) FROM waitlist WHERE tenant_id = ?", (tenant_id,)),
    )
    latest: datetime | None = None
    for sql, params in queries:
        val = conn.execute(sql, params).fetchone()[0]
        if val:
            dt = _utc_dt(str(val))
            if latest is None or dt > latest:
                latest = dt
    if latest is not None:
        return latest
    return fallback.replace(second=0, microsecond=0)


def build_snapshot(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    horizon_hours: int = 168,
    faena_ids_filter: set[str] | None = None,
    realtime_clock: bool = False,
) -> BuiltSnapshot:
    """Lee estado consistente de SQLite y construye el ``Snapshot`` inmutable de YOE."""
    wall_now = clock.now().astimezone(timezone.utc)
    now = wall_now if realtime_clock else _latest_db_timestamp(conn, tenant_id, wall_now)
    faena_rows = conn.execute(
        "SELECT * FROM faenas WHERE tenant_id = ? AND status = 'PUBLISHED' ORDER BY start_at, id",
        (tenant_id,),
    ).fetchall()
    if faena_ids_filter is not None:
        faena_rows = [row for row in faena_rows if str(row["id"]) in faena_ids_filter]

    worker_rows = conn.execute(
        "SELECT * FROM workers WHERE tenant_id = ? AND active = 1 ORDER BY id",
        (tenant_id,),
    ).fetchall()

    availability_rows = conn.execute(
        "SELECT worker_id, start_at, end_at, state FROM worker_availability "
        "WHERE tenant_id = ? AND NOT EXISTS ("
        "SELECT 1 FROM operational_events e WHERE e.id = worker_availability.source_event_id "
        "AND json_extract(e.data_minimal, '$.source') = 'passport_availability'"
        ") ORDER BY worker_id, start_at",
        (tenant_id,),
    ).fetchall()
    avail_by_worker: dict[str, list[Window]] = {}
    unavail_by_worker: dict[str, list[Window]] = {}
    for row in availability_rows:
        wid = str(row["worker_id"])
        s = _utc_dt(str(row["start_at"]))
        e = _utc_dt(str(row["end_at"]))
        if e <= s:
            continue
        if str(row["state"]) == "AVAILABLE":
            avail_by_worker.setdefault(wid, []).append(Window(s, e))
        elif str(row["state"]) == "UNAVAILABLE":
            unavail_by_worker.setdefault(wid, []).append(Window(s, e))

    exact_rows = conn.execute(
        "SELECT worker_id, start_at, end_at FROM worker_availability_rules "
        "WHERE tenant_id = ? AND rule_kind = 'EXACT' AND active = 1 AND is_hard_constraint = 1 "
        "AND start_at IS NOT NULL AND end_at IS NOT NULL",
        (tenant_id,),
    ).fetchall()
    for row in exact_rows:
        wid = str(row["worker_id"])
        start = _utc_dt(str(row["start_at"]))
        end = _utc_dt(str(row["end_at"]))
        if end > start:
            avail_by_worker.setdefault(wid, []).append(Window(start, end))

    exc_rows = conn.execute(
        "SELECT worker_id, start_at, end_at FROM worker_availability_rules "
        "WHERE tenant_id = ? AND rule_kind = 'EXCEPTION_UNAVAILABLE' AND is_hard_constraint = 1 "
        "AND active = 1 AND start_at IS NOT NULL AND end_at IS NOT NULL",
        (tenant_id,),
    ).fetchall()
    for erow in exc_rows:
        wid = str(erow["worker_id"])
        s = _utc_dt(str(erow["start_at"]))
        e = _utc_dt(str(erow["end_at"]))
        if e > s:
            unavail_by_worker.setdefault(wid, []).append(Window(s, e))

    comp_rows = conn.execute(
        "SELECT worker_id, activity_code, backing_status FROM worker_competencies "
        "WHERE tenant_id = ? AND backing_status IN ('DECLARED', 'OPERATIONAL_BACKED', 'DOCUMENT_BACKED')",
        (tenant_id,),
    ).fetchall()
    extra_skills_by_worker: dict[str, list[str]] = {}
    for crow in comp_rows:
        extra_skills_by_worker.setdefault(str(crow["worker_id"]), []).append(str(crow["activity_code"]))

    pref_rows = conn.execute(
        "SELECT worker_id, continuity_opt_in, preferred_zones_json, max_travel_minutes, "
        "min_pay_minor, min_pay_unit, preferred_pickup_zones_json FROM worker_passport_profiles WHERE tenant_id = ?",
        (tenant_id,),
    ).fetchall()
    continuity_by_worker = {str(r["worker_id"]): bool(r["continuity_opt_in"]) for r in pref_rows}
    pref_by_worker = {str(r["worker_id"]): r for r in pref_rows}

    resource_rows = conn.execute(
        "SELECT id, capacity FROM transport_resources WHERE tenant_id = ? ORDER BY id",
        (tenant_id,),
    ).fetchall()
    resource_capacity = {str(r["id"]): int(r["capacity"]) for r in resource_rows}

    transport_rows = conn.execute(
        "SELECT id, faena_id, mode, pickup_zone, departure_at, seats, resource_id, active, managed "
        "FROM transport_options WHERE tenant_id = ? ORDER BY faena_id, id",
        (tenant_id,),
    ).fetchall()
    transport_by_faena: dict[str, list[sqlite3.Row]] = {}
    transport_by_id: dict[str, sqlite3.Row] = {}
    managed_faenas = set()
    for row in transport_rows:
        if row["managed"]:
            managed_faenas.add(str(row["faena_id"]))
        if row["active"]:
            transport_by_faena.setdefault(str(row["faena_id"]), []).append(row)
        transport_by_id[str(row["id"])] = row

    # Modela en paralelo los asientos de la opción y el recurso compartido.
    resource_capacities: dict[str, int] = dict(resource_capacity)
    resource_key_by_option: dict[str, tuple[str, ...]] = {}
    for row in transport_rows:
        option_id = str(row["id"])
        option_key = f"OPTION:{option_id}"
        resource_capacities[option_key] = int(row["seats"])
        keys = [option_key]
        if row["resource_id"]:
            resource_id = str(row["resource_id"])
            keys.append(resource_id)
        resource_key_by_option[option_id] = tuple(keys)
    resources = tuple(Resource(key, capacity) for key, capacity in sorted(resource_capacities.items()))

    commitment_rows = conn.execute(
        "SELECT a.id, a.worker_id, a.faena_id, a.transport_option_id, f.start_at, f.end_at "
        "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
        "WHERE a.tenant_id = ? AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO') "
        "ORDER BY f.start_at, a.id",
        (tenant_id,),
    ).fetchall()

    waitlist_rows = conn.execute(
        "SELECT worker_id, faena_id, first_yes_received_at, tie_break_id, state "
        "FROM waitlist WHERE tenant_id = ? AND state = 'EN_ESPERA' "
        "ORDER BY first_yes_received_at IS NULL, first_yes_received_at, tie_break_id",
        (tenant_id,),
    ).fetchall()

    first_yes: dict[str, datetime] = {}
    tie_break_ids: dict[str, str] = {}
    wait_minutes_by_worker: dict[str, int] = {}
    for wrow in waitlist_rows:
        wid = str(wrow["worker_id"])
        tie_break_ids[wid] = str(wrow["tie_break_id"])
        if wrow["first_yes_received_at"]:
            ts = _utc_dt(str(wrow["first_yes_received_at"]))
            if wid not in first_yes or ts < first_yes[wid]:
                first_yes[wid] = ts
            if ts <= now:
                wait_minutes_by_worker[wid] = max(
                    wait_minutes_by_worker.get(wid, 0),
                    int((now - ts).total_seconds() // 60),
                )

    horizon_start = now - timedelta(hours=1)
    horizon_end = now + timedelta(hours=horizon_hours)
    for row in faena_rows:
        fs = _utc_dt(str(row["start_at"]))
        fe = _utc_dt(str(row["end_at"]))
        if fs < horizon_start:
            horizon_start = fs
        if fe > horizon_end:
            horizon_end = fe
    for crow in commitment_rows:
        cs = _utc_dt(str(crow["start_at"]))
        ce = _utc_dt(str(crow["end_at"]))
        if cs < horizon_start:
            horizon_start = cs
        if ce > horizon_end:
            horizon_end = ce
    if horizon_end <= horizon_start:
        horizon_end = horizon_start + timedelta(hours=24)
    horizon = Window(horizon_start, horizon_end)

    # Las reglas WEEKLY son declarativas: se renuevan al construir cada snapshot
    # y no dependen de ventanas materializadas antiguas.
    weekly_rows = conn.execute(
        "SELECT worker_id, weekday, start_time, end_time FROM worker_availability_rules "
        "WHERE tenant_id = ? AND rule_kind = 'WEEKLY' AND active = 1 AND weekday IS NOT NULL "
        "AND start_time IS NOT NULL AND end_time IS NOT NULL",
        (tenant_id,),
    ).fetchall()
    tenant_zone_row = conn.execute("SELECT timezone FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
    if tenant_zone_row is None:
        raise ValueError("snapshot tenant does not exist")
    tz = ZoneInfo(str(tenant_zone_row["timezone"]))
    for rule in weekly_rows:
        try:
            sh, sm = (int(part) for part in str(rule["start_time"]).split(":", 1))
            eh, em = (int(part) for part in str(rule["end_time"]).split(":", 1))
            weekday = int(rule["weekday"])
        except (TypeError, ValueError):
            continue
        day = horizon_start.astimezone(tz).date()
        last_day = horizon_end.astimezone(tz).date()
        while day <= last_day:
            if day.weekday() == weekday:
                start = datetime.combine(day, time(sh, sm), tzinfo=tz).astimezone(timezone.utc)
                end = datetime.combine(day, time(eh, em), tzinfo=tz).astimezone(timezone.utc)
                if end > start and end > horizon_start and start < horizon_end:
                    wid = str(rule["worker_id"])
                    avail_by_worker.setdefault(wid, []).append(Window(max(start, horizon_start), min(end, horizon_end)))
            day += timedelta(days=1)

    shifts: list[Shift] = []
    shift_windows: dict[str, Window] = {}
    for row in faena_rows:
        fid = str(row["id"])
        start_dt = _utc_dt(str(row["start_at"]))
        end_dt = _utc_dt(str(row["end_at"]))
        if end_dt <= start_dt:
            continue
        cutoff_dt = start_dt - policy.CUTOFF_BEFORE_START
        if cutoff_dt > start_dt:
            cutoff_dt = start_dt
        win = Window(start_dt, end_dt)
        shift_windows[fid] = win
        shifts.append(
            Shift(
                id=fid,
                window=win,
                capacity=int(row["capacity"]),
                cutoff=cutoff_dt,
                skills=_load_json_list(row["required_skills"]),
                published=True,
            )
        )

    workers: list[Worker] = []
    for wrow in worker_rows:
        wid = str(wrow["id"])
        declared_avail = list(avail_by_worker.get(wid) or [])
        blocks = unavail_by_worker.get(wid) or []
        # La disponibilidad del snapshot proviene de reglas declaradas. La lista de espera
        # autoriza contacto solo para su faena y se aplica en el read model de F07.
        availability = subtract_unavailability(declared_avail, blocks) if declared_avail else ()
        merged_skills = tuple(
            dict.fromkeys([*_load_json_list(wrow["skills_declared"]), *extra_skills_by_worker.get(wid, [])])
        )
        workers.append(
            Worker(
                id=wid,
                availability=availability,
                skills=merged_skills,
                allows_contact=bool(wrow["opt_in"]),
                wait_minutes=wait_minutes_by_worker.get(wid, 0),
            )
        )

    commitments: list[Commitment] = []
    for crow in commitment_rows:
        cs = _utc_dt(str(crow["start_at"]))
        ce = _utc_dt(str(crow["end_at"]))
        if ce <= cs:
            continue
        res_pairs: tuple[tuple[str, int], ...] = ()
        t_opt_id = crow["transport_option_id"]
        if t_opt_id and str(t_opt_id) in transport_by_id:
            res_pairs = tuple((key, 1) for key in resource_key_by_option.get(str(t_opt_id), ()))
            selected = transport_by_id[str(t_opt_id)]
            if selected["managed"]:
                cs = min(cs, _utc_dt(selected["departure_at"]))
        commitments.append(
            Commitment(
                id=str(crow["id"]),
                worker_id=str(crow["worker_id"]),
                shift_id=str(crow["faena_id"]),
                occupancy=Window(cs, ce),
                resources=res_pairs,
            )
        )

    candidates: list[Candidate] = []
    candidate_meta: dict[str, dict[str, str]] = {}
    for frow in faena_rows:
        fid = str(frow["id"])
        if fid not in shift_windows:
            continue
        fwin = shift_windows[fid]
        t_options = transport_by_faena.get(fid, [])
        for wrow in worker_rows:
            wid = str(wrow["id"])
            prefs = pref_by_worker.get(wid)
            min_pay = int(prefs["min_pay_minor"]) if prefs and prefs["min_pay_minor"] is not None else None
            pay_unit = str(prefs["min_pay_unit"] or "") if prefs else ""
            actual_pay = int(frow["declared_pay_minor"])
            actual_unit = str(frow["pay_unit"])
            duration_seconds = int((_utc_dt(str(frow["end_at"])) - _utc_dt(str(frow["start_at"]))).total_seconds())
            if min_pay is None:
                hard_pay_ok = True
            elif pay_unit == actual_unit:
                hard_pay_ok = actual_pay >= min_pay
            elif actual_unit == "HORA" and pay_unit == "JORNADA":
                hard_pay_ok = duration_seconds > 0 and actual_pay * duration_seconds >= min_pay * 3600
            elif actual_unit == "JORNADA" and pay_unit == "HORA":
                hard_pay_ok = duration_seconds > 0 and actual_pay * 3600 >= min_pay * duration_seconds
            else:
                # TRATO no se convierte sin una cantidad/productividad verificable.
                hard_pay_ok = False
            max_travel = int(prefs["max_travel_minutes"]) if prefs and prefs["max_travel_minutes"] is not None else None
            # No hay fuente de tiempos/rutas en estos contratos. Nunca sustituirla por un estimado ficticio.
            estimated_travel = None
            hard_travel_ok = max_travel is None
            preferred_zones = _load_json_list(prefs["preferred_zones_json"]) if prefs else ()
            zone_preference = 2 if preferred_zones and any(z.lower() in str(frow["location_label"]).lower() for z in preferred_zones) else 0
            pickup_preferences = _load_json_list(prefs["preferred_pickup_zones_json"]) if prefs else ()
            # Las zonas de recogida son preferencias flexibles, no un veto.
            self_declared = declares_self(wrow["transport_preferences"])
            options = t_options or [None]
            for transport in options:
                transport_id = str(transport["id"]) if transport is not None else None
                cid = f"OPT-{wid}-{fid}-{transport_id or 'SELF'}"
                transport_known = self_declared and fid not in managed_faenas
                occupancy = fwin
                if transport is not None:
                    transport_known = transport["mode"] != "SELF" or self_declared
                    if transport["managed"]:
                        departure = _utc_dt(transport["departure_at"])
                        transport_known = transport_known and now < departure <= fwin.start
                        if transport_known:
                            occupancy = Window(departure, fwin.end)
                res_pairs = tuple((key, 1) for key in resource_key_by_option.get(transport_id, ()))
                route_matches = transport is not None and (
                    not pickup_preferences
                    or any(z.lower() in str(transport["pickup_zone"]).lower() for z in pickup_preferences)
                )
                preference_score = zone_preference + (1 if route_matches and pickup_preferences else 0)
                candidates.append(
                    Candidate(
                        id=cid,
                        worker_id=wid,
                        shift_id=fid,
                        occupancy=occupancy if transport_known else None,
                        resources=res_pairs,
                        preference=preference_score,
                        travel_minutes=estimated_travel,
                        continuity=continuity_by_worker.get(wid, False),
                        terms_allowed=hard_pay_ok and hard_travel_ok and transport_known,
                    )
                )
                candidate_meta[cid] = {
                    "worker_id": wid,
                    "faena_id": fid,
                    **({"transport_option_id": transport_id} if transport_id else {}),
                }

    version_row = conn.execute("SELECT COALESCE(MAX(version), 1) FROM faenas WHERE tenant_id = ?", (tenant_id,)).fetchone()
    snapshot_version = int(version_row[0]) if version_row else 1

    snapshot = Snapshot(
        tenant_id=tenant_id,
        version=max(1, snapshot_version),
        as_of=now,
        horizon=horizon,
        workers=tuple(workers),
        shifts=tuple(shifts),
        resources=resources,
        candidates=tuple(candidates),
        commitments=tuple(commitments),
    )
    return BuiltSnapshot(
        snapshot=snapshot,
        first_yes=first_yes,
        tie_break_ids=tie_break_ids,
        faena_ids=tuple(str(r["id"]) for r in faena_rows),
        candidate_meta=candidate_meta,
    )


def build_vacancy_model(
    conn: sqlite3.Connection,
    vacancy_row: sqlite3.Row,
) -> Vacancy:
    """Mapea una fila ``vacancies`` + ``recovery_attempts`` del Core a ``yunta_opt.recovery.Vacancy``."""
    vacancy_id = str(vacancy_row["id"])
    attempts_rows = conn.execute(
        "SELECT worker_id, attempt_no, outcome, created_at, expires_at "
        "FROM recovery_attempts WHERE vacancy_id = ? ORDER BY attempt_no",
        (vacancy_id,),
    ).fetchall()

    outcome_map = {
        "PENDING": "OFFERED",
        "ACCEPTED": "ACCEPTED",
        "DECLINED": "DECLINED",
        "EXPIRED": "EXPIRED",
        "CLOSED": "FAILED",
    }
    attempts: list[RecoveryAttempt] = []
    active_worker: str | None = None
    for row in attempts_rows:
        mapped_outcome = outcome_map.get(str(row["outcome"]), "FAILED")
        offered_at = _utc_dt(str(row["created_at"])) if row["created_at"] else None
        expires_at = _utc_dt(str(row["expires_at"])) if row["expires_at"] else None
        if offered_at is not None and expires_at is not None and offered_at >= expires_at:
            expires_at = offered_at + timedelta(seconds=1)
        if mapped_outcome == "OFFERED":
            active_worker = str(row["worker_id"])
        attempts.append(
            RecoveryAttempt(
                worker_id=str(row["worker_id"]),
                attempt_no=int(row["attempt_no"]),
                outcome=mapped_outcome,
                expires_at=expires_at,
                offered_at=offered_at,
            )
        )

    status_map = {
        "OPEN": "OPEN",
        "OFFERED": "OFFERING",
        "FILLED": "RECOVERED",
        "UNFILLED": "UNFILLED",
        "CLOSED": "CLOSED",
    }
    raw_state = str(vacancy_row["state"])
    mapped_state = status_map.get(raw_state, "OPEN")
    # Invariante del read-model: OFFERING exige un intento OFFERED activo.
    if mapped_state == "OFFERING" and active_worker is None:
        mapped_state = "OPEN"
    elif mapped_state != "OFFERING" and active_worker is not None:
        mapped_state = "OFFERING"

    return Vacancy(
        id=vacancy_id,
        shift_id=str(vacancy_row["faena_id"]),
        cutoff_at=_utc_dt(str(vacancy_row["cutoff_at"])),
        status=mapped_state,
        attempts=tuple(attempts),
        max_attempts=5,
        active_offer_worker_id=active_worker,
    )
