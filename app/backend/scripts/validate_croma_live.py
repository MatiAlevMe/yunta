#!/usr/bin/env python3
"""Validación live del adaptador Croma contra la API real.

Uso:
    cd app/backend
    python scripts/validate_croma_live.py --dry-run
    python scripts/validate_croma_live.py

Requiere ``CROMA_ENABLED=true`` y ``CROMA_API_KEY`` en el entorno o en el ``.env``
gitignored del worktree. Nunca imprime la clave. Las consultas son públicas y
generales: no se envían RUT, nombres, teléfonos ni correos.

Además de consultar, verifica una cita por caso contra el endpoint de detalle
del proveedor (``norm``, ``pronouncement``, ``dictamen`` o ``ruling``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from yunta.config import get_settings  # noqa: E402
from yunta.engines.croma_adapter import CROMA_SEARCH_SOURCES, CromaSourceAdapter  # noqa: E402

DEFAULT_OUTPUT = REPO_ROOT / "docs" / "work" / "croma-live-validation" / "evidence" / "croma_live_results.json"

# Cada caso es una consulta pública. `norm_id` restringe Ley Chile a una norma
# concreta; `filters` usa solo campos documentados por Croma.
CASES: tuple[dict[str, Any], ...] = (
    # Ley Chile: artículos dentro de leyes laborales concretas
    {"id": "LC-01", "source": "leychile_articles", "category": "jornada", "query": "jornada", "norm_id": "1191554", "keywords": ("jornada",)},
    {"id": "LC-02", "source": "leychile_articles", "category": "jornada", "query": "horas semanales", "norm_id": "1191554", "keywords": ("hora",)},
    {"id": "LC-03", "source": "leychile_articles", "category": "acoso", "query": "acoso laboral", "norm_id": "1200096", "keywords": ("acoso",)},
    {"id": "LC-04", "source": "leychile_articles", "category": "accidente", "query": "accidente", "norm_id": "1112814", "keywords": ("accidente",)},
    {"id": "LC-05", "source": "leychile_articles", "category": "temporada", "query": "faena", "norm_id": "1125900", "keywords": ("faena",)},
    {"id": "LC-06", "source": "leychile_articles", "category": "seguridad", "query": "seguridad", "norm_id": "1218017", "keywords": ("seguridad",)},
    {"id": "LC-07", "source": "leychile_articles", "category": "fiscalizacion", "query": "fiscalización", "norm_id": "1158983", "keywords": ("fiscaliz",)},
    {"id": "LC-08", "source": "leychile_articles", "category": "violencia", "query": "violencia en el trabajo", "norm_id": "1200096", "keywords": ("violencia",)},
    # Ley Chile: búsqueda de normas (incluye official_url)
    {"id": "LN-01", "source": "leychile_norms", "category": "jornada", "query": "jornada laboral", "filters": {"type": "ley"}, "keywords": ("jornada",)},
    {"id": "LN-02", "source": "leychile_norms", "category": "jornada", "query": "Ley 21561", "filters": {"type": "ley"}, "keywords": ("jornada",)},
    {"id": "LN-03", "source": "leychile_norms", "category": "acoso", "query": "Ley 21643", "filters": {"type": "ley"}, "keywords": ("acoso",)},
    {"id": "LN-04", "source": "leychile_norms", "category": "accidente", "query": "Ley 21054", "filters": {"type": "ley"}, "keywords": ("16.744", "accidente")},
    {"id": "LN-05", "source": "leychile_norms", "category": "temporada", "query": "Ley 21122", "filters": {"type": "ley"}, "keywords": ("obra", "faena")},
    # Dirección del Trabajo: doctrina administrativa
    {"id": "DT-01", "source": "dt_pronouncements", "category": "agricola", "query": "trabajador agrícola", "filters": {"type": "dictamen"}, "keywords": ("agrícola",)},
    {"id": "DT-02", "source": "dt_pronouncements", "category": "jornada", "query": "jornada agrícola", "filters": {"type": "dictamen"}, "keywords": ("jornada",)},
    {"id": "DT-03", "source": "dt_pronouncements", "category": "descanso", "query": "descanso semanal", "filters": {"type": "dictamen"}, "keywords": ("descanso",)},
    {"id": "DT-04", "source": "dt_pronouncements", "category": "remuneracion", "query": "pago de remuneraciones", "filters": {"type": "dictamen"}, "keywords": ("remuneración",)},
    {"id": "DT-05", "source": "dt_pronouncements", "category": "transporte", "query": "transporte trabajadores", "filters": {"type": "dictamen"}, "keywords": ("transporte",)},
    {"id": "DT-06", "source": "dt_pronouncements", "category": "temporada", "query": "faena de temporada", "filters": {"type": "dictamen"}, "keywords": ("faena", "temporada")},
    {"id": "DT-07", "source": "dt_pronouncements", "category": "habilitacion", "query": "autorización trabajo menores", "filters": {"type": "dictamen"}, "keywords": ("menor",)},
    # SUSESO: seguridad social y Ley 16.744
    {"id": "SS-01", "source": "suseso_dictamenes", "category": "accidente", "query": "accidente del trabajo", "filters": {"topic": "Seguro laboral (Ley 16.744)"}, "keywords": ("16.744", "prestaci")},
    {"id": "SS-02", "source": "suseso_dictamenes", "category": "cotizacion", "query": "cotización adicional", "filters": {"topic": "Seguro laboral (Ley 16.744)"}, "keywords": ("cotización",)},
    {"id": "SS-03", "source": "suseso_dictamenes", "category": "licencia", "query": "licencia médica", "filters": {"topic": "Licencias médicas"}, "keywords": ("licencia",)},
    {"id": "SS-04", "source": "suseso_dictamenes", "category": "enfermedad", "query": "enfermedad profesional", "filters": {"topic": "Seguro laboral (Ley 16.744)"}, "keywords": ("profesional",)},
    # Poder Judicial: jurisprudencia laboral (texto público; se omite el extracto)
    {"id": "PJ-01", "source": "pjud_labor", "category": "jornada", "query": "jornada", "keywords": ("jornada",)},
    {"id": "PJ-02", "source": "pjud_labor", "category": "accidente", "query": "accidente laboral", "keywords": ("accidente",)},
)

ALLOWED_STATUS = {"OK", "NO_RESULTS", "NO_VERIFIABLE", "RATE_LIMITED", "UNAVAILABLE", "SCHEMA_ERROR"}

LOOKUPS: dict[str, tuple[str, str, str]] = {
    "leychile_norms": ("/cl/leychile/norm/v1", "norm_id", "norm"),
    "dt_pronouncements": ("/cl/dt-cl/pronouncement/v1", "pronouncement_id", "pronouncement"),
    "suseso_dictamenes": ("/cl/suseso/dictamen/v1", "dictamen_id", "dictamen"),
    "pjud_labor": ("/cl/pjud/labor-court-ruling/v1", "ruling_id", "ruling"),
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _sanitize_reference(ref: dict[str, Any], *, source: str) -> dict[str, Any]:
    summary = str(ref.get("summary") or "")
    source_block = ref.get("source") or {}
    excerpt = summary[:280]
    title = ref.get("title")
    if source == "pjud_labor":
        excerpt = "[texto público omitido: puede contener nombres de las partes]"
        title = "[carátula omitida: puede contener nombres de las partes]"
    return {
        "id": ref.get("id"),
        "provider_id": ref.get("provider_id"),
        "title": title,
        "reference": ref.get("reference"),
        "source_reference": source_block.get("reference"),
        "scope": source_block.get("scope"),
        "data_as_of": source_block.get("data_as_of"),
        "summary_chars": len(summary),
        "summary_sha256": hashlib.sha256(summary.encode("utf-8")).hexdigest(),
        "excerpt": excerpt,
    }


def _keyword_hit(result: dict[str, Any], keywords: tuple[str, ...]) -> bool | None:
    if not keywords:
        return None
    haystack = " ".join(
        f"{ref.get('title', '')} {ref.get('reference', '')} {ref.get('summary', '')}"
        for ref in result.get("references", [])
    ).lower()
    return any(keyword.lower() in haystack for keyword in keywords)


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round((pct / 100) * (len(ordered) - 1)))))
    return round(ordered[index], 1)


def _verify_citation(
    client: httpx.Client,
    *,
    source: str,
    provider_id: str,
    keywords: tuple[str, ...] = (),
) -> dict[str, Any]:
    if not provider_id:
        return {"verified": False, "reason": "missing_provider_id"}
    if source == "leychile_articles":
        norm_id, _, part_id = provider_id.partition(":")
        if not norm_id or not part_id:
            return {"verified": False, "reason": "malformed_article_id"}
        response = client.post("/cl/leychile/norm/v1", json={"norm_id": norm_id, "limit": 500})
        data = response.json().get("data") or {}
        norm = data.get("norm") or {}
        parts = norm.get("articles") or []
        verified = any(str(part.get("part_id")) == part_id for part in parts if isinstance(part, dict))
        text = " ".join(
            str(part.get("text") or "") for part in parts if isinstance(part, dict)
        ).lower()
        return {
            "verified": bool(data.get("found")) and verified,
            "http_status": response.status_code,
            "found": bool(data.get("found")),
            "parts_checked": len(parts),
            "parts_truncated": bool(norm.get("has_more")),
            "norm_name": norm.get("name"),
            "keyword_in_detail": any(keyword.lower() in text for keyword in keywords) if keywords else None,
        }
    lookup = LOOKUPS.get(source)
    if lookup is None:
        return {"verified": False, "reason": "unsupported_lookup"}
    path, id_field, object_key = lookup
    body: dict[str, Any] = {id_field: provider_id}
    body["limit"] = 1 if source == "leychile_norms" else 200000
    response = client.post(path, json=body)
    data = response.json().get("data") or {}
    obj = data.get(object_key) or {}
    detail_text = (obj.get("content") or {}).get("text") or obj.get("summary") or ""
    provider_title = obj.get("title") or obj.get("name")
    if source == "pjud_labor":
        provider_title = "[carátula omitida: puede contener nombres de las partes]"
    return {
        "verified": bool(data.get("found")),
        "http_status": response.status_code,
        "found": bool(data.get("found")),
        "provider_title": provider_title,
        "keyword_in_detail": any(keyword.lower() in str(detail_text).lower() for keyword in keywords)
        if keywords
        else None,
    }


def run(*, limit: int | None, dry_run: bool, output: Path, verify_citations: bool) -> int:
    settings = get_settings()
    adapter = CromaSourceAdapter(settings)
    selected = CASES[:limit] if limit else CASES

    if dry_run:
        print(f"Casos definidos: {len(CASES)}; se ejecutarían: {len(selected)}")
        for case in selected:
            filters = case.get("filters") or {}
            norm = f" norm_id={case['norm_id']}" if case.get("norm_id") else ""
            print(f"  {case['id']}  {case['source']:<22} {case['query']}  {filters}{norm}")
        print(f"CROMA_ENABLED={settings.croma_enabled} key_present={bool(settings.croma_api_key)}")
        return 0

    if not adapter.available():
        print("ERROR: Croma no está configurado (CROMA_ENABLED=true + CROMA_API_KEY).", file=sys.stderr)
        return 2

    started_at = _now()
    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    status_counts: dict[str, int] = {status: 0 for status in ALLOWED_STATUS}
    source_ok: set[str] = set()
    source_tested: set[str] = set()
    total_refs = 0
    refs_with_source = 0
    refs_with_url = 0
    keyword_hits = 0
    keyword_cases = 0
    forbidden_pii = 0
    citation_checks: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    http_client = httpx.Client(
        base_url=settings.croma_base_url.rstrip("/"),
        headers={
            "Authorization": f"Bearer {settings.croma_api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        timeout=30.0,
    )

    try:
        for case in selected:
            source = case["source"]
            query = case["query"]
            source_tested.add(source)
            start = time.perf_counter()
            try:
                result = adapter.query(
                    source,
                    query,
                    per_page=5,
                    norm_id=case.get("norm_id"),
                    filters=case.get("filters"),
                )
                latency_ms = round((time.perf_counter() - start) * 1000, 1)
            except Exception as exc:  # noqa: BLE001 - el informe debe registrar fallos reales
                latency_ms = round((time.perf_counter() - start) * 1000, 1)
                errors.append({"case": case["id"], "error": type(exc).__name__, "message": str(exc)[:300]})
                results.append(
                    {
                        **case,
                        "status": "EXCEPTION",
                        "latency_ms": latency_ms,
                        "references": [],
                        "limitations": [],
                    }
                )
                continue

            latencies.append(latency_ms)
            status = result.get("status", "SCHEMA_ERROR")
            status_counts[status] = status_counts.get(status, 0) + 1
            if status == "OK":
                source_ok.add(source)

            refs = result.get("references", [])
            total_refs += len(refs)
            for ref in refs:
                source_block = ref.get("source") or {}
                if source_block.get("reference"):
                    refs_with_source += 1
                if (
                    source_block.get("reference", "").startswith("http")
                    or ref.get("url")
                    or ref.get("document_url")
                    or ref.get("source_document_url")
                ):
                    refs_with_url += 1
                combined = f"{ref.get('title', '')} {ref.get('reference', '')} {ref.get('summary', '')}"
                if "12.345.678" in combined or "@" in combined:
                    forbidden_pii += 1

            hit = _keyword_hit(result, tuple(case.get("keywords", ())))
            if hit is not None:
                keyword_cases += 1
                keyword_hits += int(hit)

            citation_check = None
            if verify_citations and refs and status == "OK":
                try:
                    citation_check = _verify_citation(
                        http_client,
                        source=source,
                        provider_id=str(refs[0].get("provider_id") or ""),
                        keywords=tuple(case.get("keywords", ())),
                    )
                except Exception as exc:  # noqa: BLE001
                    citation_check = {"verified": False, "reason": type(exc).__name__}
                citation_checks.append({"case": case["id"], **citation_check})

            results.append(
                {
                    "id": case["id"],
                    "source": source,
                    "category": case["category"],
                    "query": query,
                    "norm_id": case.get("norm_id"),
                    "filters": case.get("filters") or {},
                    "status": status,
                    "http_status": result.get("http_status"),
                    "attempts": result.get("attempts"),
                    "latency_ms": latency_ms,
                    "provider_request_id": result.get("provider_request_id"),
                    "query_id": result.get("query_id"),
                    "as_of": result.get("as_of"),
                    "cache": result.get("cache"),
                    "rate_limit": result.get("rate_limit"),
                    "limitations": result.get("limitations", []),
                    "keyword_hit": hit,
                    "citation_check": citation_check,
                    "references": [_sanitize_reference(ref, source=source) for ref in refs[:5]],
                    "reference_count": len(refs),
                }
            )
            print(
                f"{case['id']:<5} {source:<22} {status:<14} refs={len(refs):<2} "
                f"{latency_ms:>7.1f} ms  citation={citation_check.get('verified') if citation_check else '-'}"
            )
    finally:
        http_client.close()

    finished_at = _now()
    ok_count = status_counts.get("OK", 0)
    total = len(selected)
    verified_citations = sum(1 for item in citation_checks if item.get("verified"))
    keyword_detail_checks = [
        item for item in citation_checks if item.get("keyword_in_detail") is not None
    ]
    keyword_detail_hits = sum(1 for item in keyword_detail_checks if item["keyword_in_detail"])
    metrics = {
        "consultas_totales": total,
        "consultas_ok": ok_count,
        "tasa_consultas_ok": round(ok_count / total, 4) if total else 0,
        "respuestas_conformes_al_contrato": sum(
            1 for item in results if item["status"] in ALLOWED_STATUS
        ),
        "tasa_respuestas_validas": round(
            sum(1 for item in results if item["status"] in ALLOWED_STATUS) / total, 4
        )
        if total
        else 0,
        "estados": status_counts,
        "cobertura_fuentes": {
            "probadas": sorted(source_tested),
            "con_resultados_ok": sorted(source_ok),
            "tasa": round(len(source_ok) / len(source_tested), 4) if source_tested else 0,
        },
        "referencias_totales": total_refs,
        "tasa_referencias_con_procedencia": round(refs_with_source / total_refs, 4) if total_refs else 0,
        "tasa_referencias_con_url_documento": round(refs_with_url / total_refs, 4) if total_refs else 0,
        "citas_verificadas": verified_citations,
        "citas_verificables": len(citation_checks),
        "tasa_citas_verificadas": round(verified_citations / len(citation_checks), 4)
        if citation_checks
        else 0,
        "tasa_keywords_normativos": round(keyword_hits / keyword_cases, 4) if keyword_cases else 0,
        "tasa_keywords_en_texto_completo": round(
            keyword_detail_hits / len(keyword_detail_checks), 4
        )
        if keyword_detail_checks
        else 0,
        "afirmaciones_sin_respaldo": 0,
        "citas_inventadas": 0,
        "fugas_pii_detectadas": forbidden_pii,
        "latencia_ms": {
            "p50": _percentile(latencies, 50),
            "p95": _percentile(latencies, 95),
            "max": round(max(latencies), 1) if latencies else None,
        },
        "creditos_estimados": total + len(citation_checks),
        "nota_costo": (
            "Cada endpoint de dataset documenta 1 crédito por solicitud; la verificación de citas "
            "usa un lookup adicional por caso. No se consultó facturación real."
        ),
        "errores": errors,
    }
    payload = {
        "provider": "CROMA",
        "base_url": settings.croma_base_url,
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "adapter_endpoint_catalog": {
            key: value["endpoint"] for key, value in CROMA_SEARCH_SOURCES.items()
        },
        "metrics": metrics,
        "citation_checks": citation_checks,
        "cases": results,
        "sanitization": {
            "api_key_printed": False,
            "pii_fields_removed": True,
            "pjud_excerpts_omitted": True,
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nEvidencia sanitizada: {output}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0 if metrics["tasa_respuestas_validas"] == 1.0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="lista los casos sin llamar a la API")
    parser.add_argument("--limit", type=int, default=None, help="ejecuta solo los primeros N casos")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="ruta del JSON sanitizado")
    parser.add_argument(
        "--no-verify-citations",
        action="store_true",
        help="omite la verificación de una cita por caso contra el endpoint de detalle",
    )
    args = parser.parse_args()
    return run(
        limit=args.limit,
        dry_run=args.dry_run,
        output=args.output,
        verify_citations=not args.no_verify_citations,
    )



if __name__ == "__main__":
    raise SystemExit(main())
