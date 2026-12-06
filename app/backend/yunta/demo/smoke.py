"""Comprobaciones de invariantes para la CLI de demo (H4).

`smoke` devuelve una lista de violaciones; el CLI sale con código 1 si hay alguna.
No modifica la base.
"""

from __future__ import annotations

import sqlite3


def smoke_violations(conn: sqlite3.Connection) -> list[str]:
    violations: list[str] = []

    migrations = conn.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
    if migrations < 4:
        violations.append(f"migraciones incompletas: {migrations}")

    if conn.execute("SELECT COUNT(*) FROM demo_meta WHERE id = 1").fetchone()[0] == 0:
        violations.append("demo_meta ausente")

    over_capacity = conn.execute(
        "SELECT f.id, f.capacity, COUNT(a.id) AS ocupados "
        "FROM faenas f JOIN assignments a ON a.faena_id = f.id "
        "WHERE a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO') "
        "GROUP BY f.id HAVING ocupados > f.capacity"
    ).fetchall()
    for row in over_capacity:
        violations.append(f"I1: faena {row['id']} con {row['ocupados']} sobre {row['capacity']}")

    overlaps = conn.execute(
        "SELECT a1.worker_id, a1.faena_id AS faena1, a2.faena_id AS faena2 "
        "FROM assignments a1 JOIN assignments a2 ON a1.worker_id = a2.worker_id AND a1.id < a2.id "
        "JOIN faenas f1 ON f1.id = a1.faena_id JOIN faenas f2 ON f2.id = a2.faena_id "
        "WHERE a1.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO') "
        "AND a2.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO') "
        "AND f1.start_at < f2.end_at AND f2.start_at < f1.end_at"
    ).fetchall()
    for row in overlaps:
        violations.append(
            f"I2: {row['worker_id']} con compromisos {row['faena1']} y {row['faena2']}"
        )

    no_receipt = conn.execute(
        "SELECT id FROM assignments WHERE state = 'CONFIRMADA' AND acceptance_receipt_id IS NULL"
    ).fetchall()
    for row in no_receipt:
        violations.append(f"I3: asignación {row['id']} confirmada sin recibo")

    seats = conn.execute(
        "SELECT a.transport_option_id, t.seats, COUNT(a.id) AS usados "
        "FROM assignments a JOIN transport_options t ON t.id = a.transport_option_id "
        "WHERE a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO') "
        "GROUP BY a.transport_option_id HAVING usados > t.seats"
    ).fetchall()
    for row in seats:
        violations.append(f"I8: transporte {row['transport_option_id']} con {row['usados']} sobre {row['seats']}")

    duplicate_arrivals = conn.execute(
        "SELECT assignment_id, COUNT(*) AS veces FROM arrivals GROUP BY assignment_id HAVING veces > 1"
    ).fetchall()
    for row in duplicate_arrivals:
        violations.append(f"I7: llegada duplicada para {row['assignment_id']}")

    outbox_bad = conn.execute(
        "SELECT COUNT(*) FROM outbox WHERE state NOT IN ('PENDING', 'SENT', 'FAILED', 'UNKNOWN')"
    ).fetchone()[0]
    if outbox_bad:
        violations.append(f"outbox con {outbox_bad} estados inválidos")

    return violations
