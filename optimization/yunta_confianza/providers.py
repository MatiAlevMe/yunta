"""Provider boundary for Croma. The core never performs network I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from .contracts import SourceRef, technical_id, nonempty, utc


@dataclass(frozen=True)
class NormativeQuery:
    jurisdiction: str
    query: str
    as_of: datetime

    def __post_init__(self) -> None:
        nonempty(self.jurisdiction, "jurisdiction")
        nonempty(self.query, "query")
        object.__setattr__(self, "as_of", utc(self.as_of, "as_of"))


@dataclass(frozen=True)
class NormativeReference:
    id: str
    title: str
    reference: str
    summary: str
    source: SourceRef

    def __post_init__(self) -> None:
        technical_id(self.id, "reference id")
        nonempty(self.title, "reference title")
        nonempty(self.reference, "reference")
        nonempty(self.summary, "reference summary")


@dataclass(frozen=True)
class NormativeResponse:
    status: str
    references: tuple[NormativeReference, ...] = ()
    provider_request_id: str | None = None
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in {"OK", "NO_RESULTS", "NO_VERIFIABLE", "RATE_LIMITED", "UNAVAILABLE", "SCHEMA_ERROR"}:
            raise ValueError("invalid provider status")
        if self.status == "OK" and not self.references:
            raise ValueError("OK response requires references")
        if self.status == "NO_RESULTS" and self.references:
            raise ValueError("NO_RESULTS cannot contain references")


class NormativeProvider(Protocol):
    def query_normative_context(self, query: NormativeQuery) -> NormativeResponse:
        """Return a cited response or an explicit degraded status."""


def normalize_croma_response(payload: dict, *, query: NormativeQuery, retrieved_at: datetime) -> NormativeResponse:
    """Normalize a provider adapter payload without trusting free-form claims."""
    if not isinstance(payload, dict) or not isinstance(payload.get("status"), str):
        return NormativeResponse("SCHEMA_ERROR", limitations=("provider response schema invalid",))
    references = []
    for item in payload.get("references", ()):
        if not isinstance(item, dict):
            return NormativeResponse("SCHEMA_ERROR", limitations=("reference schema invalid",))
        try:
            source = SourceRef(
                id=str(item["source_id"]), provider="CROMA", title=str(item["title"]),
                reference=str(item.get("source_reference") or item["reference"]),
                provenance="LIVE", retrieved_at=retrieved_at,
                data_as_of=utc(item["as_of"], "as_of") if isinstance(item.get("as_of"), datetime) else query.as_of,
                scope=str(item.get("scope") or query.jurisdiction),
                version=str(item.get("version") or ""),
                limitations=tuple(payload.get("limitations", ())),
            )
            references.append(NormativeReference(
                id=str(item["id"]), title=str(item["title"]), reference=str(item["reference"]),
                summary=str(item["summary"]), source=source,
            ))
        except (KeyError, TypeError, ValueError):
            return NormativeResponse("SCHEMA_ERROR", limitations=("reference missing citation fields",))
    status = payload["status"]
    if status == "OK" and not references:
        status = "NO_VERIFIABLE"
    return NormativeResponse(status, tuple(references), payload.get("provider_request_id"), tuple(payload.get("limitations", ())))
