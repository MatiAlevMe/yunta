"""H3 — idempotencia, outbox, canal ambiguo y puertos (C06, C10, C11, C17, C18)."""

from __future__ import annotations

import threading
from datetime import timedelta

import pytest

from conftest import BASE, seed_tenant, seed_transport
from yunta.contracts.enums import DeliveryState
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability, SendResult
from yunta.db import connect
from yunta.integrations.base import SimulatedChannel
from yunta.integrations.registry import PortRegistry
from yunta.jobs.outbox import dispatch_pending, handle_callback
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
from yunta.services import recovery
from yunta.services import workers as workers_svc

TENANT = "T01"
START = BASE + timedelta(days=2)


def make_worker(conn, clock, worker_id="W01"):
    return workers_svc.create_worker(
        conn, clock, tenant_id=TENANT, alias=worker_id, opt_in=True, worker_id=worker_id
    )


def make_faena(conn, clock, faena_id="A", capacity=1):
    draft = faenas_svc.create_faena(
        conn,
        clock,
        tenant_id=TENANT,
        contractor_id="C01",
        title=f"Faena {faena_id}",
        location_label="Lugar",
        start_at=START,
        end_at=START + timedelta(hours=4),
        timezone="America/Santiago",
        capacity=capacity,
        currency="CLP",
        declared_pay_minor=2_500_000,
        pay_unit="JORNADA",
        faena_id=faena_id,
    )
    return faenas_svc.publish_faena(
        conn, clock, faena_id=faena_id, tenant_id=TENANT, expected_version=draft["version"]
    )


def setup(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_faena(conn, clock, "A", capacity=2)
    make_faena(conn, clock, "B", capacity=2)


def test_conexion_se_cierra_en_otro_hilo(tmp_path):
    """FastAPI puede crear y cerrar la dependencia sync en hilos distintos del threadpool."""
    conn = connect(tmp_path / "cross-thread.sqlite")
    assert conn.execute("SELECT 1").fetchone()[0] == 1
    worker = threading.Thread(target=conn.close)
    worker.start()
    worker.join(timeout=5)
    assert not worker.is_alive()


def test_c06_replay_de_oferta_devuelve_lo_mismo(conn, clock):
    setup(conn, clock)
    first = cupos.offer(
        conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01", idempotency_key="k-oferta"
    )
    second = cupos.offer(
        conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01", idempotency_key="k-oferta"
    )
    assert first["id"] == second["id"]
    assert conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 1
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM operational_events WHERE type = 'assignment.offered'"
        ).fetchone()[0]
        == 1
    )
    assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 1


def test_recovery_dos_vacantes_convoca_trabajadores_distintos_y_suprime_ofertas_viejas(conn, clock):
    seed_tenant(conn)
    make_faena(conn, clock, "A", capacity=2)
    seed_transport(conn, "TR-A", "A", seats=2)
    for index in range(1, 5):
        worker_id = f"W{index:02d}"
        make_worker(conn, clock, worker_id)
        assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id=worker_id)
        accepted = cupos.accept(
            conn, clock, tenant_id=TENANT, worker_id=worker_id, assignment_id=assignment["id"],
            terms_version=1, opt_in_waitlist=index > 2,
        )
        assert accepted["state"] == ("CONFIRMADA" if index <= 2 else "EN_ESPERA")

    for row in conn.execute("SELECT id, worker_id FROM assignments WHERE state = 'CONFIRMADA'").fetchall():
        cupos.cancel(conn, clock, tenant_id=TENANT, assignment_id=row["id"], worker_id=row["worker_id"])

    results = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert len(results) == 2
    assert {item["worker_id"] for item in results} == {"W03", "W04"}
    dispatch_pending(conn, clock, SimulatedChannel(DeliveryState.DELIVERED))
    sent_offers = conn.execute(
        "SELECT template_code, recipient_ref FROM outbox "
        "WHERE state = 'SENT' AND template_code IN ('assignment.offered', 'recovery.offered')"
    ).fetchall()
    assert {tuple(row) for row in sent_offers} == {("recovery.offered", "W03"), ("recovery.offered", "W04")}


def test_c06_misma_clave_otro_payload_devuelve_409(conn, clock):
    setup(conn, clock)
    cupos.offer(
        conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01", idempotency_key="k-oferta"
    )
    with pytest.raises(YuntaError) as exc:
        cupos.offer(
            conn, clock, tenant_id=TENANT, faena_id="B", worker_id="W01", idempotency_key="k-oferta"
        )
    assert exc.value.code is ErrorCode.IDEMPOTENCY_KEY_CONFLICT
    assert exc.value.http_status == 409


def test_c06_replay_de_aceptacion_devuelve_mismo_recibo(conn, clock):
    setup(conn, clock)
    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    first = cupos.accept(
        conn,
        clock,
        assignment_id=assignment["id"],
        worker_id="W01",
        tenant_id=TENANT,
        terms_version=1,
        idempotency_key="k-aceptar",
    )
    second = cupos.accept(
        conn,
        clock,
        assignment_id=assignment["id"],
        worker_id="W01",
        tenant_id=TENANT,
        terms_version=1,
        idempotency_key="k-aceptar",
    )
    assert first["receipt"]["id"] == second["receipt"]["id"]
    assert conn.execute("SELECT COUNT(*) FROM acceptance_receipts").fetchone()[0] == 1
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM operational_events WHERE type = 'assignment.confirmed'"
        ).fetchone()[0]
        == 1
    )

    with pytest.raises(YuntaError) as exc:
        cupos.accept(
            conn,
            clock,
            assignment_id=assignment["id"],
            worker_id="W01",
            tenant_id=TENANT,
            terms_version=1,
            opt_in_waitlist=True,
            idempotency_key="k-aceptar",
        )
    assert exc.value.code is ErrorCode.IDEMPOTENCY_KEY_CONFLICT


def test_c10_outbox_sobrevive_al_reinicio_y_se_procesa_una_vez(tmp_path, clock):
    db_path = tmp_path / "outbox.sqlite"
    conn = connect(db_path)
    from yunta.persistence.migrator import apply_migrations

    apply_migrations(conn)
    setup(conn, clock)
    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    cupos.accept(
        conn, clock, assignment_id=assignment["id"], worker_id="W01", tenant_id=TENANT, terms_version=1
    )
    assert conn.execute("SELECT COUNT(*) FROM outbox WHERE state = 'PENDING'").fetchone()[0] >= 1
    conn.close()

    conn = connect(db_path)
    channel = SimulatedChannel(DeliveryState.DELIVERED)
    result = dispatch_pending(conn, clock, channel)
    assert result["sent"] >= 1
    assert conn.execute(
        "SELECT COUNT(*) FROM outbox o WHERE o.state IN ('PENDING', 'FAILED') "
        "AND NOT EXISTS (SELECT 1 FROM outbox_suppressions s WHERE s.outbox_id = o.id)"
    ).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM outbox WHERE state = 'SENT'").fetchone()[0] >= 1
    assert conn.execute("SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'").fetchone()[0] == 1

    again = dispatch_pending(conn, clock, channel)
    assert again == {"sent": 0, "failed": 0, "unknown": 0}


def test_outbox_suppresses_offer_after_contact_consent_is_revoked(conn, clock):
    setup(conn, clock)
    cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    workers_svc.update_worker(
        conn,
        clock,
        tenant_id=TENANT,
        worker_id="W01",
        expected_profile_version=1,
        changes={"opt_in": False},
    )
    channel = SimulatedChannel(DeliveryState.DELIVERED)
    result = dispatch_pending(conn, clock, channel)
    assert result == {"sent": 0, "failed": 0, "unknown": 0}
    assert channel.calls == 0
    reason = conn.execute("SELECT reason FROM outbox_suppressions").fetchone()[0]
    assert reason == "CONTACT_NOT_ALLOWED"
    assert dispatch_pending(conn, clock, channel) == {"sent": 0, "failed": 0, "unknown": 0}
    assert channel.calls == 0
    conn.close()


def test_c11_envio_ambiguo_no_confirma_ni_reintenta_a_ciegas(conn, clock):
    setup(conn, clock)
    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")

    channel = SimulatedChannel(DeliveryState.SUBMITTED)
    first = dispatch_pending(conn, clock, channel)
    assert first["unknown"] == 1
    assert conn.execute("SELECT state FROM outbox").fetchone()[0] == "UNKNOWN"
    assert cupos.get_assignment(conn, assignment["id"])["state"] == "OFERTA_ENVIADA"

    second = dispatch_pending(conn, clock, channel)
    assert second == {"sent": 0, "failed": 0, "unknown": 0}

    first_callback = handle_callback(
        conn,
        provider="whatsapp",
        provider_event_id="EVT-1",
        tenant_id=TENANT,
        payload_hash="hash",
        received_at=clock.now(),
    )
    repeated = handle_callback(
        conn,
        provider="whatsapp",
        provider_event_id="EVT-1",
        tenant_id=TENANT,
        payload_hash="hash",
        received_at=clock.now(),
    )
    assert first_callback["duplicate"] is False
    assert repeated["duplicate"] is True
    assert cupos.get_assignment(conn, assignment["id"])["state"] == "OFERTA_ENVIADA"


class FakeOptimizer:
    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot):
        return {"proposals": [], "snapshot_hash": snapshot.get("hash")}


class FakeProfile:
    capability = Capability.PROFILE_AGENT

    def available(self) -> bool:
        return True

    def propose_patch(self, session):
        return {"changes": [], "requires_confirmation": True}


class FakeChannel:
    capability = Capability.CHANNEL

    def available(self) -> bool:
        return True

    def send(self, recipient_ref, template_code, payload):
        return SendResult(DeliveryState.DELIVERED, provider_message_id="fake-1")


class FakeSource:
    capability = Capability.SOURCE

    def available(self) -> bool:
        return True

    def fetch(self, reference):
        return {"reference": reference, "cached": True}


def test_c17_puertos_reemplazables_sin_autoaceptar(conn, clock):
    setup(conn, clock)
    registry = PortRegistry()
    for port in (FakeOptimizer(), FakeProfile(), FakeChannel(), FakeSource()):
        registry.register(port.capability, port)

    assert registry.call(Capability.OPTIMIZER, "propose", {"hash": "h"}, expected=dict)["snapshot_hash"] == "h"
    assert registry.call(Capability.PROFILE_AGENT, "propose_patch", {}, expected=dict)["requires_confirmation"] is True
    assert registry.call(Capability.SOURCE, "fetch", "doc", expected=dict)["cached"] is True

    assignment = cupos.offer(conn, clock, tenant_id=TENANT, faena_id="A", worker_id="W01")
    result = registry.call(Capability.CHANNEL, "send", "W01", "assignment.offered", {}, expected=SendResult)
    assert result.state is DeliveryState.DELIVERED
    # Enviar no confirma por sí solo.
    assert cupos.get_assignment(conn, assignment["id"])["state"] == "OFERTA_ENVIADA"


class TimeoutOptimizer:
    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot):
        raise TimeoutError("sin respuesta")


class InvalidOptimizer:
    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot):
        return ["no", "es", "un", "dict"]


def test_c18_capacidades_deshabilitadas_timeout_y_resultado_invalido():
    registry = PortRegistry()
    assert registry.available(Capability.CHANNEL) is False
    assert registry.capabilities()["channel"] is False
    with pytest.raises(YuntaError) as exc:
        registry.call(Capability.CHANNEL, "send", "W01", "x", {})
    assert exc.value.code is ErrorCode.PROVIDER_UNAVAILABLE
    assert exc.value.http_status == 503

    registry.register(Capability.OPTIMIZER, TimeoutOptimizer())
    with pytest.raises(YuntaError) as exc:
        registry.call(Capability.OPTIMIZER, "propose", {})
    assert exc.value.retryable is True

    registry.register(Capability.OPTIMIZER, InvalidOptimizer())
    with pytest.raises(YuntaError) as exc:
        registry.call(Capability.OPTIMIZER, "propose", {}, expected=dict)
    assert exc.value.code is ErrorCode.PROVIDER_UNAVAILABLE
    assert "resultado" in exc.value.message.lower() or "Resultado" in exc.value.message
