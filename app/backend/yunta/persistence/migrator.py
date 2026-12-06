"""Migraciones SQL con checksum inmutable (INTEGRACION_BACKEND §5).

Cada archivo se aplica en una transacción ``BEGIN IMMEDIATE`` junto con su registro en
``schema_migrations``. Reaplicar no duplica datos ni vuelve a ejecutar una migración ya
registrada. Si el checksum cambió, se aborta: una migración aplicada no se edita.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from yunta.contracts.errors import ErrorCode, YuntaError

MIGRATIONS_DIR = Path(__file__).with_name("migrations")

SCHEMA_MIGRATIONS_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    checksum TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
"""


class MigrationError(YuntaError):
    def __init__(self, message: str, details: dict[str, object] | None = None) -> None:
        super().__init__(ErrorCode.MIGRATION_FAILED, message, details or {})


class ChecksumMismatch(MigrationError):
    pass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    checksum: str
    sql: str


def _checksum(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_migrations(directory: Path | None = None) -> list[Migration]:
    root = directory or MIGRATIONS_DIR
    migrations: list[Migration] = []
    seen: set[int] = set()
    for path in sorted(root.glob("*.sql")):
        prefix, _, rest = path.stem.partition("_")
        if not prefix.isdigit():
            raise MigrationError("Nombre de migración sin prefijo numérico", {"archivo": path.name})
        version = int(prefix)
        if version in seen:
            raise MigrationError("Versión de migración duplicada", {"version": version})
        seen.add(version)
        raw = path.read_bytes()
        migrations.append(
            Migration(version=version, name=rest or path.stem, checksum=_checksum(raw), sql=raw.decode("utf-8"))
        )
    if not migrations:
        raise MigrationError("No se encontraron migraciones", {"directorio": str(root)})
    return migrations


def split_statements(sql: str) -> list[str]:
    """Divide sentencias respetando cuerpos de trigger (``BEGIN … END``)."""
    statements: list[str] = []
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            if statement:
                statements.append(statement)
            buffer = ""
    if buffer.strip():
        raise MigrationError("Sentencia SQL incompleta al final del archivo")
    return statements


def applied_versions(conn: sqlite3.Connection) -> dict[int, str]:
    rows = conn.execute("SELECT version, checksum FROM schema_migrations ORDER BY version").fetchall()
    return {int(row["version"]): str(row["checksum"]) for row in rows}


def apply_migrations(conn: sqlite3.Connection, directory: Path | None = None) -> list[int]:
    """Aplica las migraciones pendientes. Devuelve las versiones aplicadas en esta llamada."""
    conn.execute(SCHEMA_MIGRATIONS_DDL)
    migrations = load_migrations(directory)
    already = applied_versions(conn)
    applied_now: list[int] = []

    for migration in migrations:
        previous = already.get(migration.version)
        if previous is not None:
            if previous != migration.checksum:
                raise ChecksumMismatch(
                    "El checksum de una migración aplicada cambió",
                    {"version": migration.version, "esperado": previous, "actual": migration.checksum},
                )
            continue
        statements = split_statements(migration.sql)
        conn.execute("BEGIN IMMEDIATE")
        try:
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
                "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))",
                (migration.version, migration.name, migration.checksum),
            )
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        try:
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        applied_now.append(migration.version)

    return applied_now


def migrate_path(path: Path, directory: Path | None = None) -> list[int]:
    from yunta.db import connect

    conn = connect(path)
    try:
        return apply_migrations(conn, directory)
    finally:
        conn.close()


def migration_status(conn: sqlite3.Connection) -> dict[str, object]:
    rows = conn.execute(
        "SELECT version, name, checksum, applied_at FROM schema_migrations ORDER BY version"
    ).fetchall()
    return {
        "aplicadas": len(rows),
        "ultima": rows[-1]["version"] if rows else None,
        "detalle": [dict(row) for row in rows],
    }
