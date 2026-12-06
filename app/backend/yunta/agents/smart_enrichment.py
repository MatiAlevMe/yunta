"""Smart Enrichment (F08): detecta brechas en snapshot F05, formula preguntas LLM, confirma y reoptimiza."""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from typing import Any

from pydantic import BaseModel, Field

from yunta.agents.llm_client import MistralLLMClient, sanitize_untrusted_text
from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.engines.optimizer_adapter import propose_for_tenant
from yunta.engines.what_if_adapter import diagnose_tenant
from yunta.services import passport as passport_svc
from yunta.services.common import emit, load_list, load_worker, new_id


class EnrichmentQuestionLLM(BaseModel):
    id: str
    worker_id: str
    field: str
    language: str = "es"
    prompt: str
    suggested_values: list[str] = Field(default_factory=list)


class SmartEnrichmentPlanLLM(BaseModel):
    questions: list[EnrichmentQuestionLLM] = Field(default_factory=list)


class SmartEnrichmentDeltaExplanation(BaseModel):
    explanation: str


def create_enrichment_plan(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str | None = None,
    llm_client: MistralLLMClient | None = None,
) -> dict[str, Any]:
    """Identifica brechas desconocidas en F05 y formula preguntas contextuales vía Mistral LLM."""
    if llm_client is None:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Smart Enrichment requiere proveedor LLM (Mistral) habilitado para formular preguntas contextuales.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
        )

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

    required_union: list[str] = []
    for frow in faenas:
        for sk in load_list(frow["required_skills"]):
            if sk not in required_union:
                required_union.append(sk)

    gaps: list[dict[str, Any]] = []
    for wrow in workers:
        wid = str(wrow["id"])
        lang = "ht" if str(wrow["language"] or "").startswith("ht") else "es"
        skills = load_list(wrow["skills_declared"])
        transport = load_list(wrow["transport_preferences"])
        avail_cnt = conn.execute(
            "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
            (tenant_id, wid),
        ).fetchone()[0]
        if int(avail_cnt) == 0:
            gaps.append(
                {
                    "id": f"Q-AV-{wid}",
                    "worker_id": wid,
                    "alias": str(wrow["alias"]),
                    "language": lang,
                    "field": "availability_windows",
                    "kind": "UNKNOWN_AVAILABILITY",
                    "impact": "Excluido del optimizador por disponibilidad desconocida",
                }
            )
        if not transport:
            gaps.append(
                {
                    "id": f"Q-TR-{wid}",
                    "worker_id": wid,
                    "alias": str(wrow["alias"]),
                    "language": lang,
                    "field": "transport_preferences",
                    "kind": "UNKNOWN_TRANSPORT",
                    "impact": "No puede asignarse a buses compartidos sin preferencia",
                }
            )
        missing_for_faenas = [sk for sk in required_union if sk not in skills]
        if missing_for_faenas and len(gaps) < 12:
            gaps.append(
                {
                    "id": f"Q-SK-{wid}",
                    "worker_id": wid,
                    "alias": str(wrow["alias"]),
                    "language": lang,
                    "field": "skills",
                    "kind": "MISSING_SKILLS",
                    "suggested_values": missing_for_faenas,
                    "impact": "Excluido de faenas que requieren esas competencias",
                }
            )

    llm_prompt = (
        f"Contexto del diagnóstico F05:\n"
        f"- Cobertura baseline: {diag.get('baseline', {}).get('coverage', 0)}\n"
        f"- Brechas detectadas (máximo 6 prioritarias): {json.dumps(gaps[:6], ensure_ascii=False)}\n"
        "Genera preguntas breves, respetuosas y contextuales en el idioma (`es` o `ht`) de cada trabajador, "
        "manteniendo exactamente los `id`, `worker_id` y `field` indicados."
    )
    llm_res = llm_client.complete_structured(
        agent_name="smart_enrichment_plan",
        template_key="smart_enrichment.v2",
        user_prompt=llm_prompt,
        response_model=SmartEnrichmentPlanLLM,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
    )
    parsed_plan: SmartEnrichmentPlanLLM = llm_res.parsed  # type: ignore[assignment]
    questions = [q.model_dump() for q in parsed_plan.questions]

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
        "llm_trace_id": llm_res.trace_id,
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
    llm_client: MistralLLMClient | None = None,
) -> dict[str, Any]:
    """Aplica datos confirmados al Pasaporte, reoptimiza F05 y explica el cambio obtenido."""
    if not approve:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Se requiere confirmación explícita (`approve=true`) para guardar datos de enriquecimiento.",
        )
    plan_row = conn.execute(
        "SELECT * FROM enrichment_plans WHERE id = ? AND tenant_id = ?",
        (plan_id, tenant_id),
    ).fetchone()
    if plan_row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Plan de enriquecimiento no encontrado", {"plan_id": plan_id})

    before = propose_for_tenant(conn, clock, tenant_id)
    now_iso = iso(clock.now())

    for sk in skills_add or []:
        passport_svc.upsert_worker_competency(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            activity_code=sk,
            tasks_description="Confirmado vía Smart Enrichment",
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
        )

    if available_next_days and available_next_days > 0:
        for offset in range(1, min(available_next_days, 14) + 1):
            day_start = (clock.now() + timedelta(days=offset)).replace(hour=8, minute=0, second=0, microsecond=0)
            day_end = day_start.replace(hour=18, minute=0)
            passport_svc.add_availability_rule(
                conn,
                clock,
                tenant_id=tenant_id,
                worker_id=worker_id,
                rule_kind="EXACT",
                start_at=iso(day_start),
                end_at=iso(day_end),
                is_hard_constraint=True,
                reason=f"Smart Enrichment plan {plan_id}",
            )

    wrow = load_worker(conn, worker_id, tenant_id)
    if transport_add:
        updated_tr = list(dict.fromkeys([*load_list(wrow["transport_preferences"]), *transport_add]))
        passport_svc.update_passport_profile(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            expected_profile_version=int(wrow["profile_version"]),
            changes={"transport_preferences": updated_tr},
            actor_type=ActorType.CONTRACTOR,
            actor_id=actor_id,
        )

    wrow_final = load_worker(conn, worker_id, tenant_id)
    after = propose_for_tenant(conn, clock, tenant_id)
    delta = int(after["coverage"] or 0) - int(before["coverage"] or 0)

    change_explanation = (
        f"Cobertura F05 cambió de {before['coverage']} a {after['coverage']} (delta {delta:+d}) tras confirmar actualización de {worker_id}."
    )
    if llm_client is not None and llm_client.available():
        try:
            exp_res = llm_client.complete_structured(
                agent_name="smart_enrichment_explain",
                template_key="what_if_explain.v1",
                user_prompt=sanitize_untrusted_text(
                    f"Trabajador={worker_id}; cobertura_antes={before['coverage']}; cobertura_despues={after['coverage']}; delta={delta}"
                ),
                response_model=SmartEnrichmentDeltaExplanation,
                conn=conn,
                clock=clock,
                tenant_id=tenant_id,
            )
            change_explanation = exp_res.parsed.explanation  # type: ignore[attr-defined]
        except YuntaError:
            pass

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
        "profile_version": int(wrow_final["profile_version"]),
        "coverage_before": before["coverage"],
        "coverage_after": after["coverage"],
        "coverage_delta": delta,
        "explanation": change_explanation,
        "reoptimized": after,
        "mutates_state": True,
    }
