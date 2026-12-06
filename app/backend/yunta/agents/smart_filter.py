"""Catálogo de competencias y Smart Filter (F04): interpretación contextual vía Mistral LLM + optimizador F05."""

from __future__ import annotations

import json
import sqlite3
import unicodedata
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from yunta.agents.llm_client import MistralLLMClient, sanitize_untrusted_text
from yunta.config import Settings
from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.domain import policy
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.engines.optimizer_adapter import propose_for_tenant
from yunta.services.common import load_list, new_id

SKILLS_CATALOG: tuple[dict[str, Any], ...] = (
    {"code": "cosecha", "label_es": "Cosecha manual / frutal", "label_ht": "Rekòlt fwi / agrikòl", "aliases": ("cosecha", "fruta", "cereza", "uva", "manzana", "arandano", "rekòlt")},
    {"code": "poda", "label_es": "Poda de frutales / temporada", "label_ht": "Tay pyebwa", "aliases": ("poda", "podar", "tijera", "durazno", "tay")},
    {"code": "raleo", "label_es": "Raleo de fruta / brotes", "label_ht": "Klèsi fwi", "aliases": ("raleo", "ralear", "desbrote")},
    {"code": "riego", "label_es": "Riego y fertirriego", "label_ht": "Wozaj / irigasyon", "aliases": ("riego", "riego tecnificado", "goteo", "wozaj", "irigasyon")},
    {"code": "seleccion", "label_es": "Selección en línea / predio", "label_ht": "Triyaj fwi", "aliases": ("seleccion", "calibrado", "triyaj")},
    {"code": "embalaje", "label_es": "Embalaje y etiquetado", "label_ht": "Anbalaj ak etikèt", "aliases": ("embalaje", "cajas", "etiquetado")},
    {"code": "packing", "label_es": "Packing y línea de proceso", "label_ht": "Anbalaj paking", "aliases": ("packing", "embalaje", "anbalaj")},
    {"code": "bodega", "label_es": "Bodega y carga / descarga", "label_ht": "Depo ak chajman", "aliases": ("bodega", "carga", "descarga", "pallet", "depo")},
    {"code": "maquinaria", "label_es": "Manejo de tractor y maquinaria", "label_ht": "Traktè ak machin", "aliases": ("tractor", "maquinaria", "traktè")},
    {"code": "limpieza", "label_es": "Limpieza de terreno / predio", "label_ht": "Netwayaj teren", "aliases": ("limpieza", "aseo", "netwayaj")},
)


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", (text or "").lower()) if unicodedata.category(ch) != "Mn"
    )


class SmartFilterExtraction(BaseModel):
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
) -> dict[str, Any]:
    """Interpreta necesidad laboral en lenguaje natural vía Mistral LLM (sin fallback regex/keywords)."""
    cleaned = (raw_query or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La consulta de necesidad laboral no puede estar vacía")
    if llm_client is None:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Smart Filter requiere proveedor LLM (Mistral) habilitado; usa filtros estructurados manuales.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
        )

    valid_codes = set(catalog_codes or tuple(item["code"] for item in SKILLS_CATALOG))
    user_prompt = (
        f"Contexto del sistema:\n"
        f"- Fecha/hora actual UTC: {now.isoformat()}\n"
        f"- Zona horaria operacional: America/Santiago\n"
        f"- Idioma consulta: {language}\n"
        f"- Catálogo válido de actividades: {', '.join(sorted(valid_codes))}\n\n"
        f"Requerimiento del contratista:\n{sanitize_untrusted_text(cleaned)}"
    )
    llm_res = llm_client.complete_structured(
        agent_name="smart_filter",
        template_key="smart_filter.v2",
        user_prompt=user_prompt,
        response_model=SmartFilterExtraction,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
    )
    ext: SmartFilterExtraction = llm_res.parsed  # type: ignore[assignment]
    if ext.rejected_unsafe_request:
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La consulta intentó una instrucción no autorizada.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED"},
        )

    skills_clean: list[str] = []
    warnings = list(ext.warnings)
    for sk in ext.required_skills:
        norm_sk = strip_accents(sk).strip()
        if norm_sk in valid_codes:
            if norm_sk not in skills_clean:
                skills_clean.append(norm_sk)
        elif norm_sk:
            warnings.append(f"Actividad '{sk}' no pertenece al catálogo vigente; requiere revisión.")

    # Validación determinista de ventana temporal (no inventar fechas inválidas)
    start_iso: str | None = None
    end_iso: str | None = None
    if ext.suggested_start_at and ext.suggested_end_at:
        try:
            sdt = policy.parse(ext.suggested_start_at)
            edt = policy.parse(ext.suggested_end_at)
            if edt > sdt:
                start_iso = sdt.isoformat()
                end_iso = edt.isoformat()
        except Exception:
            warnings.append("Rango horario devuelto por LLM requiere definición manual.")

    if not skills_clean:
        warnings.append("Especifica al menos una competencia del catálogo antes de publicar.")
    if ext.capacity is None:
        warnings.append("Cantidad de cupos no especificada; definir `capacity` manualmente.")

    return {
        "raw_query": cleaned,
        "language": language,
        "extraction_mode": f"llm:{llm_res.provider}:{llm_res.model}",
        "prompt_version": llm_res.prompt_version,
        "llm_trace_id": llm_res.trace_id,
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
        },
        "warnings": list(dict.fromkeys(warnings)),
    }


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
    """Interpreta requerimiento vía LLM, evalúa compatibilidad y conecta con snapshot F05."""
    cat_rows = conn.execute("SELECT code FROM competency_catalog WHERE active = 1").fetchall()
    catalog_codes = tuple(str(r["code"]) for r in cat_rows) or tuple(i["code"] for i in SKILLS_CATALOG)

    parsed = parse_nl_filter(
        raw_query,
        now=clock.now(),
        language=language,
        settings=settings,
        llm_client=llm_client,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
        catalog_codes=catalog_codes,
    )
    required_skills: list[str] = parsed["extracted"]["required_skills"]

    solver_rec = propose_for_tenant(conn, clock, tenant_id)
    solver_worker_ids = {
        str(p["worker_id"]) for p in solver_rec.get("proposals", []) if p.get("worker_id")
    }

    workers = conn.execute(
        "SELECT * FROM workers WHERE tenant_id = ? AND active = 1 ORDER BY id",
        (tenant_id,),
    ).fetchall()

    ranked: list[dict[str, Any]] = []
    for wrow in workers:
        wid = str(wrow["id"])
        w_skills = load_list(wrow["skills_declared"])
        w_skills_norm = [strip_accents(s) for s in w_skills]
        w_transport = load_list(wrow["transport_preferences"])

        avail_cnt = int(
            conn.execute(
                "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
                (tenant_id, wid),
            ).fetchone()[0]
        )
        backed_rows = conn.execute(
            "SELECT activity_code, crop_code, seasons_declared, backing_status FROM worker_competencies "
            "WHERE tenant_id = ? AND worker_id = ?",
            (tenant_id, wid),
        ).fetchall()
        verified_shifts = int(
            conn.execute(
                "SELECT COUNT(*) FROM proof_summaries WHERE tenant_id = ? AND worker_id = ? AND status = 'VERIFIED_BILATERAL'",
                (tenant_id, wid),
            ).fetchone()[0]
        )

        compat = evaluate(
            worker_skills=w_skills_norm,
            required_skills=[strip_accents(s) for s in required_skills],
            worker_profile_version=int(wrow["profile_version"]),
            faena_version=1,
        )
        matched = [s for s in required_skills if strip_accents(s) in w_skills_norm]
        missing_skills = [s for s in required_skills if strip_accents(s) not in w_skills_norm]

        missing_info: list[str] = []
        if avail_cnt == 0:
            missing_info.append("disponibilidad_desconocida")
        if not w_transport:
            missing_info.append("transporte_no_declarado")
        if not w_skills:
            missing_info.append("competencias_sin_declarar")

        transport_match = not parsed["extracted"]["transport_provided"] or bool(w_transport)
        has_known_availability = avail_cnt > 0
        eligible = (
            compat.status is CompatibilityStatus.ELIGIBLE
            and has_known_availability
        )
        reasons = list(compat.reasons)
        if not has_known_availability:
            reasons.append("DISPONIBILIDAD_DESCONOCIDA")

        ranked.append(
            {
                "worker_id": wid,
                "worker_alias": str(wrow["alias"]),
                "language": str(wrow["language"]),
                "eligible": eligible,
                "solver_recommended": wid in solver_worker_ids,
                "compatibility_status": "ELIGIBLE" if eligible else compat.status.value,
                "matched_skills": matched,
                "missing_skills": missing_skills,
                "missing_info": missing_info,
                "declared_skills": w_skills,
                "competency_details": [dict(r) for r in backed_rows],
                "bilaterally_verified_shifts": verified_shifts,
                "transport_preferences": w_transport,
                "transport_compatible": transport_match,
                "reasons": reasons,
            }
        )

    ranked.sort(
        key=lambda item: (
            not item["eligible"],
            not item["solver_recommended"],
            not item["transport_compatible"],
            -item["bilaterally_verified_shifts"],
            -len(item["matched_skills"]),
            item["worker_id"],
        )
    )

    qid = new_id("MQ-")
    now_iso = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            "INSERT INTO match_queries (id, tenant_id, raw_query, language, extracted_json, "
            "warnings_json, ranked_json, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                qid,
                tenant_id,
                parsed["raw_query"],
                language,
                json.dumps(parsed["extracted"], ensure_ascii=False),
                json.dumps(parsed["warnings"], ensure_ascii=False),
                json.dumps(ranked, ensure_ascii=False),
                actor_id,
                now_iso,
            ),
        )

    return {
        "query_id": qid,
        "tenant_id": tenant_id,
        "raw_query": parsed["raw_query"],
        "language": language,
        "extraction_mode": parsed["extraction_mode"],
        "prompt_version": parsed["prompt_version"],
        "llm_trace_id": parsed["llm_trace_id"],
        "extracted": parsed["extracted"],
        "warnings": parsed["warnings"],
        "solver_coverage": solver_rec.get("coverage"),
        "solver_snapshot_hash": solver_rec.get("snapshot_hash"),
        "eligible_count": sum(1 for r in ranked if r["eligible"]),
        "ranked_workers": ranked,
        "mutates_state": False,
    }
