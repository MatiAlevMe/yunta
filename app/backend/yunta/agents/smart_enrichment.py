"""Smart Enrichment (F08): detecta brechas que limitan cobertura, pregunta, actualiza y reoptimiza."""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.engines.optimizer_adapter import propose_for_tenant
from yunta.engines.what_if_adapter import diagnose_tenant
from yunta.services.common import emit, load_list, load_worker, new_id


def create_enrichment_plan(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str | None = None,
) -> dict[str, Any]:
    """Detecta información desconocida o faltante que restringe la cobertura F05 y formula preguntas."""
    diag = diagnose_tenant(conn, clock, tenant_id)
    workers = conn.execute(
        "SELECT id, alias, language, skills_declared, transport_preferences FROM workers "
        "WHERE tenant_id = ? AND active = 1 ORDER BY id",
        (tenant_id,),
    ).fetchall()
    faenas = conn.execute(
        "SELECT id, title, required_skills FROM faenas WHERE tenant_id = ? AND status = 'PUBLISHED' ORDER BY start_at, id",
        (tenant_id,),
    ).fetchall()
    if faena_id:
        faenas = [f for f in faenas if str(f["id"]) == faena_id]

    gaps: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []

    required_union: list[str] = []
    for frow in faenas:
        for sk in load_list(frow["required_skills"]):
            if sk not in required_union:
                required_union.append(sk)

    for wrow in workers:
        wid = str(wrow["id"])
        lang = str(wrow["language"] or "es")
        skills = load_list(wrow["skills_declared"])
        transport = load_list(wrow["transport_preferences"])
        avail_cnt = conn.execute(
            "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
            (tenant_id, wid),
        ).fetchone()[0]

        if avail_cnt == 0:
            gaps.append({"worker_id": wid, "kind": "MISSING_AVAILABILITY", "impact": "Disponibilidad inferida por horizonte"})
            questions.append(
                {
                    "id": f"Q-AV-{wid}",
                    "worker_id": wid,
                    "field": "availability_windows",
                    "language": lang,
                    "prompt": (
                        "Ki jou ou disponib semèn sa a?"
                        if lang == "ht"
                        else f"¿Qué días de esta semana tiene disponibilidad confirmada {wrow['alias']}?"
                    ),
                }
            )
        if not transport:
            gaps.append({"worker_id": wid, "kind": "UNKNOWN_TRANSPORT", "impact": "Restringe asignación a rutas compartidas"})
            questions.append(
                {
                    "id": f"Q-TR-{wid}",
                    "worker_id": wid,
                    "field": "transport_preferences",
                    "language": lang,
                    "prompt": (
                        "Èske ou bezwen bis oswa ou gen pwòp transpò?"
                        if lang == "ht"
                        else f"¿Requiere bus de acercamiento o traslado propio {wrow['alias']}?"
                    ),
                }
            )
        missing_for_faenas = [sk for sk in required_union if sk not in skills]
        if missing_for_faenas and len(gaps) < 12:
            gaps.append(
                {
                    "worker_id": wid,
                    "kind": "MISSING_SKILLS",
                    "missing_skills": missing_for_faenas,
                    "impact": "Excluido de faenas que exigen esa habilidad",
                }
            )
            questions.append(
                {
                    "id": f"Q-SK-{wid}",
                    "worker_id": wid,
                    "field": "skills",
                    "suggested_values": missing_for_faenas,
                    "language": lang,
                    "prompt": (
                        f"Èske {wrow['alias']} konn travay nan {', '.join(missing_for_faenas)}?"
                        if lang == "ht"
                        else f"¿Cuenta {wrow['alias']} con experiencia verificable en {', '.join(missing_for_faenas)}?"
                    ),
                }
            )

    baseline_coverage = diag.get("baseline", {}).get("coverage", 0)
    plan_id = new_id("ENR-")
    now_iso = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            "INSERT INTO enrichment_plans (id, tenant_id, faena_id, snapshot_hash, gaps_json, "
            "questions_json, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?, ?)",
            (
                plan_id,
                tenant_id,
                faena_id,
                str(diag.get("base_snapshot_hash", "")),
                json.dumps(gaps, ensure_ascii=False),
                json.dumps(questions, ensure_ascii=False),
                now_iso,
                now_iso,
            ),
        )

    return {
        "plan_id": plan_id,
        "tenant_id": tenant_id,
        "faena_id": faena_id,
        "snapshot_hash": diag.get("base_snapshot_hash"),
        "baseline_coverage": baseline_coverage,
        "diagnostics": diag.get("diagnostics", []),
        "gaps": gaps,
        "questions": questions,
        "status": "OPEN",
        "mutates_state": False,
    }


def apply_enrichment_answer(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    plan_id: str,
    worker_id: str,
    actor_id: str,
    approve: bool,
    skills_add: list[str] | None = None,
    transport_add: list[str] | None = None,
    available_next_days: int | None = None,
) -> dict[str, Any]:
    """Aplica datos autorizados tras respuesta del trabajador/operador y reoptimiza F05."""
    if not approve:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Se requiere autorización explícita (`approve=true`) para guardar datos de enriquecimiento.",
        )
    plan_row = conn.execute(
        "SELECT * FROM enrichment_plans WHERE id = ? AND tenant_id = ?",
        (plan_id, tenant_id),
    ).fetchone()
    if plan_row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Plan de enriquecimiento no encontrado", {"plan_id": plan_id})

    before = propose_for_tenant(conn, clock, tenant_id)
    wrow = load_worker(conn, worker_id, tenant_id)
    now_iso = iso(clock.now())
    skills = list(dict.fromkeys([*load_list(wrow["skills_declared"]), *(skills_add or [])]))
    transport = list(dict.fromkeys([*load_list(wrow["transport_preferences"]), *(transport_add or [])]))
    new_version = int(wrow["profile_version"]) + 1

    with write_tx(conn):
        conn.execute(
            "UPDATE workers SET skills_declared = ?, transport_preferences = ?, profile_version = ?, "
            "updated_at = ? WHERE id = ? AND tenant_id = ?",
            (
                json.dumps(skills, ensure_ascii=False),
                json.dumps(transport, ensure_ascii=False),
                new_version,
                now_iso,
                worker_id,
                tenant_id,
            ),
        )
        evt_id = emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_version,
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
            data={"source": "smart_enrichment", "plan_id": plan_id},
        )
        if available_next_days and available_next_days > 0:
            for offset in range(1, min(available_next_days, 14) + 1):
                day_start = (clock.now() + timedelta(days=offset)).replace(
                    hour=8, minute=0, second=0, microsecond=0
                )
                day_end = day_start.replace(hour=18, minute=0)
                conn.execute(
                    "INSERT INTO worker_availability (id, tenant_id, worker_id, start_at, end_at, "
                    "state, source_event_id, confirmed_at) VALUES (?, ?, ?, ?, ?, 'AVAILABLE', ?, ?)",
                    (
                        new_id("AV-"),
                        tenant_id,
                        worker_id,
                        iso(day_start),
                        iso(day_end),
                        evt_id,
                        now_iso,
                    ),
                )

    after = propose_for_tenant(conn, clock, tenant_id)
    patch_record = {
        "worker_id": worker_id,
        "skills_add": skills_add or [],
        "transport_add": transport_add or [],
        "available_next_days": available_next_days or 0,
    }
    with write_tx(conn):
        conn.execute(
            "UPDATE enrichment_plans SET status = 'REOPTIMIZED', answer_patch_json = ?, "
            "reoptimized_json = ?, updated_at = ? WHERE id = ?",
            (
                json.dumps(patch_record, ensure_ascii=False),
                json.dumps(after, ensure_ascii=False),
                now_iso,
                plan_id,
            ),
        )

    return {
        "plan_id": plan_id,
        "status": "REOPTIMIZED",
        "worker_id": worker_id,
        "profile_version": new_version,
        "coverage_before": before["coverage"],
        "coverage_after": after["coverage"],
        "coverage_delta": after["coverage"] - before["coverage"],
        "reoptimized": after,
        "mutates_state": True,
    }
