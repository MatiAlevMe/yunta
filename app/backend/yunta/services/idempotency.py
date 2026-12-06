"""Idempotencia de mutaciones (INTEGRACION_BACKEND §3, C06).

Scope ``(tenant, actor, command, key, epoch)``. La misma clave con el mismo payload
devuelve el resultado original; con otro payload devuelve 409. El registro se guarda en la
misma transacción que el estado.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IdempotencyScope:
    tenant_id: str
    actor_id: str
    command: str
    key: str
    epoch: str = "demo"


def payload_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def lookup(conn: sqlite3.Connection, scope: IdempotencyScope, payload: dict[str, Any]) -> dict | None:
    row = conn.execute(
        "SELECT payload_hash, result_json FROM idempotency_keys "
        "WHERE tenant_id = ? AND actor_id = ? AND command = ? AND key = ? AND epoch = ?",
        (scope.tenant_id, scope.actor_id, scope.command, scope.key, scope.epoch),
    ).fetchone()
    if row is None:
        return None
    from yunta.contracts.errors import ErrorCode, YuntaError

    if row["payload_hash"] != payload_hash(payload):
        raise YuntaError(
            ErrorCode.IDEMPOTENCY_KEY_CONFLICT,
            "La clave de idempotencia ya se usó con otro payload",
        )
    return json.loads(row["result_json"])


def store(
    conn: sqlite3.Connection,
    scope: IdempotencyScope,
    payload: dict[str, Any],
    result: dict[str, Any],
) -> None:
    from yunta.services.common import new_id

    conn.execute(
        "INSERT INTO idempotency_keys (id, tenant_id, actor_id, command, key, epoch, payload_hash, "
        "result_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
        (
            new_id("IK-"),
            scope.tenant_id,
            scope.actor_id,
            scope.command,
            scope.key,
            scope.epoch,
            payload_hash(payload),
            json.dumps(result, ensure_ascii=False, sort_keys=True, default=str),
        ),
    )
