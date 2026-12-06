"""Desafíos de presencia ligados al participante y a un evento de Proof."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timedelta

from yunta.config import Settings
from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines import confidence_adapter as proof
from yunta.services import arrivals
from yunta.services.common import load_assignment, load_faena, new_id

MANUAL_ATTEMPTS = 5
MANUAL_WINDOW = timedelta(minutes=10)
MANUAL_WINDOW_ATTEMPTS = 10


def available(settings: Settings) -> bool:
    return len(settings.proof_challenge_secret.encode("utf-8")) >= 32


def _key(settings: Settings) -> bytes:
    if not available(settings):
        raise YuntaError(ErrorCode.PROVIDER_UNAVAILABLE, "Desafíos Proof sin clave configurada")
    return settings.proof_challenge_secret.encode("utf-8")


def _digest(key: bytes, challenge_id: str, method: str, credential: str) -> str:
    message = f"yunta-proof:v1:{challenge_id}:{method}:{credential}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def _audit(conn, subject, actor_id: str, action: str, now: str) -> None:
    conn.execute(
        "INSERT INTO proof_challenge_audit (challenge_id, tenant_id, assignment_id, worker_id, actor_id, "
        "action, recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (subject["id"], subject["tenant_id"], subject["assignment_id"], subject["issued_to"], actor_id,
         action, now),
    )


def _assert_event_open(conn, clock, tenant_id: str, assignment_id: str, kind: str) -> datetime:
    assignment = load_assignment(conn, assignment_id)
    if assignment["state"] not in {"CONFIRMADA", "ASISTIO"} or not assignment["acceptance_receipt_id"]:
        raise YuntaError(ErrorCode.INVALID_STATE, "La asignación debe contar con una aceptación vigente")
    faena = load_faena(conn, assignment["faena_id"], tenant_id)
    starts = datetime.fromisoformat(faena["start_at"])
    earliest = starts - timedelta(hours=1) if kind == "CHECKIN" else starts
    closes = datetime.fromisoformat(faena["end_at"]) + timedelta(hours=2)
    if not earliest <= clock.now() < closes:
        raise YuntaError(ErrorCode.CONFLICT, "Fuera de la ventana de la jornada para validar Proof")
    summary = proof.get_proof_summary(conn, clock, tenant_id, assignment_id)
    if summary["status"] in {"VERIFIED_BILATERAL", "DISPUTED", "CLOSED_UNVERIFIED"}:
        raise YuntaError(ErrorCode.INVALID_STATE, "Proof está cerrado o en revisión")
    if kind == "CHECKIN" and summary["checkin_at"]:
        raise YuntaError(ErrorCode.CONFLICT, "Ya existe un check-in")
    if kind == "CHECKOUT" and (not summary["checkin_at"] or summary["checkout_at"]):
        raise YuntaError(ErrorCode.CONFLICT, "El check-out requiere un check-in vigente y una jornada abierta")
    return closes


def issue(conn: sqlite3.Connection, clock: Clock, settings: Settings, *, tenant_id: str,
          assignment_id: str, actor_id: str, actor_role: str, kind: str) -> dict:
    key = _key(settings)
    with write_tx(conn):
        proof.assert_proof_access(conn, tenant_id=tenant_id, assignment_id=assignment_id,
                                  actor_role=actor_role, actor_id=actor_id)
        closes = _assert_event_open(conn, clock, tenant_id, assignment_id, kind)
        now = clock.now()
        moment = iso(now)
        ttl = timedelta(seconds=max(30, min(900, settings.proof_challenge_ttl_seconds)))
        expires = iso(min(closes, now + ttl))
        previous = conn.execute(
            "UPDATE proof_codes SET revoked_at = ? WHERE tenant_id = ? AND assignment_id = ? "
            "AND event_kind = ? AND redeemed_at IS NULL AND revoked_at IS NULL RETURNING *",
            (moment, tenant_id, assignment_id, kind),
        ).fetchone()
        if previous is not None:
            _audit(conn, previous, actor_id, "REVOKED", moment)
        worker_id = load_assignment(conn, assignment_id)["worker_id"]
        challenge_id = new_id("PC-")
        token = secrets.token_urlsafe(32)
        code = f"{secrets.randbelow(100_000_000):08d}"
        conn.execute(
            "INSERT INTO proof_codes (id, tenant_id, assignment_id, issued_to, issued_by, event_kind, issued_at, "
            "expires_at, code_hash, manual_hash, code_prefix) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '')",
            (challenge_id, tenant_id, assignment_id, worker_id, actor_id, kind, moment, expires,
             _digest(key, challenge_id, "QR", token), _digest(key, challenge_id, "MANUAL", code)),
        )
        _audit(conn, {"id": challenge_id, "tenant_id": tenant_id, "assignment_id": assignment_id,
                      "issued_to": worker_id}, actor_id, "ISSUED", moment)
    return {"challenge_id": challenge_id, "kind": kind, "expires_at": expires,
            "qr_payload": f"yunta-proof:v1:{challenge_id}:{token}", "manual_code": code}


def _find(conn, tenant_id, assignment_id, challenge_id):
    row = conn.execute(
        "SELECT * FROM proof_codes WHERE tenant_id = ? AND assignment_id = ? AND id = ? "
        "AND event_kind IS NOT NULL",
        (tenant_id, assignment_id, challenge_id),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Desafío no encontrado")
    return row


def revoke(conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, assignment_id: str,
           challenge_id: str, actor_id: str, actor_role: str) -> dict:
    with write_tx(conn):
        proof.assert_proof_access(conn, tenant_id=tenant_id, assignment_id=assignment_id,
                                  actor_role=actor_role, actor_id=actor_id)
        row = _find(conn, tenant_id, assignment_id, challenge_id)
        if row["issued_by"] != actor_id and actor_role != "SYSTEM":
            raise YuntaError(ErrorCode.FORBIDDEN, "Solo el emisor puede revocar este desafío")
        if row["redeemed_at"]:
            raise YuntaError(ErrorCode.CONFLICT, "Desafío ya utilizado")
        moment = row["revoked_at"] or iso(clock.now())
        if not row["revoked_at"]:
            conn.execute("UPDATE proof_codes SET revoked_at = ? WHERE id = ?", (moment, challenge_id))
            _audit(conn, row, actor_id, "REVOKED", moment)
    return {"challenge_id": challenge_id, "status": "REVOKED", "revoked_at": moment}


def _rate_limit(conn, row, now) -> None:
    if row["manual_failures"] >= MANUAL_ATTEMPTS:
        raise YuntaError(ErrorCode.RATE_LIMITED, "Código manual bloqueado para este desafío")
    window_start = iso(now - MANUAL_WINDOW)
    recent = conn.execute(
        "SELECT COUNT(*) FROM proof_challenge_audit WHERE tenant_id = ? AND worker_id = ? "
        "AND action = 'INVALID_MANUAL' AND recorded_at > ?",
        (row["tenant_id"], row["issued_to"], window_start),
    ).fetchone()[0]
    if recent >= MANUAL_WINDOW_ATTEMPTS:
        raise YuntaError(ErrorCode.RATE_LIMITED, "Límite de códigos manuales", retryable=True,
                         retry_after_seconds=int(MANUAL_WINDOW.total_seconds()))


def validate(conn: sqlite3.Connection, clock: Clock, settings: Settings, *, tenant_id: str,
             assignment_id: str, challenge_id: str, worker_id: str, kind: str, method: str,
             credential: str) -> dict:
    key = _key(settings)
    if method == "QR":
        prefix = f"yunta-proof:v1:{challenge_id}:"
        credential = credential.removeprefix(prefix)
    if len(credential) > 128:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Formato de credencial inválido")
    with write_tx(conn):
        proof.assert_proof_access(conn, tenant_id=tenant_id, assignment_id=assignment_id,
                                  actor_role="WORKER", actor_id=worker_id)
        row = _find(conn, tenant_id, assignment_id, challenge_id)
        if row["issued_to"] != worker_id or row["event_kind"] != kind:
            raise YuntaError(ErrorCode.NOT_FOUND, "Desafío no encontrado")
        now = clock.now()
        moment = iso(now)
        if row["redeemed_at"] or row["revoked_at"] or row["expires_at"] <= moment:
            raise YuntaError(ErrorCode.CONFLICT, "Desafío vencido o sin vigencia")
        if method == "MANUAL":
            _rate_limit(conn, row, now)
        valid = hmac.compare_digest(
            row["manual_hash"] if method == "MANUAL" else row["code_hash"],
            _digest(key, challenge_id, method, credential),
        )
        if valid:
            _assert_event_open(conn, clock, tenant_id, assignment_id, kind)
            summary = proof.record_proof_event(conn, clock, tenant_id=tenant_id, assignment_id=assignment_id,
                                               actor="WORKER", actor_id=worker_id, kind=kind, occurred_at=now,
                                               code_id=challenge_id)
            if kind == "CHECKIN":
                epoch = conn.execute("SELECT demo_run_id FROM demo_meta WHERE id = 1").fetchone()
                arrivals.checkin(conn, clock, tenant_id=tenant_id, local_id=f"proof:{challenge_id}",
                                 assignment_id=assignment_id, actor_id=worker_id, client_occurred_at=now,
                                 demo_run_id=epoch["demo_run_id"] if epoch is not None else "")
            _audit(conn, row, worker_id, "VERIFIED", moment)
        elif method == "MANUAL":
            conn.execute("UPDATE proof_codes SET manual_failures = manual_failures + 1 WHERE id = ?",
                         (challenge_id,))
            _audit(conn, row, worker_id, "INVALID_MANUAL", moment)
        else:
            # El QR tiene 256 bits. La auditoría registra un rechazo por desafío para acotar escrituras.
            if not conn.execute(
                "SELECT 1 FROM proof_challenge_audit WHERE challenge_id = ? AND action = 'INVALID_QR'",
                (challenge_id,),
            ).fetchone():
                _audit(conn, row, worker_id, "INVALID_QR", moment)
    if not valid:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Credencial de desafío inválida")
    return {"challenge_id": challenge_id, "status": "VERIFIED", "verified_at": moment, "proof": summary}


def checks(conn: sqlite3.Connection, tenant_id: str, assignment_id: str) -> dict[str, str]:
    return {row["event_kind"]: row["verified_at"] for row in conn.execute(
        "SELECT event_kind, MAX(redeemed_at) AS verified_at FROM proof_codes "
        "WHERE tenant_id = ? AND assignment_id = ? AND event_kind IS NOT NULL "
        "AND redeemed_at IS NOT NULL GROUP BY event_kind",
        (tenant_id, assignment_id),
    )}
