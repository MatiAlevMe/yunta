"""Acceso a SQLite con transacciones explícitas (ADR 0003, D10).

Cada operación abre su propia conexión con ``isolation_level=None`` para que ningún ``BEGIN``
sea implícito; las escrituras usan ``BEGIN IMMEDIATE``.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

BUSY_TIMEOUT_MS = 5000

RUNTIME_SCHEMA = """
CREATE TABLE IF NOT EXISTS runtime_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    boot_count INTEGER NOT NULL CHECK (boot_count >= 0),
    first_boot_at TEXT NOT NULL,
    last_boot_at TEXT NOT NULL
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    # FastAPI ejecuta dependencias sync en el threadpool: la conexión puede crearse y cerrarse en
    # hilos distintos. Cada request usa su propia conexión, sin acceso concurrente compartido.
    conn = sqlite3.connect(
        path,
        isolation_level=None,
        timeout=BUSY_TIMEOUT_MS / 1000,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def write_tx(conn: sqlite3.Connection, *, allow_nested: bool = False) -> Iterator[sqlite3.Connection]:
    """Transacción de escritura: BEGIN IMMEDIATE … COMMIT, o ROLLBACK ante cualquier error.

    El rollback también cubre un fallo de ``COMMIT`` para no dejar la conexión en una
    transacción abierta (INTEGRACION_BACKEND §5).
    """
    if allow_nested and conn.in_transaction:
        # Una operación interna puede fallar sin dejar escrituras parciales si
        # el llamador trata el error como una omisión y continúa el lote.
        conn.execute("SAVEPOINT yunta_write")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK TO SAVEPOINT yunta_write")
            raise
        finally:
            conn.execute("RELEASE SAVEPOINT yunta_write")
        return

    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise


@contextmanager
def read_tx(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Mantiene un snapshot SQLite común para varias consultas de solo lectura."""
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN")
    try:
        yield conn
    finally:
        conn.rollback()


def register_boot(path: Path) -> sqlite3.Row:
    """Cuenta los arranques del proceso; sirve para comprobar que la base sobrevive a un redespliegue."""
    now = datetime.now(UTC).isoformat(timespec="seconds")
    conn = connect(path)
    try:
        conn.executescript(RUNTIME_SCHEMA)
        with write_tx(conn):
            conn.execute(
                """
                INSERT INTO runtime_meta (id, boot_count, first_boot_at, last_boot_at)
                VALUES (1, 1, ?, ?)
                ON CONFLICT (id) DO UPDATE SET
                    boot_count = boot_count + 1,
                    last_boot_at = excluded.last_boot_at
                """,
                (now, now),
            )
        return conn.execute("SELECT * FROM runtime_meta WHERE id = 1").fetchone()
    finally:
        conn.close()


def read_runtime(path: Path) -> sqlite3.Row | None:
    conn = connect(path)
    try:
        return conn.execute("SELECT * FROM runtime_meta WHERE id = 1").fetchone()
    finally:
        conn.close()
