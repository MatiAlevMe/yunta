"""Recuperación de vacantes: una oferta activa, espera FIFO y déficit honesto (F07).

No crea cupos sin respuesta ni infiere inasistencia. Si no hay candidato compatible o se
acaba el cutoff, la vacante queda ``UNFILLED`` y el panel muestra el déficit.
"""

from __future__ import annotations

import sqlite3

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.events import EventType
from yunta.domain import policy
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.db import write_tx
from yunta.services.common import emit, load_faena, load_list, load_worker, new_id


def recover(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    demo_run_id: str | None = None,
) -> list[dict]:
    faena = load_faena(conn, faena_id, tenant_id)
    rows = conn.execute(
        "SELECT * FROM vacancies WHERE faena_id = ? AND state IN ('OPEN', 'OFFERED') ORDER BY opened_at, id",
        (faena_id,),
    ).fetchall()
    return [_advance(conn, clock, faena, dict(row), demo_run_id) for row in rows]


def _active_offer(conn: sqlite3.Connection, vacancy_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM offers WHERE vacancy_id = ? AND state IN ('PREPARED', 'SENT')", (vacancy_id,)
    ).fetchone()


def _advance(conn: sqlite3.Connection, clock: Clock, faena: sqlite3.Row, vacancy: dict, demo_run_id: str | None) -> dict:
    now = clock.now()
    vacancy_id = vacancy["id"]

    if policy.parse(vacancy["cutoff_at"]) <= now:
        _unfill(conn, clock, faena, vacancy, "CUTOFF", demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED"}

    active = _active_offer(conn, vacancy_id)
    if active is not None:
        return {"vacancy_id": vacancy_id, "state": "OFFERED", "offer_id": active["id"]}

    attempted = {
        row["worker_id"]
        for row in conn.execute(
            "SELECT worker_id FROM recovery_attempts WHERE vacancy_id = ?", (vacancy_id,)
        ).fetchall()
    }
    candidates = conn.execute(
        "SELECT * FROM waitlist WHERE faena_id = ? AND state = 'EN_ESPERA' "
        "ORDER BY first_yes_received_at IS NULL, first_yes_received_at, tie_break_id",
        (faena["id"],),
    ).fetchall()

    chosen = None
    for candidate in candidates:
        if candidate["worker_id"] in attempted:
            continue
        worker = load_worker(conn, candidate["worker_id"], faena["tenant_id"])
        compatibility = evaluate(
            worker_skills=load_list(worker["skills_declared"]),
            required_skills=load_list(faena["required_skills"]),
            worker_profile_version=worker["profile_version"],
            faena_version=faena["version"],
        )
        if compatibility.status is not CompatibilityStatus.ELIGIBLE:
            continue
        chosen = candidate
        break

    if chosen is None:
        _unfill(conn, clock, faena, vacancy, "NO_CANDIDATES", demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED"}

    expires = policy.offer_expiry(now, policy.parse(faena["start_at"]))
    if expires is None:
        _unfill(conn, clock, faena, vacancy, "CUTOFF", demo_run_id)
        return {"vacancy_id": vacancy_id, "state": "UNFILLED"}
    cutoff = policy.parse(vacancy["cutoff_at"])
    if cutoff < expires:
        expires = cutoff

    with write_tx(conn):
        assignment = conn.execute(
            "SELECT * FROM assignments WHERE worker_id = ? AND faena_id = ? AND state IN "
            "('EN_ESPERA', 'OFERTA_ENVIADA') ORDER BY created_at DESC LIMIT 1",
            (chosen["worker_id"], faena["id"]),
        ).fetchone()
        if assignment is None:
            assignment_id = new_id("A-")
            conn.execute(
                "INSERT INTO assignments (id, tenant_id, worker_id, faena_id, state, version, created_at, "
                "updated_at) VALUES (?, ?, ?, ?, 'OFERTA_ENVIADA', 1, ?, ?)",
                (assignment_id, faena["tenant_id"], chosen["worker_id"], faena["id"], iso(now), iso(now)),
            )
        else:
            assignment_id = assignment["id"]
            conn.execute(
                "UPDATE assignments SET state = 'OFERTA_ENVIADA', version = version + 1, updated_at = ? "
                "WHERE id = ?",
                (iso(now), assignment_id),
            )

        offer_id = new_id("O-")
        conn.execute(
            "UPDATE offers SET state = 'SUPERSEDED' WHERE assignment_id = ? AND state IN ('PREPARED', 'SENT')",
            (assignment_id,),
        )
        conn.execute(
            "INSERT INTO offers (id, tenant_id, assignment_id, terms_version, vacancy_id, prepared_at, sent_at, "
            "expires_at, state) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SENT')",
            (
                offer_id,
                faena["tenant_id"],
                assignment_id,
                faena["terms_version"],
                vacancy_id,
                iso(now),
                iso(now),
                iso(expires),
            ),
        )
        attempt_no = (
            conn.execute(
                "SELECT COALESCE(MAX(attempt_no), 0) + 1 FROM recovery_attempts WHERE vacancy_id = ?",
                (vacancy_id,),
            ).fetchone()[0]
        )
        conn.execute(
            "INSERT INTO recovery_attempts (id, tenant_id, vacancy_id, worker_id, attempt_no, assignment_id, "
            "created_at, expires_at, outcome) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')",
            (
                new_id("RA-"),
                faena["tenant_id"],
                vacancy_id,
                chosen["worker_id"],
                attempt_no,
                assignment_id,
                iso(now),
                iso(expires),
            ),
        )
        conn.execute("UPDATE waitlist SET state = 'OFRECIDA', current_offer_id = ? WHERE id = ?", (offer_id, chosen["id"]))
        conn.execute("UPDATE vacancies SET state = 'OFFERED' WHERE id = ?", (vacancy_id,))
        emit(
            conn,
            clock,
            tenant_id=faena["tenant_id"],
            event_type=EventType.RECOVERY_OFFERED,
            aggregate_id=vacancy_id,
            aggregate_version=attempt_no,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"assignment_id": assignment_id, "worker_id": chosen["worker_id"], "expires_at": iso(expires)},
            demo_run_id=demo_run_id,
            recipient_ref=chosen["worker_id"],
            template_code="recovery.offered",
        )

    return {
        "vacancy_id": vacancy_id,
        "state": "OFFERED",
        "offer_id": offer_id,
        "worker_id": chosen["worker_id"],
    }


def _unfill(
    conn: sqlite3.Connection,
    clock: Clock,
    faena: sqlite3.Row,
    vacancy: dict,
    reason: str,
    demo_run_id: str | None,
) -> None:
    with write_tx(conn):
        conn.execute("UPDATE vacancies SET state = 'UNFILLED' WHERE id = ?", (vacancy["id"],))
        emit(
            conn,
            clock,
            tenant_id=faena["tenant_id"],
            event_type=EventType.RECOVERY_EXHAUSTED,
            aggregate_id=vacancy["id"],
            aggregate_version=1,
            actor_type=ActorType.SYSTEM,
            actor_id="SYSTEM",
            data={"faena_id": faena["id"], "reason": reason},
            demo_run_id=demo_run_id,
        )
