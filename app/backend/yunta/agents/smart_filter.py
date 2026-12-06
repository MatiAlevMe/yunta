"""Catálogo de habilidades y Smart Filter (F04): parsing NL es/ht y ranking explicable."""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any

from yunta.config import Settings
from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.services.common import load_list, new_id

SKILLS_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "code": "cosecha",
        "label_es": "Cosecha manual / frutal",
        "label_ht": "Rekòlt fwi / agrikòl",
        "aliases": ("cosecha", "fruta", "cereza", "uva", "manzana", "arandano", "rekòlt", "rekolt"),
    },
    {
        "code": "poda",
        "label_es": "Poda de temporada",
        "label_ht": "Tay pyebwa",
        "aliases": ("poda", "podar", "tijera", "tay", "koupe branch"),
    },
    {
        "code": "riego",
        "label_es": "Riego y fertirriego",
        "label_ht": "Wozaj / irigasyon",
        "aliases": ("riego", "riego tecnificado", "goteo", "wozaj", "irigasyon"),
    },
    {
        "code": "packing",
        "label_es": "Packing y embalaje",
        "label_ht": "Anbalaj",
        "aliases": ("packing", "embalaje", "seleccion", "caja", "anbalaj"),
    },
    {
        "code": "bodega",
        "label_es": "Bodega y carga",
        "label_ht": "Depo ak chajman",
        "aliases": ("bodega", "carga", "descarga", "pallet", "depo"),
    },
    {
        "code": "tractor",
        "label_es": "Maquinaria y tractor",
        "label_ht": "Traktè / machin",
        "aliases": ("tractor", "maquinaria", "traktè", "trakte"),
    },
    {
        "code": "limpieza",
        "label_es": "Limpieza industrial / terreno",
        "label_ht": "Netwayaj",
        "aliases": ("limpieza", "aseo", "netwayaj"),
    },
)


def strip_accents(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(ch) != "Mn"
    )


def extract_skills_from_text(text: str) -> list[str]:
    norm = strip_accents(text or "")
    found: list[str] = []
    for entry in SKILLS_CATALOG:
        if any(strip_accents(alias) in norm for alias in entry["aliases"]):
            found.append(entry["code"])
    return found


def parse_nl_filter(
    raw_query: str,
    *,
    now: datetime,
    language: str = "es",
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Extrae condiciones laborales desde lenguaje natural sin inventar términos faltantes."""
    cleaned = (raw_query or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La consulta de necesidad laboral no puede estar vacía")

    norm = strip_accents(cleaned)
    skills = extract_skills_from_text(cleaned)

    # Cupos / vacantes
    capacity = None
    cap_match = re.search(
        r"\b(\d{1,3})\s*(?:trabajador(?:es)?|persona(?:s)?|jornalero(?:s)?|cupo(?:s)?|operario(?:s)?|moun)\b",
        norm,
    )
    if cap_match:
        capacity = int(cap_match.group(1))
    else:
        num_match = re.search(r"(?:necesito|busco|requiero|bezwen)\s+(\d{1,3})\b", norm)
        if num_match:
            capacity = int(num_match.group(1))

    # Pago / CLP
    wage_clp = None
    wage_match = re.search(r"\$?\s*(\d{2,3}(?:[.,]\d{3})+|\d{5,6})\b", norm)
    if wage_match:
        wage_clp = int(wage_match.group(1).replace(".", "").replace(",", ""))

    # Transporte / zonas mencionadas
    transport_needed = any(
        kw in norm for kw in ("bus", "van", "acercamiento", "transporte", "movilizacion", "retiro", "bis")
    )
    zone_match = re.search(
        r"(?:en|zona|sector|desde|nan)\s+([a-z0-9\s]{3,28}?)(?:[,.;]|\s+(?:con|para|el|por|a\s+\$)|$)",
        norm,
    )
    location_hint = zone_match.group(1).strip().title() if zone_match else None

    # Horario básico
    day_offset = 1
    if "hoy" in norm or "jodia" in norm:
        day_offset = 0
    elif "pasado manana" in norm:
        day_offset = 2
    base_day = (now.astimezone(timezone.utc) + timedelta(days=day_offset)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )
    start_hour, end_hour = 8, 17
    hour_match = re.search(r"\b(\d{1,2})(?::00)?\s*(?:a|hasta|-)\s*(\d{1,2})(?::00)?\b", norm)
    if hour_match:
        sh, eh = int(hour_match.group(1)), int(hour_match.group(2))
        if 0 <= sh < eh <= 23:
            start_hour, end_hour = sh, eh
    suggested_start = base_day.replace(hour=start_hour)
    suggested_end = base_day.replace(hour=end_hour)

    warnings: list[str] = []
    if not skills:
        warnings.append("No se detectó una habilidad del catálogo; especifica oficio antes de publicar.")
    if capacity is None:
        warnings.append("Cantidad de cupos no especificada; confirma `capacity` manualmente.")
    if wage_clp is None:
        warnings.append("Remuneración diaria no detectada; define monto claro antes de convocar.")
    if not location_hint:
        warnings.append("Zona o punto de encuentro no indicado explícitamente.")

    # No existe extractor LLM en el repositorio: la extracción es siempre determinista. Si la bandera
    # está activa se informa, en lugar de declarar una asistencia que no ocurre (ADR 0007).
    extraction_mode = "deterministic_parser"
    if settings and settings.llm_enabled and settings.llm_api_key:
        warnings.append(
            "LLM_ENABLED está activo, pero el extractor LLM no está implementado; "
            "se usó el parser determinista."
        )

    return {
        "raw_query": cleaned,
        "language": language,
        "extraction_mode": extraction_mode,
        "extracted": {
            "required_skills": skills,
            "capacity": capacity,
            "wage_clp": wage_clp,
            "transport_provided": transport_needed,
            "location_hint": location_hint,
            "suggested_start_at": suggested_start.isoformat(),
            "suggested_end_at": suggested_end.isoformat(),
        },
        "warnings": warnings,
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
) -> dict[str, Any]:
    """Parsea necesidad en NL, evalúa trabajadores compatibles del tenant y guarda trazabilidad."""
    parsed = parse_nl_filter(raw_query, now=clock.now(), language=language, settings=settings)
    required_skills: list[str] = parsed["extracted"]["required_skills"]

    workers = conn.execute(
        "SELECT * FROM workers WHERE tenant_id = ? AND active = 1 ORDER BY id",
        (tenant_id,),
    ).fetchall()

    ranked: list[dict[str, Any]] = []
    for wrow in workers:
        w_skills = load_list(wrow["skills_declared"])
        w_skills_norm = [strip_accents(s) for s in w_skills]
        w_transport = load_list(wrow["transport_preferences"])
        compat = evaluate(
            worker_skills=w_skills_norm,
            required_skills=[strip_accents(s) for s in required_skills],
            worker_profile_version=int(wrow["profile_version"]),
            faena_version=1,
        )
        matched = [s for s in required_skills if strip_accents(s) in w_skills_norm]
        missing = [s for s in required_skills if strip_accents(s) not in w_skills_norm]
        transport_match = not parsed["extracted"]["transport_provided"] or bool(w_transport)
        eligible = compat.status is CompatibilityStatus.ELIGIBLE
        ranked.append(
            {
                "worker_id": str(wrow["id"]),
                "worker_alias": str(wrow["alias"]),
                "language": str(wrow["language"]),
                "eligible": eligible,
                "compatibility_status": compat.status.value,
                "matched_skills": matched,
                "missing_skills": missing,
                "declared_skills": w_skills,
                "transport_preferences": w_transport,
                "transport_compatible": transport_match,
                "reasons": list(compat.reasons),
            }
        )

    ranked.sort(
        key=lambda item: (
            not item["eligible"],
            not item["transport_compatible"],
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
        "extracted": parsed["extracted"],
        "warnings": parsed["warnings"],
        "eligible_count": sum(1 for r in ranked if r["eligible"]),
        "ranked_workers": ranked,
        "mutates_state": False,
    }
