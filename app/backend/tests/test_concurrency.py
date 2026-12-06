"""C03 — 2 cupos y 3 aceptaciones concurrentes, 20 repeticiones, cero sobrecupos.

Usa conexiones independientes y una barrera para forzar la carrera real. ``BEGIN IMMEDIATE``
serializa la escritura; los triggers I1/I2/I3 impiden cualquier exceso.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from conftest import BASE, seed_tenant, seed_transport
from yunta.contracts.clock import FrozenClock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect
from yunta.persistence.migrator import apply_migrations
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
from yunta.services import recovery
from yunta.services import workers as workers_svc

TENANT = "T01"
WORKERS = ("W01", "W02", "W03")


def _prepare(db_path):
    conn = connect(db_path)
    try:
        apply_migrations(conn)
        seed_tenant(conn)
        start = BASE + timedelta(days=2)
        draft = faenas_svc.create_faena(
            conn,
            _clock(),
            tenant_id=TENANT,
            contractor_id="C01",
            title="Faena concurrente",
            location_label="Lugar",
            start_at=start,
            end_at=start + timedelta(hours=4),
            timezone="America/Santiago",
            capacity=2,
            currency="CLP",
            declared_pay_minor=2_500_000,
            pay_unit="JORNADA",
            faena_id="A",
        )
        faenas_svc.publish_faena(
            conn, _clock(), faena_id="A", tenant_id=TENANT, expected_version=draft["version"]
        )
        offers = []
        for worker in WORKERS:
            workers_svc.create_worker(
                conn, _clock(), tenant_id=TENANT, alias=worker, opt_in=True, worker_id=worker
            )
            offers.append(
                cupos.offer(conn, _clock(), tenant_id=TENANT, faena_id="A", worker_id=worker)["id"]
            )
        return offers
    finally:
        conn.close()


def _clock() -> FrozenClock:
    return FrozenClock(BASE)


def _accept(db_path, assignment_id, worker_id, barrier):
    conn = connect(db_path)
    try:
        barrier.wait(timeout=10)
        return cupos.accept(
            conn,
            _clock(),
            assignment_id=assignment_id,
            worker_id=worker_id,
            tenant_id=TENANT,
            terms_version=1,
            opt_in_waitlist=True,
        )["state"]
    finally:
        conn.close()


def test_c03_tres_aceptaciones_concurrentes(tmp_path):
    repetitions = 20
    for index in range(repetitions):
        db_path = tmp_path / f"race-{index}.sqlite"
        offers = _prepare(db_path)
        barrier = threading.Barrier(len(WORKERS))
        with ThreadPoolExecutor(max_workers=len(WORKERS)) as pool:
            futures = [
                pool.submit(_accept, db_path, offers[i], WORKERS[i], barrier)
                for i in range(len(WORKERS))
            ]
            states = [future.result(timeout=30) for future in futures]

        assert states.count("CONFIRMADA") == 2, states
        assert states.count("EN_ESPERA") == 1, states

        conn = connect(db_path)
        try:
            confirmed = conn.execute(
                "SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'"
            ).fetchone()[0]
            waiting = conn.execute("SELECT COUNT(*) FROM waitlist WHERE state = 'EN_ESPERA'").fetchone()[0]
            capacity = conn.execute("SELECT capacity FROM faenas WHERE id = 'A'").fetchone()[0]
            assert confirmed == 2
            assert waiting == 1
            assert confirmed <= capacity
        finally:
            conn.close()


def _prepare_overlapping(db_path):
    """Un trabajador con ofertas vivas en A y B, que se superponen en horario."""
    conn = connect(db_path)
    try:
        apply_migrations(conn)
        seed_tenant(conn)
        workers_svc.create_worker(
            conn, _clock(), tenant_id=TENANT, alias="W01", opt_in=True, worker_id="W01"
        )
        start = BASE + timedelta(days=2)
        offers = []
        for faena_id in ("A", "B"):
            draft = faenas_svc.create_faena(
                conn,
                _clock(),
                tenant_id=TENANT,
                contractor_id="C01",
                title=f"Faena {faena_id}",
                location_label="Lugar",
                start_at=start,
                end_at=start + timedelta(hours=4),
                timezone="America/Santiago",
                capacity=2,
                currency="CLP",
                declared_pay_minor=2_500_000,
                pay_unit="JORNADA",
                faena_id=faena_id,
            )
            faenas_svc.publish_faena(
                conn, _clock(), faena_id=faena_id, tenant_id=TENANT, expected_version=draft["version"]
            )
            offers.append(
                cupos.offer(conn, _clock(), tenant_id=TENANT, faena_id=faena_id, worker_id="W01")["id"]
            )
        return offers
    finally:
        conn.close()


def _accept_or_error(db_path, assignment_id, barrier):
    try:
        return _accept(db_path, assignment_id, "W01", barrier)
    except YuntaError as exc:
        return exc.code.value


def test_c04_aceptaciones_simultaneas_superpuestas(tmp_path):
    """C04 concurrente: una confirmada, la otra BLOQUEADA sin oferta viva (D18), 20 repeticiones."""
    for index in range(20):
        db_path = tmp_path / f"overlap-{index}.sqlite"
        offers = _prepare_overlapping(db_path)
        barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(_accept_or_error, db_path, offer_id, barrier) for offer_id in offers]
            answers = sorted(future.result(timeout=30) for future in futures)

        assert answers == sorted(["CONFIRMADA", ErrorCode.DOUBLE_COMMITMENT.value]), answers
        conn = connect(db_path)
        try:
            states = sorted(row[0] for row in conn.execute("SELECT state FROM assignments"))
            assert states == ["BLOQUEADA", "CONFIRMADA"], states
            live = conn.execute(
                "SELECT COUNT(*) FROM offers o JOIN assignments a ON a.id = o.assignment_id "
                "WHERE a.state = 'BLOQUEADA' AND o.state IN ('PREPARED', 'SENT')"
            ).fetchone()[0]
            assert live == 0
        finally:
            conn.close()


def test_recovery_concurrente_crea_una_sola_oferta_activa(tmp_path):
    db_path = tmp_path / "recovery-race.sqlite"
    conn = connect(db_path)
    try:
        apply_migrations(conn)
        seed_tenant(conn)
        for worker in WORKERS:
            workers_svc.create_worker(
                conn, _clock(), tenant_id=TENANT, alias=worker, opt_in=True, worker_id=worker
            )
        start = BASE + timedelta(days=2)
        draft = faenas_svc.create_faena(
            conn,
            _clock(),
            tenant_id=TENANT,
            contractor_id="C01",
            title="Faena recuperación concurrente",
            location_label="Lugar sintético",
            start_at=start,
            end_at=start + timedelta(hours=4),
            timezone="America/Santiago",
            capacity=1,
            currency="CLP",
            declared_pay_minor=2_500_000,
            pay_unit="JORNADA",
            faena_id="A",
        )
        faenas_svc.publish_faena(
            conn, _clock(), faena_id="A", tenant_id=TENANT, expected_version=draft["version"]
        )
        seed_transport(conn, "TR-A", "A", seats=1, resource_id="BUS-A")
        first = cupos.offer(conn, _clock(), tenant_id=TENANT, faena_id="A", worker_id="W01")
        cupos.accept(
            conn, _clock(), assignment_id=first["id"], worker_id="W01", tenant_id=TENANT,
            terms_version=1,
        )
        for worker in ("W02", "W03"):
            offered = cupos.offer(conn, _clock(), tenant_id=TENANT, faena_id="A", worker_id=worker)
            cupos.accept(
                conn, _clock(), assignment_id=offered["id"], worker_id=worker, tenant_id=TENANT,
                terms_version=1, opt_in_waitlist=True,
            )
        cupos.cancel(conn, _clock(), assignment_id=first["id"], worker_id="W01", tenant_id=TENANT)
    finally:
        conn.close()

    barrier = threading.Barrier(2)

    def run_recovery():
        local = connect(db_path)
        try:
            barrier.wait(timeout=10)
            return recovery.recover(local, _clock(), tenant_id=TENANT, faena_id="A")
        finally:
            local.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(run_recovery) for _ in range(2)]
        outcomes = [future.result(timeout=20)[0] for future in results]

    assert {row["state"] for row in outcomes} == {"OFFERED"}
    assert len({row["offer_id"] for row in outcomes}) == 1
    conn = connect(db_path)
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM offers WHERE vacancy_id IS NOT NULL AND state IN ('PREPARED', 'SENT')"
        ).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM recovery_attempts WHERE outcome = 'PENDING'").fetchone()[0] == 1
    finally:
        conn.close()


def test_offer_idempotency_serializes_identical_concurrent_commands(tmp_path):
    db_path = tmp_path / "offer-idempotency-race.sqlite"
    conn = connect(db_path)
    try:
        apply_migrations(conn)
        seed_tenant(conn)
        workers_svc.create_worker(
            conn, _clock(), tenant_id=TENANT, alias="W01", opt_in=True, worker_id="W01"
        )
        start = BASE + timedelta(days=2)
        draft = faenas_svc.create_faena(
            conn,
            _clock(),
            tenant_id=TENANT,
            contractor_id="C01",
            title="Faena idempotente",
            location_label="Lugar sintético",
            start_at=start,
            end_at=start + timedelta(hours=4),
            timezone="America/Santiago",
            capacity=1,
            currency="CLP",
            declared_pay_minor=2_500_000,
            pay_unit="JORNADA",
            faena_id="A",
        )
        faenas_svc.publish_faena(
            conn, _clock(), faena_id="A", tenant_id=TENANT, expected_version=draft["version"]
        )
    finally:
        conn.close()

    barrier = threading.Barrier(2)

    def run_offer():
        local = connect(db_path)
        try:
            barrier.wait(timeout=10)
            return cupos.offer(
                local,
                _clock(),
                tenant_id=TENANT,
                faena_id="A",
                worker_id="W01",
                idempotency_key="same-command",
            )
        finally:
            local.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(run_offer) for _ in range(2)]
        assignments = [future.result(timeout=20) for future in results]
    assert len({row["id"] for row in assignments}) == 1
    conn = connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM idempotency_keys").fetchone()[0] == 1
    finally:
        conn.close()
