"""Fixtures compartidas del Core: base temporal migrada y helpers de estado válido."""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

# `yunta.integrations.voice` importa el paquete `voice/` de la raíz del repositorio.
# Se agregan la raíz y `app/backend` para que las pruebas funcionen desde ambos directorios.
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _BACKEND_ROOT.parents[1]
for _candidate in (_REPO_ROOT, _BACKEND_ROOT):
    _path = str(_candidate)
    if _path not in sys.path:
        sys.path.insert(0, _path)

from yunta.contracts.clock import FrozenClock, iso
from yunta.db import connect
from yunta.persistence.migrator import apply_migrations

BASE = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


@pytest.fixture
def clock():
    return FrozenClock(BASE)


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "demo.sqlite"


@pytest.fixture
def conn(db_path):
    connection = connect(db_path)
    apply_migrations(connection)
    yield connection
    connection.close()


def seed_tenant(connection, tenant_id="T01", pack="cl", timezone="America/Santiago"):
    connection.execute(
        "INSERT INTO tenants (id, display_name, country_pack, timezone, demo_mode, created_at) "
        "VALUES (?, ?, ?, ?, 1, ?)",
        (tenant_id, f"Tenant {tenant_id}", pack, timezone, iso(BASE)),
    )


def seed_worker(connection, worker_id="W01", tenant_id="T01", alias=None):
    connection.execute(
        "INSERT INTO workers (id, tenant_id, alias, language, profile_version, created_at, updated_at) "
        "VALUES (?, ?, ?, 'es-CL', 1, ?, ?)",
        (worker_id, tenant_id, alias or f"Alias {worker_id}", iso(BASE), iso(BASE)),
    )


def seed_faena(
    connection,
    faena_id="A",
    tenant_id="T01",
    capacity=2,
    start_at=None,
    end_at=None,
    terms_version=1,
    status="PUBLISHED",
):
    start = start_at or BASE
    end = end_at or (start + timedelta(hours=4))
    connection.execute(
        "INSERT INTO faenas (id, tenant_id, contractor_id, title, location_label, start_at, end_at, "
        "timezone, capacity, terms_version, version, status, currency, declared_pay_minor, pay_unit, "
        "created_at, updated_at) VALUES (?, ?, 'C01', ?, 'Lugar', ?, ?, 'America/Santiago', ?, ?, 1, ?, "
        "'CLP', 2500000, 'JORNADA', ?, ?)",
        (
            faena_id,
            tenant_id,
            f"Faena {faena_id}",
            iso(start),
            iso(end),
            capacity,
            terms_version,
            status,
            iso(BASE),
            iso(BASE),
        ),
    )


def seed_transport(
    connection,
    option_id="TR1",
    faena_id="A",
    seats=2,
    resource_id=None,
    tenant_id="T01",
    resource_capacity=None,
):
    if resource_id is not None:
        connection.execute(
            "INSERT OR IGNORE INTO transport_resources (id, tenant_id, mode, label, capacity) "
            "VALUES (?, ?, 'BUS', 'Bus', ?)",
            (resource_id, tenant_id, resource_capacity or seats),
        )
    connection.execute(
        "INSERT INTO transport_options (id, tenant_id, faena_id, mode, pickup_zone, departure_at, seats, "
        "resource_id) VALUES (?, ?, ?, 'BUS', 'Centro', ?, ?, ?)",
        (option_id, tenant_id, faena_id, iso(BASE - timedelta(hours=2)), seats, resource_id),
    )


def offer_and_confirm(
    connection,
    assignment_id,
    worker_id,
    faena_id,
    tenant_id="T01",
    transport_option_id=None,
    terms_version=1,
):
    """Crea oferta ACCEPTED y recibo, y transiciona a CONFIRMADA por UPDATE (flujo real)."""
    connection.execute(
        "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, 'OFERTA_ENVIADA', 1, ?, ?)",
        (assignment_id, tenant_id, worker_id, faena_id, iso(BASE), iso(BASE)),
    )
    connection.execute(
        "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, prepared_at, sent_at, expires_at, "
        "state) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACCEPTED')",
        (
            f"O-{assignment_id}",
            tenant_id,
            assignment_id,
            terms_version,
            iso(BASE),
            iso(BASE),
            iso(BASE + timedelta(minutes=3)),
        ),
    )
    connection.execute(
        "INSERT INTO acceptance_receipts (id, tenant_id, assignment_id, offer_id, worker_id, terms_version, "
        "terms_hash, response_event_id, received_at, accepted_at) VALUES (?, ?, ?, ?, ?, ?, 'hash', ?, ?, ?)",
        (
            f"R-{assignment_id}",
            tenant_id,
            assignment_id,
            f"O-{assignment_id}",
            worker_id,
            terms_version,
            f"E-{assignment_id}",
            iso(BASE),
            iso(BASE),
        ),
    )
    connection.execute(
        "UPDATE assignments SET state = 'CONFIRMADA', acceptance_receipt_id = ?, transport_option_id = ?, "
        "confirmed_at = ?, updated_at = ? WHERE id = ?",
        (f"R-{assignment_id}", transport_option_id, iso(BASE), iso(BASE), assignment_id),
    )
