"""Opciones de transporte publicadas con los términos de una faena."""

from datetime import datetime
import sqlite3

from yunta.contracts.clock import iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services.common import load_list, new_id

FIELDS = ("mode", "pickup_zone", "departure_at", "seats", "resource_id")


def configured(conn: sqlite3.Connection, faena_id: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM transport_options WHERE faena_id = ? AND managed = 1 LIMIT 1", (faena_id,)
    ).fetchone() is not None


def options_for(conn: sqlite3.Connection, tenant_id: str, faena_id: str) -> list[dict]:
    return [dict(row) for row in conn.execute(
        "SELECT id, mode, pickup_zone, departure_at, seats, resource_id FROM transport_options "
        "WHERE tenant_id = ? AND faena_id = ? AND active = 1 ORDER BY id",
        (tenant_id, faena_id),
    )]


def normalize_options(conn, tenant_id: str, options, start_at: str) -> list[dict]:
    normalized = []
    for item in options:
        option = dict(item)
        if isinstance(option["departure_at"], datetime):
            option["departure_at"] = iso(option["departure_at"])
        if datetime.fromisoformat(option["departure_at"]) > datetime.fromisoformat(start_at):
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "La salida debe ocurrir antes o al inicio de la faena")
        resource_id = option.get("resource_id")
        if resource_id is not None:
            resource = conn.execute(
                "SELECT mode, capacity FROM transport_resources WHERE id = ? AND tenant_id = ?",
                (resource_id, tenant_id),
            ).fetchone()
            if resource is None or resource["mode"] != option["mode"] or option["seats"] > resource["capacity"]:
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "Recurso de transporte incompatible o sin capacidad")
        if option["mode"] == "SELF" and resource_id is not None:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "SELF no utiliza un recurso compartido")
        normalized.append({key: option.get(key) for key in FIELDS})
    if len({tuple(option.values()) for option in normalized}) != len(normalized):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Hay opciones de transporte duplicadas")
    return normalized


def reconcile_options(conn, tenant_id: str, faena_id: str, previous: list[dict], options: list[dict]) -> None:
    """Conserva los identificadores vigentes y las referencias históricas de las ofertas."""
    supplied = {tuple(item.values()) for item in options}
    stored = {tuple(item[key] for key in FIELDS): item["id"] for item in previous}
    for key, identifier in stored.items():
        if key not in supplied:
            conn.execute("UPDATE transport_options SET active = 0 WHERE id = ?", (identifier,))
    for option in options:
        if tuple(option.values()) not in stored:
            conn.execute(
                "INSERT INTO transport_options (id, tenant_id, faena_id, mode, pickup_zone, departure_at, "
                "seats, resource_id, managed) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
                (new_id("TO-"), tenant_id, faena_id, *option.values()),
            )


def declares_self(raw: str) -> bool:
    return any(str(mode).upper() in {"SELF", "PROPIO"} for mode in load_list(raw))
