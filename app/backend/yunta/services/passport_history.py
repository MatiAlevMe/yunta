"""Proyecciones de solo lectura del Pasaporte: historial de faenas, asistencia, jornadas verificadas y experiencia.

Todo se deriva de asignaciones, llegadas, Proof y evaluaciones ya persistidas; no se inventa historial.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from yunta.domain import policy
from yunta.services.common import load_list
from yunta.services.evaluation_catalog import REINVITE_QUESTION_KEY


def _minutes_between(later: datetime, earlier: datetime) -> int:
    return round((later - earlier).total_seconds() / 60)


def compute_history(
    conn: sqlite3.Connection,
    tenant_id: str,
    worker_id: str,
    *,
    now: datetime,
) -> dict[str, Any]:
    """Historial de faenas, asistencia y jornadas verificadas del trabajador (solo lectura)."""
    rows = conn.execute(
        "SELECT a.id AS assignment_id, a.faena_id, a.state, "
        "f.title, f.location_label, f.start_at, f.end_at, f.required_skills, "
        "ps.status AS proof_status, ps.checkin_at, ps.checkout_at, ps.worker_ack, ps.contractor_ack, "
        "ps.dispute_reason "
        "FROM assignments a "
        "JOIN faenas f ON f.id = a.faena_id "
        "LEFT JOIN proof_summaries ps ON ps.assignment_id = a.id "
        "WHERE a.tenant_id = ? AND a.worker_id = ? "
        "ORDER BY f.start_at DESC, a.id DESC",
        (tenant_id, worker_id),
    ).fetchall()
    arrivals_by_asg = {
        str(r["assignment_id"]): dict(r)
        for r in conn.execute(
            "SELECT assignment_id, client_occurred_at, server_recorded_at FROM arrivals "
            "WHERE tenant_id = ? AND actor_id = ?",
            (tenant_id, worker_id),
        ).fetchall()
    }
    latest_eval_by_asg: dict[str, dict[str, Any]] = {}
    for er in conn.execute(
        "SELECT assignment_id, answers_json, status, disputed FROM evaluations "
        "WHERE tenant_id = ? AND direction = 'CONTRACTOR_TO_WORKER' AND subject_id = ? ORDER BY version",
        (tenant_id, worker_id),
    ).fetchall():
        latest_eval_by_asg[str(er["assignment_id"])] = {
            "status": str(er["status"]),
            "disputed": bool(er["disputed"]),
            "answers": json.loads(er["answers_json"]),
        }
    evidence_reviewed = conn.execute(
        "SELECT COUNT(*) FROM evidence_records WHERE tenant_id = ? AND subject_type = 'WORKER' "
        "AND subject_id = ? AND status = 'EVIDENCIA_REVISADA'",
        (tenant_id, worker_id),
    ).fetchone()[0]

    items: list[dict[str, Any]] = []
    verified_shifts: list[dict[str, Any]] = []
    attendance_records: list[dict[str, Any]] = []
    faenas_participated: set[str] = set()
    backed_by_activity: dict[str, int] = {}
    counters = {
        "verified": 0,
        "arrivals": 0,
        "confirmed": 0,
        "pending_confirm": 0,
        "disputes": 0,
        "reinvites": 0,
        "no_arrival_recorded": 0,
    }
    offsets: list[int] = []

    for r in rows:
        asg_id = str(r["assignment_id"])
        state = str(r["state"])
        proof_status = str(r["proof_status"]) if r["proof_status"] else None
        arrival = arrivals_by_asg.get(asg_id)
        skills = [s.lower() for s in load_list(r["required_skills"])]
        ev_info = latest_eval_by_asg.get(asg_id)
        reinvite_positive = bool(
            ev_info
            and ev_info["status"] != "WITHDRAWN"
            and not ev_info["disputed"]
            and any(str(q) == REINVITE_QUESTION_KEY and str(ans).upper() == "SI" for q, ans in ev_info["answers"])
        )
        counters["reinvites"] += int(reinvite_positive)

        arrived = bool(arrival or r["checkin_at"] or state == "ASISTIO")
        if state in {"CONFIRMADA", "ASISTIO"}:
            counters["confirmed"] += 1
            faenas_participated.add(str(r["faena_id"]))
        counters["arrivals"] += int(arrived)
        if proof_status == "VERIFIED_BILATERAL":
            counters["verified"] += 1
        if proof_status == "VERIFIED_BILATERAL" or state == "ASISTIO":
            for sk in skills:
                backed_by_activity[sk] = backed_by_activity.get(sk, 0) + 1
        if proof_status in {"AWAITING_ACK", "ARRIVED", "PENDING_CHECKIN"} and state == "ASISTIO":
            counters["pending_confirm"] += 1
        if proof_status == "DISPUTED" or (ev_info and ev_info["disputed"]):
            counters["disputes"] += 1

        start_dt = policy.parse(str(r["start_at"])).astimezone(timezone.utc)
        end_dt = policy.parse(str(r["end_at"])).astimezone(timezone.utc)
        arrival_at = None
        if arrival:
            arrival_at = str(arrival["client_occurred_at"])
        elif r["checkin_at"]:
            arrival_at = str(r["checkin_at"])
        offset: int | None = None
        if arrival_at:
            offset = _minutes_between(policy.parse(arrival_at).astimezone(timezone.utc), start_dt)
            offsets.append(offset)
        if state in {"CONFIRMADA", "ASISTIO"}:
            past = end_dt <= now
            if not arrived and past:
                counters["no_arrival_recorded"] += 1
            attendance_records.append(
                {
                    "assignment_id": asg_id,
                    "faena_id": str(r["faena_id"]),
                    "faena_title": str(r["title"]),
                    "start_at": str(r["start_at"]),
                    # Minutos respecto del inicio (negativo = antes). No se califica puntualidad.
                    "arrival_offset_minutes": offset,
                    "status": "ARRIVAL_RECORDED" if arrived else ("NO_ARRIVAL_RECORDED" if past else "UPCOMING"),
                }
            )

        item = {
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
        items.append(item)
        if proof_status == "VERIFIED_BILATERAL":
            verified_shifts.append(
                {
                    **{k: item[k] for k in ("assignment_id", "faena_id", "faena_title", "start_at", "end_at", "activities")},
                    "checkin_at": r["checkin_at"],
                    "checkout_at": r["checkout_at"],
                }
            )

    indicators = {
        "bilaterally_verified_shifts": counters["verified"],
        "faenas_participated": len(faenas_participated),
        "arrivals_recorded": counters["arrivals"],
        "confirmed_shifts": counters["confirmed"],
        "pending_confirmation_shifts": counters["pending_confirm"],
        "backed_activities": backed_by_activity,
        "competencies_with_evidence": int(evidence_reviewed),
        "positive_reinvite_count": counters["reinvites"],
        "disputes_or_corrections_count": counters["disputes"],
    }
    attendance = {
        "records": attendance_records,
        "totals": {
            "confirmed_shifts": counters["confirmed"],
            "arrivals_recorded": counters["arrivals"],
            "no_arrival_recorded_past": counters["no_arrival_recorded"],
        },
        "average_arrival_offset_minutes": round(sum(offsets) / len(offsets)) if offsets else None,
        "note": (
            "Registro operacional de llegadas; 'sin llegada registrada' no implica inasistencia: "
            "puede faltar el registro."
        ),
    }
    return {
        "items": items,
        "verified_shifts": verified_shifts,
        "indicators": indicators,
        "attendance": attendance,
        "backed_by_activity": backed_by_activity,
    }


def build_experience(
    competencies: list[dict[str, Any]],
    backed_by_activity: dict[str, int],
    history_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Experiencia por actividad: lo declarado por el trabajador separado de lo respaldado por Yunta."""
    out: list[dict[str, Any]] = []
    for comp in competencies:
        code = str(comp["activity_code"])
        faenas = sorted(
            {i["faena_title"] for i in history_items if code in i["activities"] and i["assignment_state"] in {"CONFIRMADA", "ASISTIO"}}
        )
        out.append(
            {
                "activity_code": code,
                "crop_code": comp.get("crop_code"),
                "declared": {
                    "seasons": comp.get("seasons_declared"),
                    "years": comp.get("years_declared"),
                    "tasks": comp.get("tasks_description") or "",
                    "label": "Declarada por el trabajador; no validada.",
                },
                "backed_by_yunta": {
                    "shifts": int(backed_by_activity.get(code, 0)),
                    "faenas": faenas,
                },
                "backing_status": comp["backing_status"],
            }
        )
    return out
