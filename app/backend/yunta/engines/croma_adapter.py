"""Adaptador ``SourcePort`` auténtico para Croma (Ley Chile y fuentes laborales).

Contrato verificado contra ``https://docs.usercroma.com`` el 2026-12-06:

- Todos los endpoints son ``POST`` JSON sobre ``https://api.croma.run``.
- Autenticación ``Authorization: Bearer <CROMA_API_KEY>``.
- Las respuestas exitosas envuelven el contenido en ``{"data": ...}``.
- Los endpoints de dataset incluyen ``as_of`` y ``results[]``; los lookup
  incluyen ``found`` y el objeto consultado.
- Los errores usan ``{"error": {"type", "code", "message", ...}}`` y códigos
  HTTP 400/401/402/403/404/410/429/5xx.

El adaptador no inventa capacidades: solo lee fuentes públicas y devuelve
referencias citables. No verifica identidad, habilitación laboral ni registros
oficiales de personas; esa limitación viaja en cada respuesta.
"""

from __future__ import annotations

import re
import time
import uuid
from datetime import date, datetime, timezone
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
    version="2.0.0",
    capability=Capability.SOURCE,
    contract_version=CONTRACT_VERSION,
    description="Adaptador contextual normativo Croma (solo lectura pública, sin PII).",
    enabled=False,
)

# Fuentes de dataset oficialmente documentadas y útiles para el motor de confianza.
# No se incluyen endpoints de identidad porque Croma no ofrece registros de identidad
# ni habilitación laboral de personas en Chile.
CROMA_SEARCH_SOURCES: dict[str, dict[str, str]] = {
    "leychile_articles": {
        "endpoint": "/cl/leychile/articles-search/v1",
        "label": "Ley Chile — búsqueda de artículos",
        "scope": "normativa",
    },
    "leychile_norms": {
        "endpoint": "/cl/leychile/norms-search/v1",
        "label": "Ley Chile — búsqueda de normas",
        "scope": "normativa",
    },
    "dt_pronouncements": {
        "endpoint": "/cl/dt-cl/pronouncements-search/v1",
        "label": "Dirección del Trabajo — dictámenes y ordinarios",
        "scope": "doctrina_administrativa_laboral",
    },
    "suseso_dictamenes": {
        "endpoint": "/cl/suseso/dictamenes-search/v1",
        "label": "SUSESO — dictámenes de seguridad social",
        "scope": "seguridad_social_laboral",
    },
    "pjud_labor": {
        "endpoint": "/cl/pjud/labor-court-rulings-search/v1",
        "label": "Poder Judicial — sentencias laborales",
        "scope": "jurisprudencia_laboral",
    },
}

CROMA_LOOKUP_SOURCES: dict[str, dict[str, str]] = {
    "leychile_norm": {
        "endpoint": "/cl/leychile/norm/v1",
        "id_field": "norm_id",
        "object_key": "norm",
        "label": "Ley Chile — norma completa",
    },
    "dt_pronouncement": {
        "endpoint": "/cl/dt-cl/pronouncement/v1",
        "id_field": "pronouncement_id",
        "object_key": "pronouncement",
        "label": "Dirección del Trabajo — pronunciamiento completo",
    },
    "suseso_dictamen": {
        "endpoint": "/cl/suseso/dictamen/v1",
        "id_field": "dictamen_id",
        "object_key": "dictamen",
        "label": "SUSESO — dictamen completo",
    },
    "pjud_labor_ruling": {
        "endpoint": "/cl/pjud/labor-court-ruling/v1",
        "id_field": "ruling_id",
        "object_key": "ruling",
        "label": "Poder Judicial — sentencia laboral completa",
    },
}

_PII_PATTERNS = (
    re.compile(r"\b\d{1,2}(?:\.?\d{3}){2}-[\dkK]\b"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"(?:\+?56)?\s?9\s?\d{4}[\s-]?\d{4}\b"),
)

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")

_MAX_QUERY_CHARS = 300
_SOURCE_LIMITATIONS = ("normative_context_only_not_identity_verification",)


def _contains_pii(text: str) -> bool:
    return any(pattern.search(text) is not None for pattern in _PII_PATTERNS)


def _clean_query(reference: str) -> str:
    cleaned = _CONTROL_CHARS.sub(" ", reference or "")
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La consulta normativa no puede estar vacía")
    if len(cleaned) > _MAX_QUERY_CHARS:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            f"La consulta normativa supera {_MAX_QUERY_CHARS} caracteres",
            {"reason_code": "QUERY_TOO_LONG"},
        )
    if _contains_pii(cleaned):
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Consulta rechazada localmente: no envíes RUT, correos ni teléfonos a proveedores normativos.",
            {"reason_code": "PII_BLOCKED"},
        )
    return cleaned


def _parse_croma_timestamp(raw: Any, fallback: datetime) -> datetime:
    if isinstance(raw, datetime):
        return raw.astimezone(timezone.utc) if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    if isinstance(raw, date):
        return datetime(raw.year, raw.month, raw.day, tzinfo=timezone.utc)
    if isinstance(raw, str) and raw.strip():
        value = raw.strip()
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                parsed_date = date.fromisoformat(value)
                return datetime(parsed_date.year, parsed_date.month, parsed_date.day, tzinfo=timezone.utc)
            except ValueError:
                pass
    return fallback


def _technical_id(value: str, *, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9_-]", "-", str(value or "").upper()).strip("-")
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    if not cleaned or not cleaned[0].isalpha():
        cleaned = f"X-{cleaned}" if cleaned else fallback
    cleaned = cleaned[:64].rstrip("-")
    return cleaned if len(cleaned) >= 2 else fallback


def _clean_text(value: Any, *, limit: int = 800) -> str:
    text = _WHITESPACE.sub(" ", str(value or "")).strip()
    return text[:limit]


def _first_text(item: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _unwrap(payload: Any) -> dict[str, Any] | None:
    """Croma envuelve el contenido en ``data``; acepta también respuestas planas de pruebas."""
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if isinstance(data, dict):
        return data
    return payload


def _results_from(envelope: dict[str, Any]) -> list[Any] | None:
    for key in ("results", "articles", "items"):
        value = envelope.get(key)
        if isinstance(value, list):
            return value
    data = envelope.get("data")
    if isinstance(data, list):
        return data
    return None


class CromaSourceAdapter:
    """Adaptador ``SourcePort`` para Croma, fail-closed sin clave y sin PII."""

    capability = Capability.SOURCE

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout_seconds: float = 8.0,
        max_attempts: int = 2,
        retry_backoff_seconds: float = 0.2,
    ) -> None:
        self._croma_flag = bool(settings.croma_enabled)
        self._api_key = settings.croma_api_key
        self._enabled = bool(settings.croma_enabled and settings.croma_api_key)
        self._base_url = settings.croma_base_url.rstrip("/")
        self._transport = transport
        self._timeout_seconds = timeout_seconds
        self._max_attempts = max(1, int(max_attempts))
        self._retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))

    def available(self) -> bool:
        return self._enabled

    # ------------------------------------------------------------------ HTTP

    def _post(
        self,
        endpoint: str,
        body: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{endpoint}"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Idempotency-Key": idempotency_key,
        }
        last_network_error: str | None = None
        for attempt in range(1, self._max_attempts + 1):
            try:
                with httpx.Client(timeout=self._timeout_seconds, transport=self._transport) as client:
                    resp = client.post(url, headers=headers, json=body)
            except httpx.TimeoutException:
                last_network_error = "provider_timeout"
            except httpx.RequestError:
                last_network_error = "provider_network_error"
            else:
                if resp.status_code >= 500 and attempt < self._max_attempts:
                    time.sleep(self._retry_backoff_seconds * attempt)
                    continue
                return {
                    "response": resp,
                    "attempts": attempt,
                    "network_error": None,
                }
            if attempt < self._max_attempts:
                time.sleep(self._retry_backoff_seconds * attempt)
        return {"response": None, "attempts": attempt, "network_error": last_network_error}

    # --------------------------------------------------------------- mapping

    def _reference(
        self,
        *,
        raw_id: str,
        source_id: str,
        title: str,
        citation: str,
        summary: str,
        as_of: datetime,
        scope: str,
        url: str | None = None,
        document_url: str | None = None,
        source_url: str | None = None,
        source_reference: str | None = None,
        provider_id: str | None = None,
        version: str = "",
    ) -> dict[str, Any] | None:
        clean_summary = _clean_text(summary)
        clean_title = _clean_text(title, limit=300)
        clean_citation = _clean_text(citation, limit=500)
        if not clean_summary or not clean_title or not clean_citation:
            return None
        return {
            "id": _technical_id(f"CROMA-{raw_id}", fallback="CROMA-REF"),
            "provider_id": str(provider_id or raw_id)[:120],
            "source_id": _technical_id(source_id, fallback="SRC-CROMA"),
            "title": clean_title,
            "reference": clean_citation,
            "source_reference": source_reference or url or document_url or source_url or clean_citation,
            "summary": clean_summary,
            "as_of": as_of,
            "url": url,
            "document_url": document_url,
            "source_document_url": source_url,
            "scope": scope,
            "version": version,
        }

    def _map_article(self, item: dict[str, Any], *, index: int, fallback_as_of: datetime) -> dict[str, Any] | None:
        norm_id = _first_text(item, ("norm_id", "id_norma", "norm_number", "law_number"))
        part_id = _first_text(item, ("part_id", "article_id", "id"))
        norm_name = _first_text(item, ("norm_name", "norm_title", "titulo", "title"))
        kind = _first_text(item, ("kind",)) or "Artículo"
        name = _first_text(item, ("name", "article_number", "articulo"))
        heading = _first_text(item, ("heading",))
        text = _first_text(item, ("text", "snippet", "summary", "contenido"))
        summary = text
        if heading and heading not in summary:
            summary = f"{heading}. {summary}" if summary else heading
        if not norm_name:
            norm_name = "Ley Chile"
        citation = _first_text(item, ("citation", "reference"))
        if not citation:
            citation = f"{norm_name}, {kind} {name}".strip()
        title = norm_name
        as_of = _parse_croma_timestamp(
            item.get("version_date") or item.get("updated_at") or item.get("as_of"),
            fallback_as_of,
        )
        scope = f"Ley Chile; norm_id={norm_id or 'desconocido'}; part_id={part_id or index}"
        url = _first_text(item, ("official_url", "source_document_url")) or None
        return self._reference(
            raw_id=f"{norm_id or index}-{part_id or index}",
            source_id=f"SRC-CROMA-LC-{norm_id or index}",
            title=title,
            citation=citation,
            summary=summary,
            as_of=as_of,
            scope=scope,
            url=url,
            document_url=_first_text(item, ("document_url",)) or None,
            source_reference=None if url else f"LeyChile:{norm_id or index}:{part_id or index}",
            provider_id=f"{norm_id or index}:{part_id or index}",
            version=_first_text(item, ("version_date", "version_kind")),
        )

    def _map_norm(self, item: dict[str, Any], *, index: int, fallback_as_of: datetime) -> dict[str, Any] | None:
        norm_id = _first_text(item, ("norm_id", "id"))
        name = _first_text(item, ("name", "title", "norm_title")) or f"Norma {norm_id or index}"
        title = _first_text(item, ("title",))
        heading = f"{name} — {title}" if title and title != name else name
        summary = _first_text(item, ("summary",)) or title or name
        as_of = _parse_croma_timestamp(
            item.get("current_version_date") or item.get("publication_date") or item.get("as_of"),
            fallback_as_of,
        )
        status = "derogada" if item.get("repealed") else "vigente"
        scope = (
            f"Ley Chile; norm_id={norm_id or index}; tipo={_first_text(item, ('type',)) or 'desconocido'}; "
            f"estado={status}"
        )
        return self._reference(
            raw_id=norm_id or f"NORM-{index}",
            source_id=f"SRC-CROMA-LC-{norm_id or index}",
            title=heading,
            citation=_first_text(item, ("official_url", "source_document_url")) or f"LeyChile:{norm_id or index}",
            summary=summary,
            as_of=as_of,
            scope=scope,
            url=_first_text(item, ("official_url", "source_document_url")) or None,
            document_url=_first_text(item, ("document_url",)) or None,
            provider_id=norm_id or f"NORM-{index}",
            version=_first_text(item, ("version_kind", "current_version_date")),
        )

    def _map_dt(self, item: dict[str, Any], *, index: int, fallback_as_of: datetime) -> dict[str, Any] | None:
        raw_id = _first_text(item, ("id",)) or f"DT-{index}"
        title = _first_text(item, ("title",)) or f"Pronunciamiento DT {raw_id}"
        summary = _first_text(item, ("summary", "action", "background"))
        if not summary:
            for section in _as_list(item.get("sections")):
                if isinstance(section, dict):
                    summary = _first_text(section, ("text",))
                    if summary:
                        break
        if not summary:
            summary = _first_text(item, ("legal_sources",))
        as_of = _parse_croma_timestamp(item.get("issued_at") or item.get("as_of"), fallback_as_of)
        number = _first_text(item, ("number",))
        citation = (
            _first_text(item, ("document_url", "source_document_url"))
            or f"DT:{raw_id}"
        )
        scope = (
            f"Dirección del Trabajo; id={raw_id}; tipo={_first_text(item, ('type',)) or 'desconocido'}; "
            f"número={number or 's/n'}"
        )
        return self._reference(
            raw_id=f"DT-{raw_id}",
            source_id=f"SRC-CROMA-DT-{raw_id}",
            title=title,
            citation=citation,
            summary=summary,
            as_of=as_of,
            scope=scope,
            document_url=_first_text(item, ("document_url",)) or None,
            source_url=_first_text(item, ("source_document_url",)) or None,
            provider_id=raw_id,
            version=_first_text(item, ("issued_at",)),
        )

    def _map_suseso(self, item: dict[str, Any], *, index: int, fallback_as_of: datetime) -> dict[str, Any] | None:
        raw_id = _first_text(item, ("id",)) or f"SUSESO-{index}"
        title = _first_text(item, ("title",)) or f"Dictamen SUSESO {raw_id}"
        summary = _first_text(item, ("summary", "action", "criterion"))
        if not summary:
            summary = _first_text(item, ("legal_sources",))
        as_of = _parse_croma_timestamp(item.get("issued_date") or item.get("as_of"), fallback_as_of)
        number = _first_text(item, ("number",))
        citation = _first_text(item, ("official_url", "document_url", "source_document_url")) or f"SUSESO:{raw_id}"
        scope = f"SUSESO; id={raw_id}; número={number or 's/n'}"
        return self._reference(
            raw_id=f"SUSESO-{raw_id}",
            source_id=f"SRC-CROMA-SUSESO-{raw_id}",
            title=title,
            citation=citation,
            summary=summary,
            as_of=as_of,
            scope=scope,
            url=_first_text(item, ("official_url",)) or None,
            document_url=_first_text(item, ("document_url",)) or None,
            source_url=_first_text(item, ("source_document_url",)) or None,
            provider_id=raw_id,
            version=_first_text(item, ("issued_date",)),
        )

    def _map_pjud(self, item: dict[str, Any], *, index: int, fallback_as_of: datetime) -> dict[str, Any] | None:
        raw_id = _first_text(item, ("id",)) or f"PJUD-{index}"
        case_number = _first_text(item, ("case_number",))
        title = _first_text(item, ("case_title", "citation")) or case_number or f"Sentencia laboral {raw_id}"
        summary = _first_text(item, ("outcome", "excerpt", "decision"))
        if not summary:
            summary = " ".join(
                str(value) for value in _as_list(item.get("matters")) if isinstance(value, str)
            ).strip()
        as_of = _parse_croma_timestamp(item.get("ruling_date") or item.get("as_of"), fallback_as_of)
        citation = _first_text(item, ("citation",)) or case_number or f"PJud:{raw_id}"
        scope = (
            f"Poder Judicial; id={raw_id}; rol={case_number or 's/n'}; "
            f"tribunal={_first_text(item, ('court',)) or 'desconocido'}"
        )
        return self._reference(
            raw_id=f"PJUD-{raw_id}",
            source_id=f"SRC-CROMA-PJUD-{raw_id}",
            title=title,
            citation=citation,
            summary=summary,
            as_of=as_of,
            scope=scope,
            document_url=_first_text(item, ("document_url",)) or None,
            source_url=_first_text(item, ("source_document_url",)) or None,
            provider_id=raw_id,
            version=_first_text(item, ("ruling_date",)),
        )

    def _map_items(
        self,
        source: str,
        items: list[Any],
        *,
        fallback_as_of: datetime,
    ) -> list[dict[str, Any]]:
        mapper = {
            "leychile_articles": self._map_article,
            "leychile_norms": self._map_norm,
            "dt_pronouncements": self._map_dt,
            "suseso_dictamenes": self._map_suseso,
            "pjud_labor": self._map_pjud,
        }[source]
        mapped: list[dict[str, Any]] = []
        for index, item in enumerate(items[:10]):
            if not isinstance(item, dict):
                continue
            reference = mapper(item, index=index, fallback_as_of=fallback_as_of)
            if reference is not None:
                mapped.append(reference)
        return mapped

    # -------------------------------------------------------------- response

    def _serialize_response(
        self,
        norm,
        *,
        source: str,
        jurisdiction: str,
        query_text: str,
        endpoint: str,
        retrieved_at: datetime,
        http_status: int | None = None,
        attempts: int | None = None,
        cache: str | None = None,
        rate_limit: dict[str, Any] | None = None,
        query_id: str | None = None,
        as_of: datetime | None = None,
        page: dict[str, Any] | None = None,
        raw_references: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        raw_by_id = {item["id"]: item for item in (raw_references or ())}
        return {
            "provider": "CROMA",
            "source": source,
            "endpoint": endpoint,
            "jurisdiction": jurisdiction,
            "query": query_text,
            "status": norm.status,
            "provider_request_id": norm.provider_request_id,
            "query_id": query_id,
            "as_of": as_of.isoformat() if as_of else None,
            "retrieved_at": retrieved_at.isoformat(),
            "http_status": http_status,
            "attempts": attempts,
            "cache": cache,
            "rate_limit": rate_limit or {},
            "page": page or {},
            "limitations": list(norm.limitations),
            "references": [
                {
                    "id": ref.id,
                    "provider_id": (raw_by_id.get(ref.id) or {}).get("provider_id"),
                    "title": ref.title,
                    "reference": ref.reference,
                    "summary": ref.summary,
                    "url": (raw_by_id.get(ref.id) or {}).get("url"),
                    "document_url": (raw_by_id.get(ref.id) or {}).get("document_url"),
                    "source_document_url": (raw_by_id.get(ref.id) or {}).get("source_document_url"),
                    "source": {
                        "id": ref.source.id,
                        "provider": ref.source.provider,
                        "title": ref.source.title,
                        "reference": ref.source.reference,
                        "provenance": ref.source.provenance,
                        "retrieved_at": ref.source.retrieved_at.isoformat(),
                        "data_as_of": ref.source.data_as_of.isoformat() if ref.source.data_as_of else None,
                        "scope": ref.source.scope,
                        "version": ref.source.version,
                        "limitations": list(ref.source.limitations),
                    },
                }
                for ref in norm.references
            ],
            "note": (
                "Referencia normativa informativa de fuente pública. No es certificación oficial, "
                "no verifica identidad ni habilitación laboral y no reemplaza revisión humana ni asesoría legal."
            ),
        }

    def _degraded(
        self,
        *,
        status: str,
        limitation: str,
        source: str,
        jurisdiction: str,
        query_text: str,
        endpoint: str,
        now: datetime,
        norm_query: NormativeQuery,
        http_status: int | None = None,
        attempts: int | None = None,
        provider_request_id: str | None = None,
        query_id: str | None = None,
        retry_after: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "status": status,
            "limitations": [limitation, *_SOURCE_LIMITATIONS],
            "provider_request_id": provider_request_id,
        }
        if retry_after is not None:
            payload["limitations"].append(f"retry_after_seconds={retry_after}")
        norm = normalize_croma_response(payload, query=norm_query, retrieved_at=now)
        return self._serialize_response(
            norm,
            source=source,
            jurisdiction=jurisdiction,
            query_text=query_text,
            endpoint=endpoint,
            retrieved_at=now,
            http_status=http_status,
            attempts=attempts,
            query_id=query_id,
            as_of=None,
        )

    # ------------------------------------------------------------- public API

    def query(
        self,
        source: str,
        reference: str,
        *,
        jurisdiction: str = "cl",
        per_page: int = 5,
        page: int = 1,
        norm_id: str | None = None,
        filters: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Consulta una fuente de dataset documentada por Croma.

        ``norm_id`` restringe Ley Chile a una norma concreta. ``filters`` acepta
        solo los campos publicados por Croma para cada fuente (``type``,
        ``number``, ``year``, ``topic``, ``matter``, etc.).
        """
        if source not in CROMA_SEARCH_SOURCES:
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Fuente Croma no soportada",
                {"reason_code": "UNSUPPORTED_CROMA_SOURCE", "source": source},
            )
        if jurisdiction.lower() != "cl":
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Croma solo cubre Chile en este adaptador",
                {"reason_code": "UNSUPPORTED_JURISDICTION", "jurisdiction": jurisdiction},
            )
        cleaned = _clean_query(reference)
        if not self._enabled:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Fuente normativa Croma deshabilitada (CROMA_ENABLED=false o sin CROMA_API_KEY)",
                {"capability": Capability.SOURCE.value},
            )

        now = datetime.now(timezone.utc)
        meta = CROMA_SEARCH_SOURCES[source]
        endpoint = meta["endpoint"]
        norm_query = NormativeQuery(jurisdiction="cl", query=cleaned, as_of=now)
        query_id = idempotency_key or f"yunta-{uuid.uuid4().hex}"
        body: dict[str, Any] = {
            "query": cleaned,
            "page": max(1, int(page)),
            "per_page": max(1, min(int(per_page), 50)),
        }
        if norm_id:
            if source != "leychile_articles":
                raise YuntaError(
                    ErrorCode.VALIDATION_ERROR,
                    "norm_id solo aplica a la búsqueda de artículos de Ley Chile",
                    {"reason_code": "UNSUPPORTED_NORM_ID", "source": source},
                )
            body["norm_id"] = str(norm_id)[:64]
        if filters:
            allowed = {
                "type",
                "number",
                "year",
                "from_date",
                "to_date",
                "status",
                "modified_by",
                "topic",
                "matter",
                "court",
                "chamber",
                "case_number",
                "related_to",
            }
            body.update({key: value for key, value in filters.items() if key in allowed and value not in (None, "")})
        result = self._post(endpoint, body, idempotency_key=query_id)
        resp: httpx.Response | None = result["response"]
        attempts = result["attempts"]

        if resp is None:
            return self._degraded(
                status="UNAVAILABLE",
                limitation=result["network_error"] or "provider_network_error",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                attempts=attempts,
                query_id=query_id,
            )

        req_id = resp.headers.get("X-Request-Id") or resp.headers.get("x-request-id")
        retry_after = resp.headers.get("Retry-After")
        status_code = resp.status_code

        if status_code in (401, 403):
            limitation = (
                "provider_unauthorized_check_croma_api_key"
                if status_code == 401
                else "provider_permission_denied_source_not_allowed"
            )
            return self._degraded(
                status="UNAVAILABLE",
                limitation=limitation,
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )
        if status_code == 402:
            return self._degraded(
                status="UNAVAILABLE",
                limitation="provider_plan_limit_reached",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )
        if status_code == 429:
            return self._degraded(
                status="RATE_LIMITED",
                limitation="provider_rate_limited",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
                retry_after=retry_after,
            )
        if status_code >= 400:
            return self._degraded(
                status="UNAVAILABLE",
                limitation=f"provider_http_{status_code}",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )

        try:
            raw_json = resp.json()
        except ValueError:
            return self._degraded(
                status="SCHEMA_ERROR",
                limitation="invalid_json",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )

        envelope = _unwrap(raw_json)
        if envelope is None:
            return self._degraded(
                status="SCHEMA_ERROR",
                limitation="unexpected_croma_payload_shape",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )

        as_of = _parse_croma_timestamp(envelope.get("as_of") or raw_json.get("as_of"), now)
        items = _results_from(envelope)
        if items is None:
            return self._degraded(
                status="SCHEMA_ERROR",
                limitation="unexpected_croma_payload_shape",
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                now=now,
                norm_query=norm_query,
                http_status=status_code,
                attempts=attempts,
                provider_request_id=req_id,
                query_id=query_id,
            )

        if not items:
            payload = {
                "status": "NO_RESULTS",
                "references": [],
                "provider_request_id": req_id,
                "limitations": ["no_normative_matches", *_SOURCE_LIMITATIONS],
            }
            norm = normalize_croma_response(payload, query=norm_query, retrieved_at=now)
            return self._serialize_response(
                norm,
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                retrieved_at=now,
                http_status=status_code,
                attempts=attempts,
                cache=resp.headers.get("X-Cache"),
                rate_limit=self._rate_limit(resp),
                query_id=query_id,
                as_of=as_of,
                page=self._page_info(envelope),
            )

        references = self._map_items(source, items, fallback_as_of=as_of)
        if not references:
            payload = {
                "status": "NO_VERIFIABLE",
                "references": [],
                "provider_request_id": req_id,
                "limitations": ["results_without_citable_text", *_SOURCE_LIMITATIONS],
            }
            norm = normalize_croma_response(payload, query=norm_query, retrieved_at=now)
            return self._serialize_response(
                norm,
                source=source,
                jurisdiction="cl",
                query_text=cleaned,
                endpoint=endpoint,
                retrieved_at=now,
                http_status=status_code,
                attempts=attempts,
                cache=resp.headers.get("X-Cache"),
                rate_limit=self._rate_limit(resp),
                query_id=query_id,
                as_of=as_of,
                page=self._page_info(envelope),
            )

        limitations = list(_SOURCE_LIMITATIONS)
        if source == "pjud_labor":
            limitations.append("public_court_record_may_contain_party_names")
        if any(item.get("repealed") for item in items if isinstance(item, dict)):
            limitations.append("contains_repealed_reference")
        if envelope.get("as_of") is None:
            limitations.append("provider_as_of_missing_used_retrieval_time")
        payload = {
            "status": "OK",
            "references": references,
            "provider_request_id": req_id,
            "limitations": limitations,
        }
        norm = normalize_croma_response(payload, query=norm_query, retrieved_at=now)
        return self._serialize_response(
            norm,
            source=source,
            jurisdiction="cl",
            query_text=cleaned,
            endpoint=endpoint,
            retrieved_at=now,
            http_status=status_code,
            attempts=attempts,
            cache=resp.headers.get("X-Cache"),
            rate_limit=self._rate_limit(resp),
            query_id=query_id,
            as_of=as_of,
            page=self._page_info(envelope),
            raw_references=references,
        )

    def query_normative(
        self,
        reference: str,
        *,
        jurisdiction: str = "cl",
        per_page: int = 5,
        source: str = "leychile_articles",
        norm_id: str | None = None,
        filters: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Compatibilidad con el contrato F09; por defecto busca artículos de Ley Chile."""
        return self.query(
            source,
            reference,
            jurisdiction=jurisdiction,
            per_page=per_page,
            norm_id=norm_id,
            filters=filters,
            idempotency_key=idempotency_key,
        )

    def query_labor_doctrine(self, reference: str, *, per_page: int = 5) -> dict[str, Any]:
        return self.query("dt_pronouncements", reference, per_page=per_page)

    def query_social_security_doctrine(self, reference: str, *, per_page: int = 5) -> dict[str, Any]:
        return self.query("suseso_dictamenes", reference, per_page=per_page)

    def query_labor_jurisprudence(self, reference: str, *, per_page: int = 5) -> dict[str, Any]:
        return self.query("pjud_labor", reference, per_page=per_page)

    @staticmethod
    def _rate_limit(resp: httpx.Response) -> dict[str, Any]:
        return {
            "limit": resp.headers.get("X-RateLimit-Limit"),
            "remaining": resp.headers.get("X-RateLimit-Remaining"),
            "reset": resp.headers.get("X-RateLimit-Reset"),
            "policy": resp.headers.get("RateLimit-Policy"),
        }

    @staticmethod
    def _page_info(envelope: dict[str, Any]) -> dict[str, Any]:
        keys = ("total", "total_is_exact", "page", "per_page", "total_pages", "count")
        return {key: envelope.get(key) for key in keys if key in envelope}

    def fetch(self, reference: str) -> dict[str, Any]:
        return self.query_normative(reference)

    def capability_report(
        self,
        *,
        verify_provider: bool = False,
        source: str = "leychile_articles",
    ) -> dict[str, Any]:
        report: dict[str, Any] = {
            "provider": "CROMA",
            "base_url": self._base_url,
            "documentation": "https://docs.usecroma.com",
            "sources": {
                key: {
                    "endpoint": value["endpoint"],
                    "label": value["label"],
                    "scope": value["scope"],
                }
                for key, value in CROMA_SEARCH_SOURCES.items()
            },
            "lookup_sources": {
                key: {"endpoint": value["endpoint"], "label": value["label"]}
                for key, value in CROMA_LOOKUP_SOURCES.items()
            },
            "configured": self._enabled,
            "enabled": self._croma_flag,
            "key_present": bool(self._api_key),
            "available": self._enabled,
            "live_tested": False,
            "probe_executed": False,
            "probe_status": "NOT_RUN",
            "probe_source": None,
        }
        if verify_provider and self._enabled:
            res = self.query(source, "jornada de trabajo agrícola", per_page=1)
            report["probe_executed"] = True
            report["probe_source"] = source
            report["probe_status"] = res["status"]
            report["probe_http_status"] = res.get("http_status")
            report["probe_request_id"] = res.get("provider_request_id")
            report["live_tested"] = res["status"] == "OK"
            report["probe_limitations"] = res.get("limitations", [])
        elif verify_provider and not self._enabled:
            report["probe_status"] = "MISSING_CONFIGURATION"
        return report
