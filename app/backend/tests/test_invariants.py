"""C05 — SQL directo inválido rechazado por I1–I8, con rollback completo.

Las pruebas usan la base real migrada, no mocks (INTEGRACION_BACKEND §15.1).
"""

from __future__ import annotations

import sqlite3
from datetime import timedelta

import pytest

from conftest import (
    BASE,
    offer_and_confirm,
    seed_faena,
    seed_tenant,
    seed_transport,
    seed_worker,
)


def _setup(conn, capacity=2):
    seed_tenant(conn)
    seed_faena(conn, capacity=capacity)


def test_i1_no_hay_sobrecupo(conn):
    _setup(conn, capacity=2)
    for worker in ("W01", "W02", "W03"):
        seed_worker(conn, worker)

    offer_and_confirm(conn, "A1", "W01", "A")
    offer_and_confirm(conn, "A2", "W02", "A")
    with pytest.raises(sqlite3.IntegrityError, match="I1"):
        offer_and_confirm(conn, "A3", "W03", "A")

    confirmadas = conn.execute("SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'").fetchone()[0]
    assert confirmadas == 2


def test_i2_no_hay_doble_compromiso_superpuesto(conn):
    seed_tenant(conn)
    seed_faena(conn, "A", capacity=1, start_at=BASE, end_at=BASE + timedelta(hours=4))
    seed_faena(conn, "B", capacity=1, start_at=BASE + timedelta(hours=3), end_at=BASE + timedelta(hours=7))
    seed_worker(conn, "W01")

    offer_and_confirm(conn, "A1", "W01", "A")
    with pytest.raises(sqlite3.IntegrityError, match="I2"):
        offer_and_confirm(conn, "A2", "W01", "B")


def test_i2_permite_turnos_adyacentes(conn):
    seed_tenant(conn)
    seed_faena(conn, "A", capacity=1, start_at=BASE, end_at=BASE + timedelta(hours=4))
    seed_faena(conn, "B", capacity=1, start_at=BASE + timedelta(hours=4), end_at=BASE + timedelta(hours=8))
    seed_worker(conn, "W01")

    offer_and_confirm(conn, "A1", "W01", "A")
    offer_and_confirm(conn, "A2", "W01", "B")

    assert conn.execute("SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'").fetchone()[0] == 2


def test_i3_no_confirma_sin_recibo(conn):
    _setup(conn, capacity=2)
    seed_worker(conn, "W01")

    with pytest.raises(sqlite3.IntegrityError, match="I3"):
        conn.execute(
            "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
            "VALUES ('A1', 'T01', 'W01', 'A', 'CONFIRMADA', 1, ?, ?)",
            (BASE.isoformat(), BASE.isoformat()),
        )

    conn.execute(
        "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
        "VALUES ('A1', 'T01', 'W01', 'A', 'OFERTA_ENVIADA', 1, ?, ?)",
        (BASE.isoformat(), BASE.isoformat()),
    )
    with pytest.raises(sqlite3.IntegrityError, match="I3"):
        conn.execute("UPDATE assignments SET state = 'CONFIRMADA' WHERE id = 'A1'")


def test_i3_rechaza_aceptacion_de_otra_persona(conn):
    _setup(conn, capacity=2)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    offer_and_confirm(conn, "A1", "W01", "A")

    # El recibo pertenece a W01: reutilizarlo en una asignación de W02 debe fallar.
    conn.execute(
        "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
        "VALUES ('A2', 'T01', 'W02', 'A', 'OFERTA_ENVIADA', 1, ?, ?)",
        (BASE.isoformat(), BASE.isoformat()),
    )
    with pytest.raises(sqlite3.IntegrityError, match="I3"):
        conn.execute(
            "UPDATE assignments SET state = 'CONFIRMADA', acceptance_receipt_id = 'R-A1' WHERE id = 'A2'"
        )


def test_i4_una_sola_oferta_activa_por_vacante(conn):
    _setup(conn, capacity=2)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    for assignment, worker in (("A1", "W01"), ("A2", "W02")):
        conn.execute(
            "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, updated_at) "
            "VALUES (?, 'T01', ?, 'A', 'OFERTA_ENVIADA', 1, ?, ?)",
            (assignment, worker, BASE.isoformat(), BASE.isoformat()),
        )
    conn.execute(
        "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, vacancy_id, prepared_at, expires_at, state) "
        "VALUES ('O1', 'T01', 'A1', 1, 'V1', ?, ?, 'SENT')",
        (BASE.isoformat(), (BASE + timedelta(minutes=3)).isoformat()),
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, vacancy_id, prepared_at, expires_at, "
            "state) VALUES ('O2', 'T01', 'A2', 1, 'V1', ?, ?, 'SENT')",
            (BASE.isoformat(), (BASE + timedelta(minutes=3)).isoformat()),
        )


def test_i5_no_reduce_capacidad_bajo_ocupacion(conn):
    _setup(conn, capacity=2)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    offer_and_confirm(conn, "A1", "W01", "A")
    offer_and_confirm(conn, "A2", "W02", "A")

    with pytest.raises(sqlite3.IntegrityError, match="I5"):
        conn.execute("UPDATE faenas SET capacity = 1 WHERE id = 'A'")

    with pytest.raises(sqlite3.IntegrityError, match="I5"):
        conn.execute("UPDATE faenas SET status = 'CANCELLED' WHERE id = 'A'")

    assert conn.execute("SELECT capacity FROM faenas WHERE id = 'A'").fetchone()[0] == 2


def test_i6_webhook_repetido_no_se_crea(conn):
    _setup(conn)
    values = ("IN1", "WHATSAPP", "EVT-1", "T01", BASE.isoformat(), "hash")
    conn.execute(
        "INSERT INTO provider_inbox (id, provider, provider_event_id, tenant_id, received_at, payload_hash) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        values,
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO provider_inbox (id, provider, provider_event_id, tenant_id, received_at, payload_hash) "
            "VALUES ('IN2', ?, ?, ?, ?, ?)",
            values[1:],
        )


def test_i7_llegada_unica_por_local_id_y_assignment(conn):
    _setup(conn, capacity=2)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    offer_and_confirm(conn, "A1", "W01", "A")
    offer_and_confirm(conn, "A2", "W02", "A")

    def arrival(arrival_id, local_id, assignment_id):
        conn.execute(
            "INSERT INTO arrivals (id, tenant_id, local_id, assignment_id, actor_id, client_occurred_at, "
            "server_recorded_at, demo_run_id, version) VALUES (?, 'T01', ?, ?, 'W01', ?, ?, 'RUN1', 1)",
            (arrival_id, local_id, assignment_id, BASE.isoformat(), BASE.isoformat()),
        )

    arrival("L1", "LOCAL-1", "A1")
    with pytest.raises(sqlite3.IntegrityError):
        arrival("L2", "LOCAL-1", "A2")
    with pytest.raises(sqlite3.IntegrityError):
        arrival("L3", "LOCAL-3", "A1")


def test_i8_no_excede_asientos_ni_recurso(conn):
    _setup(conn, capacity=4)
    seed_worker(conn, "W01")
    seed_worker(conn, "W02")
    seed_transport(conn, "TR1", seats=1, resource_id="R1", resource_capacity=2)

    offer_and_confirm(conn, "A1", "W01", "A", transport_option_id="TR1")
    with pytest.raises(sqlite3.IntegrityError, match="I8"):
        offer_and_confirm(conn, "A2", "W02", "A", transport_option_id="TR1")

    seed_transport(conn, "TR2", seats=2, resource_id="R2", resource_capacity=1)
    seed_transport(conn, "TR3", seats=2, resource_id="R2", resource_capacity=1)
    seed_worker(conn, "W03")
    seed_worker(conn, "W04")
    offer_and_confirm(conn, "B1", "W03", "A", transport_option_id="TR2")
    with pytest.raises(sqlite3.IntegrityError, match="I8"):
        offer_and_confirm(conn, "B2", "W04", "A", transport_option_id="TR3")
