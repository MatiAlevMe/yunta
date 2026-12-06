"""Adaptador ``SourcePort`` auténtico para Croma Ley Chile (`api.croma.run`)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import httpx

from yunta.config import Settings
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.extensions import CONTRACT_VERSION, ExtensionManifest
from yunta.contracts.ports import Capability
from yunta.engines import ensure_optimization_on_path

ensure_optimization_on_path()

from yunta_confianza import NormativeQuery, normalize_croma_response  # noqa: E402

CROMA_MANIFEST = ExtensionManifest(
    extension_id="yunta.croma_normative",
    version="1.0.0",
    capability=Capability.SOURCE,
    contract_version=CONTRACT_VERSION,
    description="Adaptador contextual normativo Croma (solo lectura pública, sin PII).",
    enabled=False,
)

_PII_PATTERNS = (
    re.compile(r"\b\d{1,2}(?:\.?\d{3}){2}-[\dkK]\b"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?:\+?56)?\s?9\s?\d{4}[\s-]?\d{4}\b"),
)


def _contains_pii(text: str) -> bool:
    return any(pattern.search(text) is not None for pattern in _PII_PATTERNS)


def _parse_croma_timestamp(raw: Any, fallback: datetime) -> datetime:
    if isinstance(raw, str) and raw.strip():
        try:
            dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return fallback


class CromaSourceAdapter:
    """Adaptador ``SourcePort`` auténtico para Croma Ley Chile (`api.croma.run`, fail-closed sin clave)."""

    capability = Capability.SOURCE

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout_seconds: float = 5.0,
    ) -> None:
        self._croma_flag = bool(settings.croma_enabled)
        self._api_key = settings.croma_api_key
        self._enabled = bool(settings.croma_enabled and settings.croma_api_key)
        self._base_url = settings.croma_base_url.rstrip("/")
        self._transport = transport
        self._timeout_seconds = timeout_seconds

    def available(self) -> bool:
        return self._enabled

    def query_normative(
        self,
        reference: str,
        *,
        jurisdiction: str = "cl",
        per_page: int = 5,
    ) -> dict[str, Any]:
        """Consulta Ley Chile en `POST {base_url}/cl/leychile/articles-search/v1` sin enviar PII."""
        cleaned = (reference or "").strip()
        if not cleaned:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "La consulta normativa no puede estar vacía")
        if _contains_pii(cleaned):
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Consulta rechazada localmente: no envíes RUT, correos ni teléfonos a proveedores normativos.",
                {"reason_code": "PII_BLOCKED"},
            )
        if not self._enabled:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Fuente normativa Croma deshabilitada (CROMA_ENABLED=false o sin CROMA_API_KEY)",
                {"capability": Capability.SOURCE.value},
            )

        now = datetime.now(timezone.utc)
        norm_query = NormativeQuery(jurisdiction=jurisdiction, query=cleaned, as_of=now)
        url = f"{self._base_url}/cl/leychile/articles-search/v1"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        body = {"query": cleaned, "per_page": max(1, min(int(per_page), 10))}

        try:
            with httpx.Client(timeout=self._timeout_seconds, transport=self._transport) as client:
                resp = client.post(url, headers=headers, json=body)
        except httpx.TimeoutException:
            norm = normalize_croma_response(
                {"status": "UNAVAILABLE", "limitations": ["provider_timeout"]},
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)
        except httpx.RequestError:
            norm = normalize_croma_response(
                {"status": "UNAVAILABLE", "limitations": ["provider_network_error"]},
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

        req_id = resp.headers.get("x-request-id") or resp.headers.get("request-id")
        if resp.status_code in (401, 403):
            norm = normalize_croma_response(
                {
                    "status": "UNAVAILABLE",
                    "provider_request_id": req_id,
                    "limitations": ["provider_unauthorized_check_croma_api_key"],
                },
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)
        if resp.status_code == 429:
            norm = normalize_croma_response(
                {
                    "status": "RATE_LIMITED",
                    "provider_request_id": req_id,
                    "limitations": ["provider_rate_limited"],
                },
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)
        if resp.status_code >= 400:
            norm = normalize_croma_response(
                {
                    "status": "UNAVAILABLE",
                    "provider_request_id": req_id,
                    "limitations": [f"provider_http_{resp.status_code}"],
                },
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

        try:
            raw_json = resp.json()
        except ValueError:
            norm = normalize_croma_response(
                {"status": "SCHEMA_ERROR", "provider_request_id": req_id, "limitations": ["invalid_json"]},
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

        items = None
        if isinstance(raw_json, dict):
            for key in ("results", "articles", "items", "data"):
                val = raw_json.get(key)
                if isinstance(val, list):
                    items = val
                    break
        if items is None:
            norm = normalize_croma_response(
                {
                    "status": "SCHEMA_ERROR",
                    "provider_request_id": req_id,
                    "limitations": ["unexpected_croma_payload_shape"],
                },
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

        if not items:
            norm = normalize_croma_response(
                {
                    "status": "NO_RESULTS",
                    "references": [],
                    "provider_request_id": req_id,
                    "limitations": ["no_normative_matches"],
                },
                query=norm_query,
                retrieved_at=now,
            )
            return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

        mapped_refs: list[dict[str, Any]] = []
        for idx, item in enumerate(items[:10]):
            if not isinstance(item, dict):
                continue
            raw_id = str(item.get("article_id") or item.get("id") or f"REF-{idx + 1}")
            law_num = str(item.get("norm_number") or item.get("law_number") or item.get("id_norma") or "").strip()
            art_num = str(item.get("article_number") or item.get("articulo") or "").strip()
            title = str(
                item.get("norm_title")
                or item.get("title")
                or item.get("titulo")
                or (f"Norma {law_num}" if law_num else "Referencia normativa Ley Chile")
            ).strip()
            reference_label = str(
                item.get("citation")
                or item.get("reference")
                or (" ".join(part for part in (f"Ley {law_num}" if law_num else "", f"Art. {art_num}" if art_num else "")).strip())
                or title
            )
            summary_text = str(
                item.get("text")
                or item.get("snippet")
                or item.get("summary")
                or item.get("contenido")
                or ""
            ).strip()
            if not summary_text:
                continue
            as_of_dt = _parse_croma_timestamp(
                item.get("version_date") or item.get("updated_at") or item.get("as_of"),
                now,
            )
            norm_id_clean = re.sub(r"[^A-Z0-9_-]", "-", f"CROMA-{raw_id}".upper())[:60]
            src_id_clean = re.sub(r"[^A-Z0-9_-]", "-", f"SRC-{law_num or idx + 1}".upper())[:60]
            mapped_refs.append(
                {
                    "id": norm_id_clean if len(norm_id_clean) >= 2 else f"CROMA-{idx + 1}",
                    "source_id": src_id_clean if len(src_id_clean) >= 2 else f"SRC-{idx + 1}",
                    "title": title,
                    "reference": reference_label,
                    "summary": summary_text[:800],
                    "as_of": as_of_dt,
                }
            )

        norm = normalize_croma_response(
            {
                "status": "OK" if mapped_refs else "NO_VERIFIABLE",
                "references": mapped_refs,
                "provider_request_id": req_id,
                "limitations": ["normative_context_only_not_identity_verification"],
            },
            query=norm_query,
            retrieved_at=now,
        )
        return self._serialize_response(norm, jurisdiction=jurisdiction, query_text=cleaned)

    def _serialize_response(self, norm, *, jurisdiction: str, query_text: str) -> dict[str, Any]:
        return {
            "provider": "CROMA",
            "jurisdiction": jurisdiction,
            "query": query_text,
            "status": norm.status,
            "provider_request_id": norm.provider_request_id,
            "limitations": list(norm.limitations),
            "references": [
                {
                    "id": ref.id,
                    "title": ref.title,
                    "reference": ref.reference,
                    "summary": ref.summary,
                    "source": {
                        "id": ref.source.id,
                        "provider": ref.source.provider,
                        "title": ref.source.title,
                        "reference": ref.source.reference,
                        "provenance": ref.source.provenance,
                        "retrieved_at": ref.source.retrieved_at.isoformat(),
                        "data_as_of": ref.source.data_as_of.isoformat() if ref.source.data_as_of else None,
                        "scope": ref.source.scope,
                    },
                }
                for ref in norm.references
            ],
            "note": "Referencia normativa informativa Ley Chile/BCN; no reemplaza verificación documental ni asesoría legal.",
        }

    def capability_report(self, *, verify_provider: bool = False) -> dict[str, Any]:
        report: dict[str, Any] = {
            "provider": "CROMA",
            "base_url": self._base_url,
            "endpoint": "/cl/leychile/articles-search/v1",
            "enabled": self._croma_flag,
            "key_present": bool(self._api_key),
            "available": self._enabled,
            "probe_executed": False,
            "probe_status": "NOT_RUN",
        }
        if verify_provider and self._enabled:
            res = self.query_normative("jornada agricola descanso", per_page=1)
            report["probe_executed"] = True
            report["probe_status"] = res["status"]
        elif verify_provider and not self._enabled:
            report["probe_status"] = "MISSING_CONFIGURATION"
        return report

    def fetch(self, reference: str) -> dict[str, Any]:
        return self.query_normative(reference)
