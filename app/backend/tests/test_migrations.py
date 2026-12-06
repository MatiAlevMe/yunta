"""C01 — arranque, reinicio y migraciones aplicadas y repetidas (INTEGRACION_BACKEND §15.1)."""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from yunta import main
from yunta.db import connect
from yunta.persistence.migrator import (
    ChecksumMismatch,
    applied_versions,
    apply_migrations,
    load_migrations,
    split_statements,
)

EXPECTED_VERSIONS = [1, 2, 3, 4, 5, 6, 7, 8, 10]


def test_migraciones_se_aplican_una_sola_vez(db_path):
    conn = connect(db_path)
    try:
        assert apply_migrations(conn) == EXPECTED_VERSIONS
        assert apply_migrations(conn) == []
        assert sorted(applied_versions(conn)) == EXPECTED_VERSIONS
    finally:
        conn.close()


def test_no_reejecuta_ni_resembra_datos(conn):
    conn.execute(
        "INSERT INTO tenants (id, display_name, country_pack, timezone, created_at) "
        "VALUES ('T01', 'Demo', 'cl', 'America/Santiago', '2026-12-10T12:00:00.000000+00:00')"
    )
    assert apply_migrations(conn) == []
    total = conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0]
    assert total == 1


def test_checksum_cambiado_aborta(conn):
    conn.execute("UPDATE schema_migrations SET checksum = 'alterado' WHERE version = 1")
    with pytest.raises(ChecksumMismatch):
        apply_migrations(conn)


def test_checksums_corresponden_al_archivo():
    migrations = load_migrations()
    assert [m.version for m in migrations] == EXPECTED_VERSIONS
    assert all(len(m.checksum) == 64 for m in migrations)


def test_division_respeta_cuerpos_de_trigger():
    sql = (load_migrations()[3]).sql
    statements = split_statements(sql)
    creates = [s for s in statements if "CREATE TRIGGER" in s]
    assert len(creates) == 10
    assert all("END" in s for s in creates)


def test_salud_sigue_siendo_compatible_y_reporta_migraciones(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "demo.sqlite"))
    monkeypatch.setenv("VERIFY_EGRESS", "false")
    with TestClient(main.app) as client:
        body = client.get("/api/salud").json()
    assert body["estado"] == "ok"
    assert body["base"]["arranques"] == 1
    assert body["migraciones"]["aplicadas"] == len(EXPECTED_VERSIONS)
    assert body["migraciones"]["ultima"] == 10


def test_base_en_archivo_sobrevive_al_reinicio(tmp_path):
    path = tmp_path / "persistente.sqlite"
    conn = connect(path)
    apply_migrations(conn)
    conn.execute(
        "INSERT INTO tenants (id, display_name, country_pack, timezone, created_at) "
        "VALUES ('T01', 'Demo', 'cl', 'America/Santiago', '2026-12-10T12:00:00.000000+00:00')"
    )
    conn.close()

    conn = connect(path)
    try:
        assert apply_migrations(conn) == []
        assert conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0] == 1
    finally:
        conn.close()


def test_sql_invalido_por_trigger_hace_rollback_completo(conn):
    from conftest import offer_and_confirm, seed_faena, seed_tenant, seed_worker
    from yunta.db import write_tx

    seed_tenant(conn)
    seed_faena(conn, capacity=1)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    offer_and_confirm(conn, "A1", "W01", "A")

    with pytest.raises(sqlite3.IntegrityError):
        with write_tx(conn):
            offer_and_confirm(conn, "A2", "W02", "A")

    confirmadas = conn.execute(
        "SELECT COUNT(*) FROM assignments WHERE faena_id = 'A' AND state = 'CONFIRMADA'"
    ).fetchone()[0]
    assert confirmadas == 1
    assert conn.execute("SELECT COUNT(*) FROM assignments WHERE id = 'A2'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM acceptance_receipts WHERE assignment_id = 'A2'").fetchone()[0] == 0
