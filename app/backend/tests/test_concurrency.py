"""C03 — 2 cupos y 3 aceptaciones concurrentes, 20 repeticiones, cero sobrecupos.

Usa conexiones independientes y una barrera para forzar la carrera real. ``BEGIN IMMEDIATE``
serializa la escritura; los triggers I1/I2/I3 impiden cualquier exceso.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from conftest import BASE, seed_tenant
from yunta.contracts.clock import FrozenClock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect
from yunta.persistence.migrator import apply_migrations
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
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
                conn, _clock(), tenant_id=TENANT, alias=worker, worker_id=worker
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
        workers_svc.create_worker(conn, _clock(), tenant_id=TENANT, alias="W01", worker_id="W01")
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
