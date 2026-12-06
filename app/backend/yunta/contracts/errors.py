"""Errores uniformes del Core (INTEGRACION_BACKEND §3).

Toda respuesta de error usa ``{error: {code, message, details, request_id, retryable}}``.
El mensaje no incluye secretos ni datos personales; los detalles se limitan a campos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    IDEMPOTENCY_KEY_CONFLICT = "IDEMPOTENCY_KEY_CONFLICT"
    CAPACITY_EXCEEDED = "CAPACITY_EXCEEDED"
    DOUBLE_COMMITMENT = "DOUBLE_COMMITMENT"
    INVALID_STATE = "INVALID_STATE"
    TERMS_CHANGED = "TERMS_CHANGED"
    OFFER_EXPIRED = "OFFER_EXPIRED"
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    RATE_LIMITED = "RATE_LIMITED"
    MIGRATION_FAILED = "MIGRATION_FAILED"
    UNKNOWN_COUNTRY_PACK = "UNKNOWN_COUNTRY_PACK"
    INTERNAL_ERROR = "INTERNAL_ERROR"


_HTTP_STATUS: dict[ErrorCode, int] = {
    ErrorCode.VALIDATION_ERROR: 422,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.CONFLICT: 409,
    ErrorCode.IDEMPOTENCY_KEY_CONFLICT: 409,
    ErrorCode.CAPACITY_EXCEEDED: 409,
    ErrorCode.DOUBLE_COMMITMENT: 409,
    ErrorCode.INVALID_STATE: 409,
    ErrorCode.TERMS_CHANGED: 409,
    ErrorCode.OFFER_EXPIRED: 409,
    ErrorCode.PROVIDER_UNAVAILABLE: 503,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.MIGRATION_FAILED: 500,
    ErrorCode.UNKNOWN_COUNTRY_PACK: 422,
    ErrorCode.INTERNAL_ERROR: 500,
}


@dataclass
class YuntaError(Exception):
    """Error de dominio con traducción HTTP y marca de reintento."""

    code: ErrorCode
    message: str
    details: dict[str, Any] = field(default_factory=dict)
    retryable: bool = False
    # Solo se usa para `Retry-After` (por ejemplo, límite de intentos de login).
    retry_after_seconds: int | None = None

    @property
    def http_status(self) -> int:
        return _HTTP_STATUS[self.code]

    def to_body(self, request_id: str | None = None) -> dict[str, Any]:
        return {
            "error": {
                "code": self.code.value,
                "message": self.message,
                "details": self.details,
                "request_id": request_id,
                "retryable": self.retryable,
            }
        }

    def __str__(self) -> str:  # pragma: no cover - representación estable
        return f"{self.code.value}: {self.message}"
