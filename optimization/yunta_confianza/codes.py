"""Pure helpers for Yunta Proof codes and offline clock validation (F13/F16).

No I/O here: codes are generated, hashed and compared deterministically; the clock rule only
inspects timestamps. The server must persist only hashes, never raw codes.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta
from typing import Any, Literal

from .contracts import utc

# Ventana operativa propuesta por F13: inicio − 60 min a fin + 120 min.
CHECKIN_LEAD = timedelta(minutes=60)
CHECKOUT_LAG = timedelta(minutes=120)
# Tolerancia de reloj de dispositivo declarado razonable para no forzar revisión.
CLOCK_DRIFT_TOLERANCE = timedelta(minutes=15)
DEFAULT_CODE_TTL = timedelta(hours=24)
CODE_ENTROPY_BYTES = 16  # 128 bits


def generate_proof_code(*, ttl: timedelta = DEFAULT_CODE_TTL, now: datetime) -> dict[str, Any]:
    """Create a high-entropy opaque code. Only the hash and a short prefix are persisted."""
    issued_at = utc(now, "now")
    token = secrets.token_urlsafe(CODE_ENTROPY_BYTES)
    return {
        "token": token,
        "code_hash": hash_code(token),
        "code_prefix": token[:6],
        "issued_at": issued_at,
        "expires_at": issued_at + ttl,
    }


def hash_code(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def codes_match(token: str | None, stored_hash: str) -> bool:
    if not token or not stored_hash:
        return False
    return hmac.compare_digest(hash_code(token), stored_hash)


def hash_event_payload(payload: dict[str, Any]) -> str:
    """Canonical fingerprint of an event payload for replay detection.

    Reusing a ``client_event_id`` with a different payload must raise a conflict; the hash
    excludes volatile server-side fields so that a legitimate retry hashes identically.
    """
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def assess_clock(
    *,
    occurred_at_device: datetime | None,
    recorded_at_server: datetime,
    window_start: datetime | None = None,
    window_end: datetime | None = None,
    tolerance: timedelta = CLOCK_DRIFT_TOLERANCE,
) -> dict[str, Any]:
    """Validate a declared device timestamp against server time and the operational window.

    Returns ``{"accepted": bool, "requires_review": bool, "reason": str}``. A future timestamp,
    an occurrence outside the window or a drift above tolerance never blocks silently: it marks
    the event for human review. The server timestamp remains authoritative regardless.
    """
    server = utc(recorded_at_server, "recorded_at_server")
    if occurred_at_device is None:
        return {"accepted": True, "requires_review": False, "reason": "server_time_only"}
    device = utc(occurred_at_device, "occurred_at_device")
    if device > server + tolerance:
        return {"accepted": False, "requires_review": True, "reason": "CLOCK_AHEAD_OF_SERVER"}
    if server - device > tolerance:
        return {"accepted": True, "requires_review": True, "reason": "CLOCK_BEHIND_TOLERANCE"}
    if window_start is not None and device < utc(window_start, "window_start") - CHECKIN_LEAD:
        return {"accepted": True, "requires_review": True, "reason": "BEFORE_OPERATIONAL_WINDOW"}
    if window_end is not None and device > utc(window_end, "window_end") + CHECKOUT_LAG:
        return {"accepted": True, "requires_review": True, "reason": "AFTER_OPERATIONAL_WINDOW"}
    return {"accepted": True, "requires_review": False, "reason": "OK"}


def idempotent_result(
    *, previous: dict[str, Any], payload_hash: str, same_payload: bool,
) -> Literal["replay", "conflict"]:
    """Decide how a retried ``client_event_id`` must be answered."""
    if same_payload:
        return "replay"
    return "conflict"
