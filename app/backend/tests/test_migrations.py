"""C01 — arranque, reinicio y migraciones aplicadas y repetidas (INTEGRACION_BACKEND §15.1)."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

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

EXPECTED_VERSIONS = list(range(1, 14))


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
    assert body["migraciones"]["ultima"] == EXPECTED_VERSIONS[-1]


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


@pytest.mark.parametrize("passport_010_already_applied", [False, True])
def test_upgrade_preserva_pasaporte_eventos_y_outbox(tmp_path, passport_010_already_applied):
    migrations = Path(__file__).resolve().parents[1] / "yunta" / "persistence" / "migrations"
    previous = tmp_path / "previous-migrations"
    previous.mkdir()
    for source in sorted(migrations.glob("00[1-8]_*.sql")):
        shutil.copyfile(source, previous / source.name)
    if passport_010_already_applied:
        for source in migrations.glob("010_*.sql"):
            shutil.copyfile(source, previous / source.name)

    path = tmp_path / "existing.sqlite"
    conn = connect(path)
    try:
        assert apply_migrations(conn, previous) == list(range(1, 9)) + (
            [10] if passport_010_already_applied else []
        )
        before = applied_versions(conn)
        conn.execute(
            "INSERT INTO tenants (id, display_name, country_pack, timezone, created_at) "
            "VALUES ('T01', 'Tenant sintético', 'cl', 'America/Santiago', '2026-12-06T00:00:00+00:00')"
        )
        conn.execute(
            "INSERT INTO workers (id, tenant_id, alias, language, profile_version, active, opt_in, "
            "skills_declared, transport_preferences, created_at, updated_at) "
            "VALUES ('W01', 'T01', 'W01', 'es-CL', 1, 1, 0, '[]', '[]', '2026-12-06T00:00:00+00:00', "
            "'2026-12-06T00:00:00+00:00')"
        )
        conn.execute(
            "INSERT INTO worker_passport_profiles (worker_id, tenant_id, updated_at) "
            "VALUES ('W01', 'T01', '2026-12-06T00:00:00+00:00')"
        )
        if passport_010_already_applied:
            conn.execute(
                "INSERT INTO passport_revisions (id, tenant_id, worker_id, profile_version, action, "
                "source, actor_type, actor_id, changes_json, created_at) "
                "VALUES ('REV01', 'T01', 'W01', 1, 'PROFILE_UPDATED', 'MANUAL', 'WORKER', 'W01', "
                "'{}', '2026-12-06T00:00:00+00:00')"
            )
        conn.execute(
            "INSERT INTO operational_events (id, tenant_id, type, aggregate_id, aggregate_version, "
            "actor_type, actor_id, occurred_at, recorded_at, correlation_id, provenance, data_minimal) "
            "VALUES ('E01', 'T01', 'worker.updated', 'W01', 1, 'WORKER', 'W01', "
            "'2026-12-06T00:00:00+00:00', '2026-12-06T00:00:00+00:00', 'E01', 'declared', '{}')"
        )
        conn.execute(
            "INSERT INTO outbox (id, tenant_id, event_id, recipient_ref, template_code, payload_minimal, "
            "dedupe_key, state, created_at) VALUES ('OB01', 'T01', 'E01', 'W01', 'test.template', '{}', "
            "'OB01', 'PENDING', '2026-12-06T00:00:00+00:00')"
        )
        conn.commit()

        assert apply_migrations(conn) == ([9, 11, 12, 13] if passport_010_already_applied else [9, 10, 11, 12, 13])
        assert apply_migrations(conn) == []
        after = applied_versions(conn)
        assert {version: after[version] for version in before} == before
        if passport_010_already_applied:
            assert conn.execute("SELECT COUNT(*) FROM passport_revisions WHERE id = 'REV01'").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM worker_passport_profiles WHERE worker_id = 'W01'").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM operational_events WHERE id = 'E01'").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM outbox WHERE id = 'OB01'").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM outbox_suppressions").fetchone()[0] == 0
    finally:
        conn.close()
