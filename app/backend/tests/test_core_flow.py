"""H2 — servicios de dominio: faenas, cupos, recuperación, llegadas y panel.

C02–C04, C07–C09, C13, C22 y C23 (INTEGRACION_BACKEND §15.1).
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from conftest import BASE, seed_tenant, seed_transport
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.services import arrivals as arrivals_svc
from yunta.services import assignments as cupos
from yunta.services import faenas as faenas_svc
from yunta.services import recovery
from yunta.services import workers as workers_svc
from yunta.services.dashboard import dashboard

TENANT = "T01"
START = BASE + timedelta(days=2)


def make_worker(conn, clock, worker_id="W01", skills=(), opt_in=True):
    return workers_svc.create_worker(
        conn,
        clock,
        tenant_id=TENANT,
        alias=f"Alias {worker_id}",
        skills=tuple(skills),
        opt_in=opt_in,
        worker_id=worker_id,
    )


def make_faena(conn, clock, faena_id="A", capacity=1, start=START, skills=(), publish=True):
    draft = faenas_svc.create_faena(
        conn,
        clock,
        tenant_id=TENANT,
        contractor_id="C01",
        title=f"Faena {faena_id}",
        location_label="Lugar",
        start_at=start,
        end_at=start + timedelta(hours=4),
        timezone="America/Santiago",
        capacity=capacity,
        currency="CLP",
        declared_pay_minor=2_500_000,
        pay_unit="JORNADA",
        required_skills=tuple(skills),
        faena_id=faena_id,
    )
    if not publish:
        return draft
    return faenas_svc.publish_faena(
        conn, clock, faena_id=faena_id, tenant_id=TENANT, expected_version=draft["version"]
    )


def offer(conn, clock, faena_id, worker_id):
    return cupos.offer(conn, clock, tenant_id=TENANT, faena_id=faena_id, worker_id=worker_id)


def accept(conn, clock, assignment_id, worker_id, terms_version=1, opt_in=False, transport_id=None):
    return cupos.accept(
        conn,
        clock,
        assignment_id=assignment_id,
        worker_id=worker_id,
        tenant_id=TENANT,
        terms_version=terms_version,
        opt_in_waitlist=opt_in,
        transport_option_id=transport_id,
    )


def test_c02_crear_trabajador_faena_publicar_y_panel(conn, clock):
    seed_tenant(conn)
    worker = make_worker(conn, clock, "W01", skills=("COSECHA",))
    assert worker["profile_version"] == 1

    draft = make_faena(conn, clock, "A", capacity=2, skills=("COSECHA",), publish=False)
    assert draft["status"] == "DRAFT"
    assert draft["terms_hash"] is None

    published = faenas_svc.publish_faena(
        conn, clock, faena_id="A", tenant_id=TENANT, expected_version=draft["version"]
    )
    assert published["status"] == "PUBLISHED"
    assert published["version"] == 2
    assert len(published["terms_hash"]) == 64

    panel = dashboard(conn, TENANT)
    assert panel["faenas"][0]["capacity"] == 2
    assert panel["faenas"][0]["confirmed"] == 0
    assert panel["faenas"][0]["remaining"] == 2

    terms = conn.execute("SELECT * FROM faena_terms WHERE faena_id = 'A'").fetchone()
    assert terms["terms_hash"] == published["terms_hash"]
    assert terms["terms_version"] == 1


def test_c13_compatibilidad_explicita_y_version_de_perfil(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01", skills=("COSECHA",))
    make_faena(conn, clock, "A", skills=("PODA",))

    with pytest.raises(YuntaError) as exc:
        offer(conn, clock, "A", "W01")
    assert exc.value.code is ErrorCode.VALIDATION_ERROR
    assert exc.value.details["reasons"] == ["MISSING_SKILL"]
    assert exc.value.details["missing_fields"] == ["PODA"]

    make_faena(conn, clock, "B", skills=("MAGIA",))
    with pytest.raises(YuntaError) as exc:
        offer(conn, clock, "B", "W01")
    assert exc.value.details["reasons"] == ["UNKNOWN_SKILL"]

    with pytest.raises(YuntaError) as exc:
        workers_svc.update_worker(
            conn,
            clock,
            worker_id="W01",
            tenant_id=TENANT,
            expected_profile_version=99,
            changes={"skills_declared": ("PODA",)},
        )
    assert exc.value.code is ErrorCode.CONFLICT


def test_c04_doble_compromiso_y_turno_adyacente(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_faena(conn, clock, "A", capacity=1)
    make_faena(conn, clock, "B", capacity=1, start=START + timedelta(hours=2))
    make_faena(conn, clock, "C", capacity=1, start=START + timedelta(hours=4))

    first = offer(conn, clock, "A", "W01")
    accept(conn, clock, first["id"], "W01")

    overlapping = offer(conn, clock, "B", "W01")
    with pytest.raises(YuntaError) as exc:
        accept(conn, clock, overlapping["id"], "W01")
    assert exc.value.code is ErrorCode.DOUBLE_COMMITMENT
    assert cupos.get_assignment(conn, overlapping["id"])["state"] == "BLOQUEADA"

    adjacent = offer(conn, clock, "C", "W01")
    result = accept(conn, clock, adjacent["id"], "W01")
    assert result["state"] == "CONFIRMADA"


def test_c07_expiracion_cutoff_y_sin_confirmacion_por_silencio(conn, clock):
    seed_tenant(conn)
    for worker in ("W01", "W02", "W03"):
        make_worker(conn, clock, worker)
    make_faena(conn, clock, "A", capacity=1)

    first = offer(conn, clock, "A", "W01")
    second = offer(conn, clock, "A", "W02")
    accept(conn, clock, first["id"], "W01")
    waiting = accept(conn, clock, second["id"], "W02", opt_in=True)
    assert waiting["state"] == "EN_ESPERA"

    clock.advance(timedelta(minutes=4))
    cupos.expire_due(conn, clock)
    assert cupos.get_assignment(conn, first["id"])["state"] == "CONFIRMADA"
    assert cupos.get_assignment(conn, second["id"])["state"] == "EN_ESPERA"
    assert conn.execute("SELECT COUNT(*) FROM waitlist WHERE state = 'EN_ESPERA'").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'").fetchone()[0] == 1

    third = offer(conn, clock, "A", "W03")
    rejected = accept(conn, clock, third["id"], "W03")
    assert rejected["state"] == "RECHAZADA"

    make_faena(conn, clock, "D", capacity=1)
    make_worker(conn, clock, "W04")
    expired = offer(conn, clock, "D", "W04")
    clock.advance(timedelta(minutes=4))
    with pytest.raises(YuntaError) as exc:
        accept(conn, clock, expired["id"], "W04")
    assert exc.value.code is ErrorCode.OFFER_EXPIRED
    assert cupos.get_assignment(conn, expired["id"])["state"] == "EXPIRADA"

    make_faena(conn, clock, "E", capacity=1, start=clock.now() + timedelta(minutes=10))
    make_worker(conn, clock, "W05")
    with pytest.raises(YuntaError) as exc:
        offer(conn, clock, "E", "W05")
    assert exc.value.code is ErrorCode.CONFLICT


def test_c08_recuperacion_fifo_una_sola_oferta_y_reemplazo(conn, clock):
    seed_tenant(conn)
    for worker in ("W01", "W02", "W03"):
        make_worker(conn, clock, worker)
    make_faena(conn, clock, "A", capacity=1)
    seed_transport(conn, "TR-A", "A", seats=1, resource_id="BUS-A")

    first = offer(conn, clock, "A", "W01")
    accept(conn, clock, first["id"], "W01")

    second = offer(conn, clock, "A", "W02")
    accept(conn, clock, second["id"], "W02", opt_in=True)
    clock.advance(timedelta(seconds=1))
    third = offer(conn, clock, "A", "W03")
    accept(conn, clock, third["id"], "W03", opt_in=True)

    cancelled = cupos.cancel(conn, clock, assignment_id=first["id"], worker_id="W01", tenant_id=TENANT)
    vacancy_id = cancelled["vacancy_id"]
    assert vacancy_id is not None

    recovered = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert recovered[0]["state"] == "OFFERED"
    assert recovered[0]["worker_id"] == "W02"

    again = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert again[0]["offer_id"] == recovered[0]["offer_id"]
    assert conn.execute("SELECT COUNT(*) FROM offers WHERE vacancy_id = ?", (vacancy_id,)).fetchone()[0] == 1

    cupos.decline(conn, clock, assignment_id=second["id"], worker_id="W02", tenant_id=TENANT)
    next_candidate = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert next_candidate[0]["worker_id"] == "W03"

    confirmed = accept(conn, clock, third["id"], "W03")
    assert confirmed["state"] == "CONFIRMADA"
    vacancy = conn.execute("SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)).fetchone()
    assert vacancy["state"] == "FILLED"
    assert vacancy["recovered_assignment_id"] == third["id"]
    assert conn.execute("SELECT COUNT(*) FROM assignments WHERE state = 'CONFIRMADA'").fetchone()[0] == 1

    with pytest.raises(YuntaError):
        cupos.cancel(conn, clock, assignment_id=first["id"], worker_id="W01", tenant_id=TENANT)


def test_recuperacion_vencida_conserva_la_espera_y_no_cierra_la_vacante(conn, clock):
    """ADR 0003 D3: que una oferta de recuperación venza no saca a la persona de la espera."""
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_worker(conn, clock, "W02")
    make_faena(conn, clock, "A", capacity=1)
    seed_transport(conn, "TR-A", "A", seats=1, resource_id="BUS-A")

    first = offer(conn, clock, "A", "W01")
    accept(conn, clock, first["id"], "W01")
    waiting = offer(conn, clock, "A", "W02")
    accept(conn, clock, waiting["id"], "W02", opt_in=True)

    cancelled = cupos.cancel(conn, clock, assignment_id=first["id"], worker_id="W01", tenant_id=TENANT)
    vacancy_id = cancelled["vacancy_id"]
    offered = recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")
    assert offered[0]["worker_id"] == "W02"

    clock.advance(timedelta(minutes=10))
    recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")

    waitlist = conn.execute(
        "SELECT * FROM waitlist WHERE worker_id = 'W02' AND faena_id = 'A'"
    ).fetchone()
    assert waitlist["state"] == "EN_ESPERA", waitlist["state"]
    vacancy = conn.execute("SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)).fetchone()
    assert vacancy["state"] != "OFFERED", vacancy["state"]
    attempt = conn.execute(
        "SELECT * FROM recovery_attempts WHERE vacancy_id = ? AND worker_id = 'W02'", (vacancy_id,)
    ).fetchone()
    assert attempt["outcome"] == "EXPIRED", attempt["outcome"]


def test_c09_plaza_llenada_por_otra_via_cierra_la_vacante(conn, clock):
    seed_tenant(conn)
    for worker in ("W01", "W02", "W03"):
        make_worker(conn, clock, worker)
    make_faena(conn, clock, "A", capacity=1)
    seed_transport(conn, "TR-A", "A", seats=1, resource_id="BUS-A")

    first = offer(conn, clock, "A", "W01")
    accept(conn, clock, first["id"], "W01")
    waiting = offer(conn, clock, "A", "W02")
    accept(conn, clock, waiting["id"], "W02", opt_in=True)

    cancelled = cupos.cancel(conn, clock, assignment_id=first["id"], worker_id="W01", tenant_id=TENANT)
    vacancy_id = cancelled["vacancy_id"]
    recovery.recover(conn, clock, tenant_id=TENANT, faena_id="A")

    regular = offer(conn, clock, "A", "W03")
    accept(conn, clock, regular["id"], "W03")

    result = accept(conn, clock, waiting["id"], "W02", opt_in=True)
    assert result["state"] == "EN_ESPERA"

    vacancy = conn.execute("SELECT * FROM vacancies WHERE id = ?", (vacancy_id,)).fetchone()
    assert vacancy["state"] == "CLOSED"
    assert vacancy["recovered_assignment_id"] is None
    assert dashboard(conn, TENANT)["faenas"][0]["confirmed"] == 1


def test_c22_cambios_materiales_y_capacidad_con_compromisos(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_worker(conn, clock, "W02")
    make_faena(conn, clock, "A", capacity=2)
    assignment = offer(conn, clock, "A", "W01")
    accept(conn, clock, assignment["id"], "W01")
    second = offer(conn, clock, "A", "W02")
    accept(conn, clock, second["id"], "W02")

    with pytest.raises(YuntaError) as exc:
        faenas_svc.update_faena(
            conn, clock, faena_id="A", tenant_id=TENANT, expected_version=2, changes={"capacity": 1}
        )
    assert exc.value.code is ErrorCode.CAPACITY_EXCEEDED

    with pytest.raises(YuntaError) as exc:
        faenas_svc.update_faena(
            conn,
            clock,
            faena_id="A",
            tenant_id=TENANT,
            expected_version=2,
            changes={"declared_pay_minor": 3_000_000},
        )
    assert exc.value.code is ErrorCode.TERMS_CHANGED

    with pytest.raises(YuntaError) as exc:
        faenas_svc.update_faena(
            conn,
            clock,
            faena_id="A",
            tenant_id=TENANT,
            expected_version=1,
            changes={"title": "Otro"},
        )
    assert exc.value.code is ErrorCode.CONFLICT

    updated = faenas_svc.update_faena(
        conn, clock, faena_id="A", tenant_id=TENANT, expected_version=2, changes={"title": "Otro título"}
    )
    assert updated["version"] == 3
    assert updated["terms_version"] == 1

    increased = faenas_svc.update_faena(
        conn, clock, faena_id="A", tenant_id=TENANT, expected_version=3, changes={"capacity": 3}
    )
    assert increased["capacity"] == 3

    make_faena(conn, clock, "F", capacity=1)
    changed = faenas_svc.update_faena(
        conn,
        clock,
        faena_id="F",
        tenant_id=TENANT,
        expected_version=2,
        changes={"declared_pay_minor": 2_600_000},
    )
    assert changed["terms_version"] == 2
    terms = conn.execute("SELECT COUNT(*) FROM faena_terms WHERE faena_id = 'F'").fetchone()[0]
    assert terms == 2


def test_faena_cambio_material_invalida_ofertas_y_ciclo_terminal(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    published = make_faena(conn, clock, "A", capacity=1)
    offer_row = offer(conn, clock, "A", "W01")

    changed = faenas_svc.update_faena(
        conn,
        clock,
        faena_id="A",
        tenant_id=TENANT,
        expected_version=published["version"],
        changes={"declared_pay_minor": 2_600_000},
    )
    assert changed["terms_version"] == published["terms_version"] + 1
    assert cupos.get_assignment(conn, offer_row["id"])["state"] == "CANCELADA"
    offer_state = conn.execute("SELECT state FROM offers WHERE assignment_id = ?", (offer_row["id"],)).fetchone()[0]
    assert offer_state == "SUPERSEDED"

    closed = faenas_svc.close_faena(
        conn,
        clock,
        faena_id="A",
        tenant_id=TENANT,
        expected_version=changed["version"],
        reason="Término operativo",
    )
    assert closed["status"] == "CLOSED"
    with pytest.raises(YuntaError):
        offer(conn, clock, "A", "W01")

    cancelled_draft = faenas_svc.create_faena(
        conn,
        clock,
        tenant_id=TENANT,
        contractor_id="C01",
        title="Borrador cancelable",
        location_label="Lugar",
        start_at=START + timedelta(days=4),
        end_at=START + timedelta(days=4, hours=4),
        timezone="America/Santiago",
        capacity=1,
        currency="CLP",
        declared_pay_minor=2_500_000,
        pay_unit="JORNADA",
        faena_id="DRAFT-CANCEL",
    )
    cancelled = faenas_svc.cancel_faena(
        conn,
        clock,
        faena_id="DRAFT-CANCEL",
        tenant_id=TENANT,
        expected_version=cancelled_draft["version"],
        reason="Desistimiento sintético",
    )
    assert cancelled["status"] == "CANCELLED"


def test_offer_requires_contact_consent_and_binds_transport_choice(conn, clock):
    seed_tenant(conn)
    worker = make_worker(conn, clock, "W01", opt_in=False)
    make_faena(conn, clock, "A", capacity=1)

    with pytest.raises(YuntaError) as exc:
        offer(conn, clock, "A", "W01")
    assert exc.value.code is ErrorCode.FORBIDDEN

    # El consentimiento del contratista no debe permitir reutilizar una ruta de otra faena.
    workers_svc.update_worker(
        conn,
        clock,
        tenant_id=TENANT,
        worker_id="W01",
        expected_profile_version=worker["profile_version"],
        changes={"opt_in": True},
    )
    seed_transport(conn, "TR-A", "A", seats=1, resource_id="BUS-A")
    with pytest.raises(YuntaError) as exc:
        cupos.offer(
            conn,
            clock,
            tenant_id=TENANT,
            faena_id="A",
            worker_id="W01",
            transport_option_id="NO-ES-TR-A",
        )
    assert exc.value.code is ErrorCode.VALIDATION_ERROR

    routed = cupos.offer(
        conn,
        clock,
        tenant_id=TENANT,
        faena_id="A",
        worker_id="W01",
        transport_option_id="TR-A",
    )
    confirmed = accept(conn, clock, routed["id"], "W01")
    assert confirmed["transport_option_id"] == "TR-A"

def test_c23_transporte_compartido_no_excede_recurso(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_worker(conn, clock, "W02")
    make_faena(conn, clock, "A", capacity=2)
    make_faena(conn, clock, "B", capacity=2)
    seed_transport(conn, "TR-A", "A", seats=2, resource_id="R1", resource_capacity=1)
    seed_transport(conn, "TR-B", "B", seats=2, resource_id="R1", resource_capacity=1)

    first = offer(conn, clock, "A", "W01")
    accept(conn, clock, first["id"], "W01", transport_id="TR-A")

    second = offer(conn, clock, "B", "W02")
    with pytest.raises(YuntaError) as exc:
        accept(conn, clock, second["id"], "W02", transport_id="TR-B")
    assert exc.value.code is ErrorCode.CAPACITY_EXCEEDED
    assert cupos.get_assignment(conn, second["id"])["state"] == "OFERTA_ENVIADA"


def test_llegada_idempotente_por_local_id(conn, clock):
    seed_tenant(conn)
    make_worker(conn, clock, "W01")
    make_faena(conn, clock, "A", capacity=1)
    assignment = offer(conn, clock, "A", "W01")
    accept(conn, clock, assignment["id"], "W01")

    first = arrivals_svc.checkin(
        conn,
        clock,
        tenant_id=TENANT,
        local_id="LOCAL-1",
        assignment_id=assignment["id"],
        actor_id="W01",
        client_occurred_at=BASE,
        demo_run_id="RUN-1",
    )
    again = arrivals_svc.checkin(
        conn,
        clock,
        tenant_id=TENANT,
        local_id="LOCAL-1",
        assignment_id=assignment["id"],
        actor_id="W01",
        client_occurred_at=BASE,
        demo_run_id="RUN-1",
    )
    assert first["id"] == again["id"]
    assert cupos.get_assignment(conn, assignment["id"])["state"] == "ASISTIO"
    assert conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] == 1
