"""Servicio de Pasaporte Laboral Digital e historial consolidado derivado de eventos."""

from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.domain import policy
from yunta.services.common import dump, emit, load_list, load_worker, new_id


def _load_json_dict(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except ValueError:
        return {}


def list_competency_catalog(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT code, label_es, label_ht, aliases_json, active FROM competency_catalog "
        "WHERE active = 1 ORDER BY code"
    ).fetchall()
    return [
        {
            "code": str(r["code"]),
            "label_es": str(r["label_es"]),
            "label_ht": str(r["label_ht"]),
            "aliases": load_list(r["aliases_json"]),
        }
        for r in rows
    ]


def _ensure_passport_row(conn: sqlite3.Connection, clock: Clock, tenant_id: str, worker_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?",
        (worker_id, tenant_id),
    ).fetchone()
    if row is not None:
        return row
    now_iso = iso(clock.now())
    avail_cnt = conn.execute(
        "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
        (tenant_id, worker_id),
    ).fetchone()[0]
    status = "AVAILABLE" if int(avail_cnt) > 0 else "UNKNOWN"
    with write_tx(conn):
        conn.execute(
            "INSERT OR IGNORE INTO worker_passport_profiles "
            "(worker_id, tenant_id, zone_label, availability_status, updated_at) VALUES (?, ?, '', ?, ?)",
            (worker_id, tenant_id, status, now_iso),
        )
    return conn.execute(
        "SELECT * FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?",
        (worker_id, tenant_id),
    ).fetchone()


def _sync_worker_skills_column(conn: sqlite3.Connection, worker_id: str, tenant_id: str) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT activity_code FROM worker_competencies "
        "WHERE tenant_id = ? AND worker_id = ? AND backing_status IN ('DECLARED', 'OPERATIONAL_BACKED', 'DOCUMENT_BACKED') "
        "ORDER BY activity_code",
        (tenant_id, worker_id),
    ).fetchall()
    catalog_codes = {
        str(r["code"])
        for r in conn.execute("SELECT code FROM competency_catalog WHERE active = 1").fetchall()
    }
    declared = [str(r["activity_code"]) for r in rows if str(r["activity_code"]) in catalog_codes]
    if declared:
        conn.execute(
            "UPDATE workers SET skills_declared = ? WHERE id = ? AND tenant_id = ?",
            (dump(declared), worker_id, tenant_id),
        )
        return declared
    wrow = conn.execute("SELECT skills_declared FROM workers WHERE id = ?", (worker_id,)).fetchone()
    return load_list(wrow["skills_declared"]) if wrow else []


def _recompute_availability_status(conn: sqlite3.Connection, tenant_id: str, worker_id: str) -> str:
    avail = conn.execute(
        "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
        (tenant_id, worker_id),
    ).fetchone()[0]
    rules = conn.execute(
        "SELECT rule_kind FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1",
        (tenant_id, worker_id),
    ).fetchall()
    kinds = {str(r["rule_kind"]) for r in rules}
    if int(avail) > 0 or kinds & {"WEEKLY", "EXACT"}:
        status = "PARTIAL" if "EXCEPTION_UNAVAILABLE" in kinds else "AVAILABLE"
    elif "EXCEPTION_UNAVAILABLE" in kinds:
        status = "UNAVAILABLE"
    else:
        status = "UNKNOWN"
    conn.execute(
        "UPDATE worker_passport_profiles SET availability_status = ? WHERE worker_id = ? AND tenant_id = ?",
        (status, worker_id, tenant_id),
    )
    return status


def _compute_history_and_indicators(
    conn: sqlite3.Connection,
    tenant_id: str,
    worker_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, int]]:
    rows = conn.execute(
        "SELECT a.id AS assignment_id, a.faena_id, a.state, a.confirmed_at, a.updated_at, "
        "f.title, f.location_label, f.start_at, f.end_at, f.timezone, f.required_skills, "
        "ps.status AS proof_status, ps.checkin_at, ps.checkout_at, ps.worker_ack, ps.contractor_ack, "
        "ps.dispute_reason "
        "FROM assignments a "
        "JOIN faenas f ON f.id = a.faena_id "
        "LEFT JOIN proof_summaries ps ON ps.assignment_id = a.id "
        "WHERE a.tenant_id = ? AND a.worker_id = ? "
        "ORDER BY f.start_at DESC, a.id DESC",
        (tenant_id, worker_id),
    ).fetchall()

    arrival_rows = conn.execute(
        "SELECT assignment_id, client_occurred_at, server_recorded_at FROM arrivals "
        "WHERE tenant_id = ? AND actor_id = ?",
        (tenant_id, worker_id),
    ).fetchall()
    arrivals_by_asg = {str(r["assignment_id"]): dict(r) for r in arrival_rows}

    eval_rows = conn.execute(
        "SELECT assignment_id, answers_json, status, disputed, version FROM evaluations "
        "WHERE tenant_id = ? AND direction = 'CONTRACTOR_TO_WORKER' AND subject_id = ? "
        "ORDER BY version",
        (tenant_id, worker_id),
    ).fetchall()
    latest_eval_by_asg: dict[str, dict[str, Any]] = {}
    for er in eval_rows:
        latest_eval_by_asg[str(er["assignment_id"])] = {
            "status": str(er["status"]),
            "disputed": bool(er["disputed"]),
            "answers": json.loads(er["answers_json"]),
        }

    evidence_rows = conn.execute(
        "SELECT id, kind, status, summary, reviewed_at, valid_until FROM evidence_records "
        "WHERE tenant_id = ? AND subject_type = 'WORKER' AND subject_id = ?",
        (tenant_id, worker_id),
    ).fetchall()

    items: list[dict[str, Any]] = []
    bilaterally_verified = 0
    faenas_participated: set[str] = set()
    arrivals_recorded = 0
    confirmed_shifts = 0
    pending_confirm = 0
    disputes_count = 0
    positive_reinvites = 0
    backed_by_activity: dict[str, int] = {}

    for r in rows:
        asg_id = str(r["assignment_id"])
        state = str(r["state"])
        proof_status = str(r["proof_status"]) if r["proof_status"] else None
        arrival = arrivals_by_asg.get(asg_id)
        skills = [s.lower() for s in load_list(r["required_skills"])]
        ev_info = latest_eval_by_asg.get(asg_id)
        reinvite_positive = False
        if ev_info and ev_info["status"] != "WITHDRAWN" and not ev_info["disputed"]:
            for q, ans in ev_info["answers"]:
                if "reconvoc" in str(q).lower() and str(ans).upper() == "SI":
                    reinvite_positive = True
                    positive_reinvites += 1

        if state in {"CONFIRMADA", "ASISTIO"}:
            confirmed_shifts += 1
            faenas_participated.add(str(r["faena_id"]))
        if arrival or r["checkin_at"] or state == "ASISTIO":
            arrivals_recorded += 1
        if proof_status == "VERIFIED_BILATERAL":
            bilaterally_verified += 1
            for sk in skills:
                backed_by_activity[sk] = backed_by_activity.get(sk, 0) + 1
        elif state == "ASISTIO":
            for sk in skills:
                backed_by_activity[sk] = backed_by_activity.get(sk, 0) + 1
        if proof_status in {"AWAITING_ACK", "ARRIVED", "PENDING_CHECKIN"} and state == "ASISTIO":
            pending_confirm += 1
        if proof_status == "DISPUTED" or (ev_info and ev_info["disputed"]):
            disputes_count += 1

        items.append(
            {
                "assignment_id": asg_id,
                "faena_id": str(r["faena_id"]),
                "faena_title": str(r["title"]),
                "location_label": str(r["location_label"]),
                "start_at": str(r["start_at"]),
                "end_at": str(r["end_at"]),
                "activities": skills,
                "assignment_state": state,
                "arrival_recorded": bool(arrival or r["checkin_at"]),
                "proof_status": proof_status or ("ARRIVED" if arrival else "NO_INICIADA"),
                "worker_ack": bool(r["worker_ack"]) if r["worker_ack"] is not None else False,
                "contractor_ack": bool(r["contractor_ack"]) if r["contractor_ack"] is not None else False,
                "dispute_reason": r["dispute_reason"],
                "positive_reinvite": reinvite_positive,
            }
        )

    indicators = {
        "bilaterally_verified_shifts": bilaterally_verified,
        "faenas_participated": len(faenas_participated),
        "arrivals_recorded": arrivals_recorded,
        "confirmed_shifts": confirmed_shifts,
        "pending_confirmation_shifts": pending_confirm,
        "backed_activities": backed_by_activity,
        "competencies_with_evidence": sum(
            1 for e in evidence_rows if str(e["status"]) == "EVIDENCIA_REVISADA"
        ),
        "positive_reinvite_count": positive_reinvites,
        "disputes_or_corrections_count": disputes_count,
    }
    return items, indicators, backed_by_activity


def get_worker_passport(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    include_confidential: bool = True,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    """Proyecta el Pasaporte Laboral Digital completo desde tablas e historial de eventos."""
    wrow = load_worker(conn, worker_id, tenant_id)
    prow = _ensure_passport_row(conn, clock, tenant_id, worker_id)
    catalog = {item["code"]: item for item in list_competency_catalog(conn)}

    history_items, indicators, backed_counts = _compute_history_and_indicators(conn, tenant_id, worker_id)

    comp_rows = conn.execute(
        "SELECT * FROM worker_competencies WHERE tenant_id = ? AND worker_id = ? ORDER BY updated_at DESC, id",
        (tenant_id, worker_id),
    ).fetchall()
    competencies: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    for c in comp_rows:
        code = str(c["activity_code"]).lower()
        seen_codes.add(code)
        op_count = backed_counts.get(code, 0)
        stored_status = str(c["backing_status"])
        effective_backing = (
            "OPERATIONAL_BACKED"
            if stored_status == "DECLARED" and op_count > 0
            else stored_status
        )
        cat_info = catalog.get(code)
        competencies.append(
            {
                "id": str(c["id"]),
                "activity_code": code,
                "crop_code": c["crop_code"],
                "in_catalog": cat_info is not None,
                "label_es": cat_info["label_es"] if cat_info else f"{code} (pendiente revisión)",
                "label_ht": cat_info["label_ht"] if cat_info else code,
                "seasons_declared": c["seasons_declared"],
                "years_declared": c["years_declared"],
                "tasks_description": str(c["tasks_description"] or ""),
                "evidence_ids": load_list(c["evidence_ids_json"]),
                "backing_status": effective_backing,
                "operational_shifts_count": op_count,
                "updated_at": str(c["updated_at"]),
            }
        )
    # Incluir habilidades declaradas en `workers` sin fila aún en `worker_competencies`
    for legacy in load_list(wrow["skills_declared"]):
        code = legacy.lower()
        if code not in seen_codes:
            cat_info = catalog.get(code)
            op_count = backed_counts.get(code, 0)
            competencies.append(
                {
                    "id": f"LEGACY-{worker_id}-{code}",
                    "activity_code": code,
                    "crop_code": None,
                    "in_catalog": cat_info is not None,
                    "label_es": cat_info["label_es"] if cat_info else code,
                    "label_ht": cat_info["label_ht"] if cat_info else code,
                    "seasons_declared": None,
                    "years_declared": None,
                    "tasks_description": "",
                    "evidence_ids": [],
                    "backing_status": "OPERATIONAL_BACKED" if op_count > 0 else "DECLARED",
                    "operational_shifts_count": op_count,
                    "updated_at": str(wrow["updated_at"]),
                }
            )

    rule_rows = conn.execute(
        "SELECT * FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1 "
        "ORDER BY rule_kind, weekday, start_at, id",
        (tenant_id, worker_id),
    ).fetchall()
    avail_rows = conn.execute(
        "SELECT id, start_at, end_at, state, confirmed_at FROM worker_availability "
        "WHERE tenant_id = ? AND worker_id = ? ORDER BY start_at",
        (tenant_id, worker_id),
    ).fetchall()
    commitments = conn.execute(
        "SELECT a.id AS assignment_id, a.faena_id, a.state, f.title, f.start_at, f.end_at "
        "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
        "WHERE a.tenant_id = ? AND a.worker_id = ? AND a.state IN ('CONFIRMADA', 'ASISTIO') "
        "ORDER BY f.start_at",
        (tenant_id, worker_id),
    ).fetchall()

    conflicts: list[dict[str, Any]] = []
    commit_list = [dict(c) for c in commitments]
    for i, c1 in enumerate(commit_list):
        s1, e1 = policy.parse(str(c1["start_at"])), policy.parse(str(c1["end_at"]))
        for c2 in commit_list[i + 1 :]:
            s2, e2 = policy.parse(str(c2["start_at"])), policy.parse(str(c2["end_at"]))
            if s1 < e2 and s2 < e1:
                conflicts.append(
                    {
                        "kind": "COMMITMENT_OVERLAP",
                        "assignment_ids": [c1["assignment_id"], c2["assignment_id"]],
                        "detail": f"Traslape entre faenas {c1['faena_id']} y {c2['faena_id']}.",
                    }
                )
        for rr in rule_rows:
            if rr["rule_kind"] == "EXCEPTION_UNAVAILABLE" and rr["start_at"] and rr["end_at"]:
                rs, re_dt = policy.parse(str(rr["start_at"])), policy.parse(str(rr["end_at"]))
                if s1 < re_dt and rs < e1:
                    conflicts.append(
                        {
                            "kind": "UNAVAILABILITY_CONFLICT",
                            "assignment_id": c1["assignment_id"],
                            "rule_id": str(rr["id"]),
                            "detail": f"Excepción de indisponibilidad traslapa con faena confirmada {c1['faena_id']}.",
                        }
                    )

    evidence_rows = conn.execute(
        "SELECT id, kind, status, purpose, summary, source_json, limitations_json, version, valid_until "
        "FROM evidence_records WHERE tenant_id = ? AND subject_type = 'WORKER' AND subject_id = ? "
        "ORDER BY created_at DESC",
        (tenant_id, worker_id),
    ).fetchall()

    from yunta.engines.confidence_adapter import get_evaluation_aggregates, get_trust_card

    trust_card = get_trust_card(
        conn,
        clock,
        tenant_id=tenant_id,
        subject_type="WORKER",
        subject_id=worker_id,
        min_sample=evaluation_min_sample,
        enforced_min_sample=evaluation_min_sample,
    )
    eval_aggs = get_evaluation_aggregates(
        conn,
        tenant_id,
        worker_id,
        min_sample=evaluation_min_sample,
        enforced_min_sample=evaluation_min_sample,
    )

    payload: dict[str, Any] = {
        "disclaimer": (
            "Pasaporte Laboral Yunta: registro operacional derivado de declaraciones y eventos verificables. "
            "No constituye certificado profesional oficial, contrato laboral ni puntaje universal."
        ),
        "basic_info": {
            "worker_id": str(wrow["id"]),
            "alias": str(wrow["alias"]),
            "language": str(wrow["language"]),
            "zone_label": str(prow["zone_label"] or ""),
            "availability_status": str(prow["availability_status"]),
            "opt_in": bool(wrow["opt_in"]),
            "whatsapp_interview_opt_in": bool(prow["whatsapp_interview_opt_in"]),
            "profile_version": int(wrow["profile_version"]),
            "updated_at": str(wrow["updated_at"]),
        },
        "competencies": competencies,
        "availability": {
            "status": str(prow["availability_status"]),
            "rules": [
                {
                    "id": str(r["id"]),
                    "rule_kind": str(r["rule_kind"]),
                    "weekday": r["weekday"],
                    "start_time": r["start_time"],
                    "end_time": r["end_time"],
                    "start_at": r["start_at"],
                    "end_at": r["end_at"],
                    "is_hard_constraint": bool(r["is_hard_constraint"]),
                    "reason": str(r["reason"] or ""),
                }
                for r in rule_rows
            ],
            "exact_windows": [dict(a) for a in avail_rows],
            "commitments": commit_list,
            "conflicts": conflicts,
        },
        "preferences": {
            "transport_preferences": load_list(wrow["transport_preferences"]),
            "preferred_zones": load_list(prow["preferred_zones_json"]),
            "max_travel_minutes": prow["max_travel_minutes"],
            "preferred_shift_types": load_list(prow["preferred_shift_types_json"]),
            "preferred_schedule": _load_json_dict(prow["preferred_schedule_json"]),
            "min_pay_minor": prow["min_pay_minor"],
            "min_pay_unit": prow["min_pay_unit"],
            "continuity_opt_in": bool(prow["continuity_opt_in"]),
            "preferred_pickup_zones": load_list(prow["preferred_pickup_zones_json"]),
        },
        "labor_history": {
            "items": history_items,
            "indicators": indicators,
        },
        "trust": {
            "card": trust_card,
            "evaluation_aggregates": eval_aggs,
            "evidence": [
                {
                    "id": str(e["id"]),
                    "kind": str(e["kind"]),
                    "status": str(e["status"]),
                    "purpose": str(e["purpose"]),
                    "summary": str(e["summary"]),
                    "source": _load_json_dict(e["source_json"]),
                    "limitations": load_list(e["limitations_json"]),
                    "version": int(e["version"]),
                    "valid_until": e["valid_until"],
                }
                for e in evidence_rows
            ],
        },
    }

    if include_confidential:
        shares = conn.execute(
            "SELECT id, token, scope_json, expires_at, revoked_at, created_at FROM passport_shares "
            "WHERE tenant_id = ? AND worker_id = ? ORDER BY created_at DESC",
            (tenant_id, worker_id),
        ).fetchall()
        submitted_evals = conn.execute(
            "SELECT id, assignment_id, direction, subject_id, answers_json, status, version, disputed, submitted_at "
            "FROM evaluations WHERE tenant_id = ? AND assignment_id IN "
            "(SELECT id FROM assignments WHERE tenant_id = ? AND worker_id = ?) "
            "ORDER BY submitted_at DESC",
            (tenant_id, tenant_id, worker_id),
        ).fetchall()
        payload["shares"] = [
            {
                "id": str(s["id"]),
                "token": str(s["token"]),
                "scope": _load_json_dict(s["scope_json"]),
                "expires_at": str(s["expires_at"]),
                "revoked_at": s["revoked_at"],
                "created_at": str(s["created_at"]),
            }
            for s in shares
        ]
        payload["evaluations"] = [
            {
                "id": str(ev["id"]),
                "assignment_id": str(ev["assignment_id"]),
                "direction": str(ev["direction"]),
                "subject_id": ev["subject_id"],
                "answers": json.loads(ev["answers_json"]),
                "status": str(ev["status"]),
                "version": int(ev["version"]),
                "disputed": bool(ev["disputed"]),
                "submitted_at": str(ev["submitted_at"]),
            }
            for ev in submitted_evals
        ]

    return payload


def update_passport_profile(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    expected_profile_version: int,
    changes: dict[str, Any],
    actor_type: ActorType = ActorType.WORKER,
    actor_id: str | None = None,
) -> dict[str, Any]:
    """Actualiza datos básicos y preferencias flexibles con control de versión optimista."""
    wrow = load_worker(conn, worker_id, tenant_id)
    if int(wrow["profile_version"]) != int(expected_profile_version):
        raise YuntaError(
            ErrorCode.CONFLICT,
            "El perfil cambió mientras se editaba; recarga antes de guardar.",
            {"actual": int(wrow["profile_version"]), "esperado": expected_profile_version},
        )
    _ensure_passport_row(conn, clock, tenant_id, worker_id)
    now_iso = iso(clock.now())
    new_ver = int(wrow["profile_version"]) + 1

    worker_updates: list[str] = ["profile_version = ?", "updated_at = ?"]
    worker_params: list[Any] = [new_ver, now_iso]
    if "alias" in changes and changes["alias"]:
        worker_updates.append("alias = ?")
        worker_params.append(str(changes["alias"]).strip())
    if "language" in changes and changes["language"]:
        lang = str(changes["language"]).strip()
        if lang not in {"es", "es-CL", "ht"}:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Idioma no soportado", {"language": lang})
        worker_updates.append("language = ?")
        worker_params.append(lang)
    if "opt_in" in changes and changes["opt_in"] is not None:
        worker_updates.append("opt_in = ?")
        worker_params.append(int(bool(changes["opt_in"])))
    if "transport_preferences" in changes and changes["transport_preferences"] is not None:
        worker_updates.append("transport_preferences = ?")
        worker_params.append(dump([str(x) for x in changes["transport_preferences"]]))

    prof_updates: list[str] = ["updated_at = ?"]
    prof_params: list[Any] = [now_iso]
    simple_prof = {
        "zone_label": lambda v: str(v).strip(),
        "availability_status": lambda v: str(v),
        "max_travel_minutes": lambda v: int(v) if v is not None else None,
        "min_pay_minor": lambda v: int(v) if v is not None else None,
        "min_pay_unit": lambda v: str(v) if v else None,
        "continuity_opt_in": lambda v: int(bool(v)),
        "whatsapp_interview_opt_in": lambda v: int(bool(v)),
    }
    json_prof = {
        "preferred_zones": "preferred_zones_json",
        "preferred_shift_types": "preferred_shift_types_json",
        "preferred_schedule": "preferred_schedule_json",
        "preferred_pickup_zones": "preferred_pickup_zones_json",
    }
    for key, conv in simple_prof.items():
        if key in changes:
            prof_updates.append(f"{key} = ?")
            prof_params.append(conv(changes[key]))
    for key, col in json_prof.items():
        if key in changes and changes[key] is not None:
            prof_updates.append(f"{col} = ?")
            prof_params.append(json.dumps(changes[key], ensure_ascii=False))

    with write_tx(conn):
        conn.execute(
            f"UPDATE workers SET {', '.join(worker_updates)} WHERE id = ? AND tenant_id = ?",
            (*worker_params, worker_id, tenant_id),
        )
        conn.execute(
            f"UPDATE worker_passport_profiles SET {', '.join(prof_updates)} WHERE worker_id = ? AND tenant_id = ?",
            (*prof_params, worker_id, tenant_id),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_ver,
            actor_type=actor_type,
            actor_id=actor_id or worker_id,
            data={"source": "passport_profile", "campos": sorted(changes.keys())},
        )
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def upsert_worker_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    activity_code: str,
    crop_code: str | None = None,
    seasons_declared: int | None = None,
    years_declared: float | None = None,
    tasks_description: str = "",
    competency_id: str | None = None,
    actor_type: ActorType = ActorType.WORKER,
    actor_id: str | None = None,
) -> dict[str, Any]:
    """Registra o actualiza competencia; códigos fuera del catálogo pasan a PENDING_REVIEW."""
    wrow = load_worker(conn, worker_id, tenant_id)
    _ensure_passport_row(conn, clock, tenant_id, worker_id)
    code = activity_code.strip().lower()
    if not code:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `activity_code` para la competencia")
    in_catalog = (
        conn.execute("SELECT 1 FROM competency_catalog WHERE code = ? AND active = 1", (code,)).fetchone()
        is not None
    )
    backing = "DECLARED" if in_catalog else "PENDING_REVIEW"
    now_iso = iso(clock.now())
    cid = competency_id or new_id("COMP-")
    new_ver = int(wrow["profile_version"]) + 1

    with write_tx(conn):
        existing = conn.execute(
            "SELECT id, backing_status FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (cid, tenant_id, worker_id),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE worker_competencies SET activity_code = ?, crop_code = ?, seasons_declared = ?, "
                "years_declared = ?, tasks_description = ?, backing_status = ?, updated_at = ? "
                "WHERE id = ? AND tenant_id = ?",
                (code, crop_code, seasons_declared, years_declared, tasks_description.strip(), backing, now_iso, cid, tenant_id),
            )
        else:
            conn.execute(
                "INSERT INTO worker_competencies (id, tenant_id, worker_id, activity_code, crop_code, "
                "seasons_declared, years_declared, tasks_description, backing_status, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, tenant_id, worker_id, code, crop_code, seasons_declared, years_declared, tasks_description.strip(), backing, now_iso),
            )
        conn.execute(
            "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (new_ver, now_iso, worker_id, tenant_id),
        )
        _sync_worker_skills_column(conn, worker_id, tenant_id)
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_ver,
            actor_type=actor_type,
            actor_id=actor_id or worker_id,
            data={"source": "passport_competency", "activity_code": code, "backing_status": backing},
        )
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def delete_worker_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
) -> dict[str, Any]:
    wrow = load_worker(conn, worker_id, tenant_id)
    now_iso = iso(clock.now())
    new_ver = int(wrow["profile_version"]) + 1
    with write_tx(conn):
        cur = conn.execute(
            "DELETE FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (competency_id, tenant_id, worker_id),
        )
        if cur.rowcount == 0:
            raise YuntaError(ErrorCode.NOT_FOUND, "Competencia no encontrada")
        conn.execute(
            "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (new_ver, now_iso, worker_id, tenant_id),
        )
        _sync_worker_skills_column(conn, worker_id, tenant_id)
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_ver,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"source": "passport_competency_deleted", "competency_id": competency_id},
        )
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def add_availability_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule_kind: str,
    weekday: int | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    start_at: str | None = None,
    end_at: str | None = None,
    is_hard_constraint: bool = True,
    reason: str = "",
    tz_name: str = "America/Santiago",
    horizon_days: int = 14,
) -> dict[str, Any]:
    """Agrega regla semanal/exacta/excepción de disponibilidad, materializa ventanas y emite `worker.updated`."""
    wrow = load_worker(conn, worker_id, tenant_id)
    _ensure_passport_row(conn, clock, tenant_id, worker_id)
    if rule_kind not in {"WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"}:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Tipo de regla inválido")

    windows_to_insert: list[tuple[str, str, str]] = []
    if rule_kind in {"EXACT", "EXCEPTION_UNAVAILABLE"}:
        if not start_at or not end_at:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Se requieren `start_at` y `end_at` ISO UTC")
        sdt = policy.parse(start_at).astimezone(timezone.utc)
        edt = policy.parse(end_at).astimezone(timezone.utc)
        if edt <= sdt:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`end_at` debe ser posterior a `start_at`")
        state = "AVAILABLE" if rule_kind == "EXACT" else "UNAVAILABLE"
        windows_to_insert.append((iso(sdt), iso(edt), state))
    elif rule_kind == "WEEKLY":
        if weekday is None or not (0 <= int(weekday) <= 6) or not start_time or not end_time:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Regla semanal requiere `weekday` (0-6), `start_time` y `end_time`")
        sh, sm = (int(x) for x in start_time.split(":", 1))
        eh, em = (int(x) for x in end_time.split(":", 1))
        tz = ZoneInfo(tz_name)
        local_today = clock.now().astimezone(tz).date()
        for offset in range(horizon_days):
            day = local_today + timedelta(days=offset)
            if day.weekday() != int(weekday):
                continue
            sdt = datetime.combine(day, time(sh, sm), tzinfo=tz).astimezone(timezone.utc)
            edt = datetime.combine(day, time(eh, em), tzinfo=tz).astimezone(timezone.utc)
            if edt <= sdt:
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "`end_time` debe ser mayor que `start_time`")
            windows_to_insert.append((iso(sdt), iso(edt), "AVAILABLE"))

    now_iso = iso(clock.now())
    rule_id = new_id("AVR-")
    new_ver = int(wrow["profile_version"]) + 1
    with write_tx(conn):
        conn.execute(
            "INSERT INTO worker_availability_rules "
            "(id, tenant_id, worker_id, rule_kind, weekday, start_time, end_time, start_at, end_at, "
            "is_hard_constraint, reason, active, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
            (
                rule_id,
                tenant_id,
                worker_id,
                rule_kind,
                weekday,
                start_time,
                end_time,
                start_at,
                end_at,
                int(is_hard_constraint),
                reason.strip(),
                now_iso,
                now_iso,
            ),
        )
        conn.execute(
            "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (new_ver, now_iso, worker_id, tenant_id),
        )
        evt_id = emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_ver,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"source": "passport_availability", "rule_id": rule_id, "rule_kind": rule_kind},
        )
        # Las reglas WEEKLY son la fuente de verdad; el snapshot las materializa
        # en memoria para su horizonte y no se guardan ventanas que puedan quedar obsoletas.
        materialized = windows_to_insert if rule_kind != "WEEKLY" else []
        for ws, we, wstate in materialized:
            conn.execute(
                "INSERT INTO worker_availability (id, tenant_id, worker_id, start_at, end_at, "
                "state, source_event_id, confirmed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (new_id("AV-"), tenant_id, worker_id, ws, we, wstate, evt_id, now_iso),
            )
        _recompute_availability_status(conn, tenant_id, worker_id)
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def delete_availability_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule_id: str,
) -> dict[str, Any]:
    wrow = load_worker(conn, worker_id, tenant_id)
    rule = conn.execute(
        "SELECT * FROM worker_availability_rules WHERE id = ? AND tenant_id = ? AND worker_id = ? AND active = 1",
        (rule_id, tenant_id, worker_id),
    ).fetchone()
    if rule is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Regla de disponibilidad no encontrada")
    now_iso = iso(clock.now())
    new_ver = int(wrow["profile_version"]) + 1
    with write_tx(conn):
        conn.execute("UPDATE worker_availability_rules SET active = 0, updated_at = ? WHERE id = ?", (now_iso, rule_id))
        if rule["start_at"] and rule["end_at"]:
            conn.execute(
                "DELETE FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND start_at = ? AND end_at = ?",
                (tenant_id, worker_id, rule["start_at"], rule["end_at"]),
            )
        if rule["rule_kind"] == "WEEKLY":
            conn.execute(
                "DELETE FROM worker_availability WHERE tenant_id = ? AND worker_id = ? "
                "AND source_event_id IN (SELECT id FROM operational_events WHERE tenant_id = ? "
                "AND data_minimal LIKE '%passport_availability%' AND data_minimal LIKE '%WEEKLY%')",
                (tenant_id, worker_id, tenant_id),
            )
        conn.execute(
            "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (new_ver, now_iso, worker_id, tenant_id),
        )
        _recompute_availability_status(conn, tenant_id, worker_id)
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_ver,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"source": "passport_availability_removed", "rule_id": rule_id},
        )
    return get_worker_passport(conn, clock, tenant_id=tenant_id, worker_id=worker_id)


def create_passport_share(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    sections: list[str] | None = None,
    ttl_hours: int = 72,
) -> dict[str, Any]:
    load_worker(conn, worker_id, tenant_id)
    share_id = new_id("SHR-")
    token = secrets.token_urlsafe(18)
    now = clock.now()
    expires_at = iso(now + timedelta(hours=max(1, min(ttl_hours, 720))))
    scope = {"sections": sections or ["basic_info", "competencies", "labor_history", "trust"]}
    with write_tx(conn):
        conn.execute(
            "INSERT INTO passport_shares (id, tenant_id, worker_id, token, scope_json, expires_at, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (share_id, tenant_id, worker_id, token, json.dumps(scope), expires_at, iso(now)),
        )
        emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.PASSPORT_SHARED,
            aggregate_id=worker_id,
            aggregate_version=1,
            actor_type=ActorType.WORKER,
            actor_id=worker_id,
            data={"share_id": share_id, "scope": scope},
        )
    return {
        "id": share_id,
        "token": token,
        "scope": scope,
        "expires_at": expires_at,
        "disclaimer": "Enlace voluntario de registro operacional; no es certificado oficial ni contrato.",
    }


def revoke_passport_share(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    share_id: str,
) -> dict[str, Any]:
    now_iso = iso(clock.now())
    with write_tx(conn):
        cur = conn.execute(
            "UPDATE passport_shares SET revoked_at = ? WHERE id = ? AND tenant_id = ? AND worker_id = ? AND revoked_at IS NULL",
            (now_iso, share_id, tenant_id, worker_id),
        )
        if cur.rowcount == 0:
            raise YuntaError(ErrorCode.NOT_FOUND, "Enlace compartido no encontrado o ya revocado")
    return {"id": share_id, "revoked_at": now_iso}


def get_shared_passport_by_token(
    conn: sqlite3.Connection,
    clock: Clock,
    token: str,
    *,
    tenant_id: str | None = None,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    if tenant_id:
        row = conn.execute("SELECT * FROM passport_shares WHERE token = ? AND tenant_id = ?", (token, tenant_id)).fetchone()
    else:
        row = conn.execute("SELECT * FROM passport_shares WHERE token = ?", (token,)).fetchone()
    if row is None or row["revoked_at"] is not None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Enlace de pasaporte inválido o revocado")
    if policy.parse(str(row["expires_at"])) <= clock.now().astimezone(timezone.utc):
        raise YuntaError(ErrorCode.FORBIDDEN, "El enlace de pasaporte expiró")
    passport = get_worker_passport(
        conn,
        clock,
        tenant_id=str(row["tenant_id"]),
        worker_id=str(row["worker_id"]),
        include_confidential=False,
        evaluation_min_sample=evaluation_min_sample,
    )
    scope = _load_json_dict(row["scope_json"])
    allowed_sections = set(scope.get("sections", ["basic_info", "competencies", "labor_history", "trust"]))
    filtered = {"disclaimer": passport["disclaimer"], "shared_scope": list(allowed_sections), "expires_at": str(row["expires_at"])}
    for sec in ("basic_info", "competencies", "availability", "preferences", "labor_history", "trust"):
        if sec in allowed_sections and sec in passport:
            filtered[sec] = passport[sec]
    return filtered


def get_contractor_authorized_worker_passport(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    evaluation_min_sample: int = 5,
) -> dict[str, Any]:
    """Vista autorizada para contratista: sin evaluaciones confidenciales ni PII innecesaria."""
    passport = get_worker_passport(
        conn,
        clock,
        tenant_id=tenant_id,
        worker_id=worker_id,
        include_confidential=False,
        evaluation_min_sample=evaluation_min_sample,
    )
    # No exponer reglas personales de motivo privado ni teléfono/RUT; conservar compatibilidad y referencias
    return {
        "disclaimer": passport["disclaimer"],
        "basic_info": {
            "worker_id": passport["basic_info"]["worker_id"],
            "alias": passport["basic_info"]["alias"],
            "language": passport["basic_info"]["language"],
            "zone_label": passport["basic_info"]["zone_label"],
            "availability_status": passport["basic_info"]["availability_status"],
            "profile_version": passport["basic_info"]["profile_version"],
        },
        "competencies": passport["competencies"],
        "availability": {
            "status": passport["availability"]["status"],
            "exact_windows": passport["availability"]["exact_windows"],
            "commitments": passport["availability"]["commitments"],
        },
        "preferences": {
            "transport_preferences": passport["preferences"]["transport_preferences"],
            "preferred_zones": passport["preferences"]["preferred_zones"],
            "continuity_opt_in": passport["preferences"]["continuity_opt_in"],
        },
        "labor_history": passport["labor_history"],
        "trust": passport["trust"],
    }
