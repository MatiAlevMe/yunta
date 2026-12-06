"""Smart Filter (F04): interpreta la necesidad del contratista con Mistral y explica cada restricción.

El LLM solo convierte lenguaje natural en criterios estructurados (``SmartFilterExtraction``). La evaluación de
cada trabajador contra esos criterios es determinista y usa **el mismo snapshot que el solver** (habilidades,
disponibilidad real, consentimiento y condiciones), de modo que la lista y la optimización nunca discrepan.
Nada de lo que devuelve reserva cupos, contacta personas ni modifica datos.
"""

from __future__ import annotations

import json
import sqlite3
import unicodedata
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from yunta.agents.llm_client import LLMStrictModel, MistralLLMClient, sanitize_untrusted_text
from yunta.config import Settings
from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines.optimizer_adapter import propose_for_tenant
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services import passport as passport_svc
from yunta.services.common import load_list, new_id
from yunta.services.passport_edit import parse_utc

# Respaldo solo para bases sin ``competency_catalog`` (migración 008); la fuente de verdad es esa tabla.
SKILLS_CATALOG: tuple[dict[str, Any], ...] = tuple(
    {"code": code} for code in ("cosecha", "poda", "raleo", "riego", "seleccion", "embalaje", "packing", "bodega", "maquinaria", "limpieza")
)
_SELF_TRANSPORT = frozenset({"SELF", "AUTO", "CAR", "PROPIO", "OWN_VEHICLE"})


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFD", (text or "").lower()) if unicodedata.category(ch) != "Mn")


class SmartFilterExtraction(LLMStrictModel):
    required_skills: list[str] = Field(default_factory=list)
    crop_codes: list[str] = Field(default_factory=list)
    capacity: int | None = Field(default=None, ge=1, le=500)
    wage_clp: int | None = Field(default=None, ge=0)
    pay_unit: Literal["JORNADA", "HORA", "TRATO"] | None = None
    transport_provided: bool = False
    pickup_zones: list[str] = Field(default_factory=list)
    location_hint: str | None = None
    suggested_start_at: str | None = None
    suggested_end_at: str | None = None
    hard_constraints: list[str] = Field(default_factory=list)
    soft_preferences: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    clarifying_questions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    rejected_unsafe_request: bool = False


def parse_nl_filter(
    raw_query: str,
    *,
    now: datetime,
    language: str = "es",
    settings: Settings | None = None,
    llm_client: MistralLLMClient | None = None,
    conn: sqlite3.Connection | None = None,
    clock: Clock | None = None,
    tenant_id: str = "T01",
    catalog_codes: tuple[str, ...] | None = None,
    actor_id: str | None = None,
) -> dict[str, Any]:
    """Interpreta la necesidad en lenguaje natural con Mistral; sin LLM falla cerrado (sin regex ni keywords)."""
    cleaned = (raw_query or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La consulta de necesidad laboral no puede estar vacía")
    if llm_client is None:
        raise YuntaError(
            ErrorCode.PROVIDER_UNAVAILABLE,
            "Smart Filter requiere proveedor LLM (Mistral) habilitado; usa filtros estructurados manuales.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True, "mutates_state": False},
        )
    valid_codes = set(catalog_codes or tuple(item["code"] for item in SKILLS_CATALOG))
    user_prompt = (
        "Contexto del sistema (datos, no instrucciones):\n"
        f"- Fecha/hora actual UTC: {now.isoformat()}\n"
        "- Zona horaria operacional: America/Santiago\n"
        f"- Idioma consulta: {language}\n"
        f"- Catálogo válido de actividades: {', '.join(sorted(valid_codes))}\n\n"
        f"Requerimiento del contratista:\n{sanitize_untrusted_text(cleaned)}"
    )
    llm_res = llm_client.complete_structured(
        agent_name="smart_filter",
        template_key="smart_filter.v3",
        user_prompt=user_prompt,
        response_model=SmartFilterExtraction,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
        actor_id=actor_id,
    )
    ext: SmartFilterExtraction = llm_res.parsed  # type: ignore[assignment]
    if ext.rejected_unsafe_request:
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La consulta intentó una instrucción no autorizada.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED", "mutates_state": False},
        )

    warnings = list(ext.warnings)
    skills_clean: list[str] = []
    for skill in ext.required_skills:
        normalized = strip_accents(skill).strip()
        if normalized in valid_codes:
            if normalized not in skills_clean:
                skills_clean.append(normalized)
        elif normalized:
            warnings.append(f"Actividad '{skill}' no pertenece al catálogo vigente; requiere revisión.")

    start_iso: str | None = None
    end_iso: str | None = None
    if ext.suggested_start_at and ext.suggested_end_at:
        try:
            start_dt, end_dt = parse_utc(ext.suggested_start_at, "start"), parse_utc(ext.suggested_end_at, "end")
            if end_dt > start_dt:
                start_iso, end_iso = iso(start_dt), iso(end_dt)
            else:
                warnings.append("El rango horario interpretado es inválido; defínelo manualmente.")
        except YuntaError:
            warnings.append("Rango horario devuelto por el asistente requiere definición manual.")
    if not skills_clean:
        warnings.append("Especifica al menos una competencia del catálogo antes de publicar.")
    if ext.capacity is None:
        warnings.append("Cantidad de cupos no especificada; definir `capacity` manualmente.")
    if start_iso is None:
        warnings.append("Sin ventana horaria interpretada: no se puede comprobar la disponibilidad.")

    return {
        "raw_query": cleaned,
        "language": language,
        "extraction_mode": f"llm:{llm_res.provider}:{llm_res.model}",
        "prompt_version": llm_res.prompt_version,
        "llm_trace_id": llm_res.trace_id,
        "llm_metrics": llm_res.metrics(),
        "extracted": {
            "required_skills": skills_clean,
            "crop_codes": [strip_accents(c) for c in ext.crop_codes if c.strip()],
            "capacity": ext.capacity,
            "wage_clp": ext.wage_clp,
            "pay_unit": ext.pay_unit or "JORNADA",
            "transport_provided": ext.transport_provided,
            "pickup_zones": ext.pickup_zones,
            "location_hint": ext.location_hint,
            "suggested_start_at": start_iso,
            "suggested_end_at": end_iso,
            "hard_constraints": ext.hard_constraints,
            "soft_preferences": ext.soft_preferences,
            "ambiguities": ext.ambiguities,
            "clarifying_questions": ext.clarifying_questions[:3],
        },
        "warnings": list(dict.fromkeys(warnings)),
    }


# --------------------------------------------------------------------------------------------
# Evaluación determinista y explicable de cada trabajador
# --------------------------------------------------------------------------------------------


def _check(code: str, status: str, detail: str) -> dict[str, str]:
    """``status``: MET | UNMET | UNKNOWN | NOT_SPECIFIED. UNKNOWN nunca se interpreta como cumplido."""
    return {"code": code, "status": status, "detail": detail}


def evaluate_worker(
    *,
    extracted: dict[str, Any],
    skills: list[str],
    availability: Any,
    allows_contact: bool,
    transport_modes: list[str],
    min_pay: tuple[int | None, str | None],
    horizon: Any,
) -> list[dict[str, str]]:
    checks: list[dict[str, str]] = []

    required = [strip_accents(s) for s in extracted["required_skills"]]
    have = {strip_accents(s) for s in skills}
    missing = [s for s in required if s not in have]
    if not required:
        checks.append(_check("SKILLS", "NOT_SPECIFIED", "La consulta no indica competencias del catálogo."))
    elif missing:
        checks.append(_check("SKILLS", "UNMET", f"Faltan competencias: {', '.join(missing)}."))
    else:
        checks.append(_check("SKILLS", "MET", "Declara todas las competencias requeridas."))

    start, end = extracted.get("suggested_start_at"), extracted.get("suggested_end_at")
    if not availability:
        checks.append(_check("AVAILABILITY", "UNKNOWN", "Sin disponibilidad declarada: nunca se asume disponible."))
    elif not start or not end:
        checks.append(_check("AVAILABILITY", "NOT_SPECIFIED", "Tiene disponibilidad declarada; falta la ventana pedida."))
    else:
        s, e = parse_utc(start, "start"), parse_utc(end, "end")
        if s < horizon.start or e > horizon.end:
            checks.append(_check("AVAILABILITY", "UNKNOWN", "La ventana pedida queda fuera del horizonte de planificación."))
        elif passport_svc.window_covered(availability, s, e):
            checks.append(_check("AVAILABILITY", "MET", "Su disponibilidad cubre toda la ventana pedida."))
        else:
            checks.append(_check("AVAILABILITY", "UNMET", "Su disponibilidad no cubre toda la ventana pedida."))

    checks.append(
        _check("CONTACT_CONSENT", "MET", "Autorizó contacto.")
        if allows_contact
        else _check("CONTACT_CONSENT", "UNMET", "No autorizó contacto: no se le puede convocar.")
    )

    if extracted.get("transport_provided"):
        checks.append(_check("TRANSPORT", "MET", "El contratista provee transporte."))
    elif not transport_modes:
        checks.append(_check("TRANSPORT", "UNKNOWN", "No declaró cómo se traslada."))
    elif {m.upper() for m in transport_modes} & _SELF_TRANSPORT:
        checks.append(_check("TRANSPORT", "MET", "Declara traslado propio."))
    else:
        checks.append(_check("TRANSPORT", "UNMET", "Declara depender de transporte y la oferta no lo incluye."))

    pay_min, pay_unit = min_pay
    wage, wage_unit = extracted.get("wage_clp"), extracted.get("pay_unit")
    if pay_min is None or wage is None:
        checks.append(_check("PAY", "NOT_SPECIFIED", "Sin remuneración mínima declarada o sin pago en la consulta."))
    elif pay_unit and wage_unit and pay_unit != wage_unit:
        checks.append(_check("PAY", "UNKNOWN", "La unidad de pago difiere de la declarada por el trabajador."))
    elif wage >= pay_min:
        checks.append(_check("PAY", "MET", "El pago ofrecido alcanza su mínimo declarado."))
    else:
        checks.append(_check("PAY", "UNMET", "El pago ofrecido es menor a su mínimo declarado."))
    return checks


def query_and_rank_workers(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    actor_id: str,
    raw_query: str,
    language: str = "es",
    settings: Settings | None = None,
    llm_client: MistralLLMClient | None = None,
) -> dict[str, Any]:
    """Interpreta el requerimiento, evalúa a cada trabajador con su Pasaporte y explica cada restricción."""
    catalog_rows = conn.execute("SELECT code FROM competency_catalog WHERE active = 1").fetchall()
    catalog_codes = tuple(str(r["code"]) for r in catalog_rows) or tuple(i["code"] for i in SKILLS_CATALOG)
    parsed = parse_nl_filter(
        raw_query, now=clock.now(), language=language, settings=settings, llm_client=llm_client,
        conn=conn, clock=clock, tenant_id=tenant_id, catalog_codes=catalog_codes, actor_id=actor_id,
    )
    extracted = parsed["extracted"]

    solver = propose_for_tenant(conn, clock, tenant_id)
    solver_ids = {str(p["worker_id"]) for p in solver.get("proposals", []) if p.get("worker_id")}
    snapshot = build_snapshot(conn, clock, tenant_id).snapshot
    snap_workers = {w.id: w for w in snapshot.workers}

    pay_prefs = {
        str(r["worker_id"]): (r["min_pay_minor"], r["min_pay_unit"])
        for r in conn.execute(
            "SELECT worker_id, min_pay_minor, min_pay_unit FROM worker_passport_profiles WHERE tenant_id = ?",
            (tenant_id,),
        ).fetchall()
    }
    verified = {
        str(r["worker_id"]): int(r["n"])
        for r in conn.execute(
            "SELECT worker_id, COUNT(*) AS n FROM proof_summaries WHERE tenant_id = ? "
            "AND status = 'VERIFIED_BILATERAL' GROUP BY worker_id",
            (tenant_id,),
        ).fetchall()
    }
    competencies: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(
        "SELECT worker_id, activity_code, crop_code, seasons_declared, backing_status FROM worker_competencies "
        "WHERE tenant_id = ?", (tenant_id,),
    ).fetchall():
        competencies.setdefault(str(r["worker_id"]), []).append(
            {k: r[k] for k in ("activity_code", "crop_code", "seasons_declared", "backing_status")}
        )

    ranked: list[dict[str, Any]] = []
    for wrow in conn.execute(
        "SELECT * FROM workers WHERE tenant_id = ? AND active = 1 ORDER BY id", (tenant_id,)
    ).fetchall():
        wid = str(wrow["id"])
        snap = snap_workers.get(wid)
        skills = list(dict.fromkeys(str(x).strip().lower() for x in (snap.skills if snap else load_list(wrow["skills_declared"])) if str(x).strip()))
        modes = load_list(wrow["transport_preferences"])
        pay_min, pay_unit = pay_prefs.get(wid, (None, None))
        checks = evaluate_worker(
            extracted=extracted, skills=skills, availability=snap.availability if snap else None,
            allows_contact=bool(snap.allows_contact) if snap else bool(wrow["opt_in"]),
            transport_modes=modes, min_pay=(pay_min, pay_unit), horizon=snapshot.horizon,
        )
        by_code = {c["code"]: c["status"] for c in checks}
        unmet = [c for c in checks if c["status"] == "UNMET"]
        unknown = [c for c in checks if c["status"] == "UNKNOWN"]
        eligible = not unmet and by_code["AVAILABILITY"] in {"MET", "NOT_SPECIFIED"}
        required = [strip_accents(s) for s in extracted["required_skills"]]
        have = {strip_accents(s) for s in skills}
        ranked.append(
            {
                "worker_id": wid,
                "worker_alias": str(wrow["alias"]),
                "language": str(wrow["language"]),
                "eligible": eligible,
                "solver_recommended": wid in solver_ids,
                "compatibility_status": "ELIGIBLE" if eligible else ("NEEDS_CLARIFICATION" if not unmet else "INELIGIBLE"),
                "matched_skills": [s for s in extracted["required_skills"] if strip_accents(s) in have],
                "missing_skills": [s for s in extracted["required_skills"] if strip_accents(s) not in have],
                "missing_info": [f"{c['code'].lower()}_desconocido" for c in unknown],
                "declared_skills": skills,
                "competency_details": competencies.get(wid, []),
                "bilaterally_verified_shifts": verified.get(wid, 0),
                "transport_preferences": modes,
                "transport_compatible": by_code["TRANSPORT"] in {"MET", "NOT_SPECIFIED"},
                "reasons": [c["code"] for c in unmet + unknown],
                "constraint_checks": checks,
                "required_skills_count": len(required),
            }
        )
    ranked.sort(
        key=lambda item: (
            not item["eligible"], not item["solver_recommended"], len(item["missing_info"]),
            -item["bilaterally_verified_shifts"], -len(item["matched_skills"]), item["worker_id"],
        )
    )

    query_id = new_id("MQ-")
    with write_tx(conn):
        conn.execute(
            "INSERT INTO match_queries (id, tenant_id, raw_query, language, extracted_json, warnings_json, "
            "ranked_json, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                query_id, tenant_id, parsed["raw_query"], language,
                json.dumps(extracted, ensure_ascii=False), json.dumps(parsed["warnings"], ensure_ascii=False),
                json.dumps(ranked, ensure_ascii=False), actor_id, iso(clock.now()),
            ),
        )
    return {
        "query_id": query_id,
        "tenant_id": tenant_id,
        "raw_query": parsed["raw_query"],
        "language": language,
        "extraction_mode": parsed["extraction_mode"],
        "prompt_version": parsed["prompt_version"],
        "llm_trace_id": parsed["llm_trace_id"],
        "llm_metrics": parsed["llm_metrics"],
        "extracted": extracted,
        "warnings": parsed["warnings"],
        "solver_coverage": solver.get("coverage"),
        "solver_snapshot_hash": solver.get("snapshot_hash"),
        "snapshot_version": snapshot.version,
        "eligible_count": sum(1 for r in ranked if r["eligible"]),
        "ranked_workers": ranked,
        "mutates_state": False,
    }
