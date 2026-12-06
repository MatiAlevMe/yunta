"""Fixtures sintéticos deterministas para la demo (T3, C15, C20).

Un contratista, dos faenas, nueve trabajadores W01–W09 y datos de transporte. No hay
datos personales. El hash lógico excluye tiempos y época para que dos reinicios desde
estados sucios distintos produzcan el mismo estado inicial.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import timedelta

from yunta.auth.users import upsert_demo_users
from yunta.contracts.clock import Clock, iso
from yunta.db import write_tx
from yunta.services.common import dump, new_id

TENANT = "T01"
CONTRACTOR = "C01"

WORKERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("W01", ("PODA",)),
    ("W02", ("PODA",)),
    ("W03", ("PODA",)),
    ("W04", ("PODA",)),
    ("W05", ("COSECHA",)),
    ("W06", ("COSECHA",)),
    ("W07", ("COSECHA",)),
    ("W08", ("RIEGO",)),
    ("W09", ()),
)

FAENAS: tuple[dict, ...] = (
    {"id": "A", "title": "Poda A", "skills": ("PODA",), "capacity": 3, "day": 2},
    {"id": "B", "title": "Cosecha B", "skills": ("COSECHA",), "capacity": 2, "day": 3},
)


def access_codes(access_code: str) -> dict[str, str]:
    """Códigos de `X-Demo-Access` por actor, derivados del secreto de entorno (D16)."""
    codes = {CONTRACTOR: f"{access_code}-C"}
    codes.update({worker_id: f"{access_code}-{worker_id}" for worker_id, _ in WORKERS})
    return codes


def ensure_demo_sessions(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    access_code: str,
    ttl_days: int = 30,
) -> int:
    """Crea o renueva los códigos D16 sin borrar datos (fallback oculto de ADR 0006)."""
    now = clock.now()
    expires_at = iso(now + timedelta(days=ttl_days))
    written = 0
    with write_tx(conn):
        for actor_id, code in access_codes(access_code).items():
            role = "CONTRACTOR" if actor_id == CONTRACTOR else "WORKER"
            conn.execute(
                "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT (id) DO UPDATE SET "
                "expires_at = CASE WHEN excluded.expires_at > sessions.expires_at "
                "THEN excluded.expires_at ELSE sessions.expires_at END "
                "WHERE sessions.tenant_id = excluded.tenant_id "
                "AND sessions.actor_type = excluded.actor_type "
                "AND sessions.actor_id = excluded.actor_id "
                "AND sessions.role = excluded.role "
                "AND sessions.revoked_at IS NULL",
                (code, tenant_id, role, actor_id, role, expires_at, iso(now)),
            )
            written += 1
    return written


def seed_demo(
    conn: sqlite3.Connection,
    clock: Clock,
    run_id: str | None = None,
    access_code: str | None = None,
    passwords: dict[str, str] | None = None,
) -> dict:
    """Siembra el escenario. Sin `access_code` no crea sesiones: la API queda cerrada (D16)."""
    codes = access_codes(access_code) if access_code else {}
    now = clock.now()
    epoch = run_id or new_id("run-")
    moment = iso(now)

    faenas: list[dict] = []
    with write_tx(conn):
        conn.execute(
            "INSERT INTO tenants (id, display_name, country_pack, timezone, demo_mode, created_at) "
            "VALUES (?, 'Demo Yunta', 'cl', 'America/Santiago', 1, ?)",
            (TENANT, moment),
        )
        for worker_id, skills in WORKERS:
            conn.execute(
                "INSERT INTO workers (id, tenant_id, alias, language, profile_version, active, opt_in, "
                "skills_declared, transport_preferences, created_at, updated_at) "
                "VALUES (?, ?, ?, 'es-CL', 1, 1, ?, ?, '[]', ?, ?)",
                (
                    worker_id,
                    TENANT,
                    f"Trabajador {worker_id}",
                    0 if worker_id == "W09" else 1,
                    dump(list(skills)),
                    moment,
                    moment,
                ),
            )
            avail_status = "UNKNOWN" if worker_id == "W09" else "AVAILABLE"
            conn.execute(
                "INSERT INTO worker_passport_profiles "
                "(worker_id, tenant_id, zone_label, availability_status, continuity_opt_in, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    worker_id,
                    TENANT,
                    "Valle Central (sintético)" if worker_id != "W09" else "",
                    avail_status,
                    1 if worker_id in {"W01", "W02", "W03"} else 0,
                    moment,
                ),
            )
            for idx_sk, skill in enumerate(skills, start=1):
                conn.execute(
                    "INSERT INTO worker_competencies "
                    "(id, tenant_id, worker_id, activity_code, seasons_declared, tasks_description, "
                    "backing_status, updated_at) VALUES (?, ?, ?, ?, ?, ?, 'DECLARED', ?)",
                    (
                        f"COMP-{worker_id}-{idx_sk}",
                        TENANT,
                        worker_id,
                        skill.lower(),
                        2,
                        f"Experiencia sintética declarada en {skill.lower()}",
                        moment,
                    ),
                )
            if worker_id != "W09":
                conn.execute(
                    "INSERT INTO worker_availability "
                    "(id, tenant_id, worker_id, start_at, end_at, state, source_event_id, confirmed_at) "
                    "VALUES (?, ?, ?, ?, ?, 'AVAILABLE', 'SEED', ?)",
                    (
                        f"AV-{worker_id}-1",
                        TENANT,
                        worker_id,
                        iso(now - timedelta(hours=1)),
                        iso(now + timedelta(days=10)),
                        moment,
                    ),
                )
            if codes:
                conn.execute(
                    "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
                    "VALUES (?, ?, 'WORKER', ?, 'WORKER', ?, ?)",
                    (codes[worker_id], TENANT, worker_id, iso(now + timedelta(days=30)), moment),
                )
        if codes:
            conn.execute(
                "INSERT INTO sessions (id, tenant_id, actor_type, actor_id, role, expires_at, created_at) "
                "VALUES (?, ?, 'CONTRACTOR', ?, 'CONTRACTOR', ?, ?)",
                (codes[CONTRACTOR], TENANT, CONTRACTOR, iso(now + timedelta(days=30)), moment),
            )

        conn.execute(
            "INSERT INTO transport_resources (id, tenant_id, mode, label, capacity) "
            "VALUES ('BUS1', ?, 'BUS', 'Bus compartido', 3)",
            (TENANT,),
        )

        for faena in FAENAS:
            start = now + timedelta(days=faena["day"])
            end = start + timedelta(hours=4)
            snapshot = {
                "faena_id": faena["id"],
                "title": faena["title"],
                "location_label": "Lugar sintético",
                "start_at": iso(start),
                "end_at": iso(end),
                "timezone": "America/Santiago",
                "capacity": faena["capacity"],
                "currency": "CLP",
                "declared_pay_minor": 2_500_000,
                "pay_unit": "JORNADA",
                "required_skills": list(faena["skills"]),
            }
            terms_hash = hashlib.sha256(
                json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            conn.execute(
                "INSERT INTO faenas (id, tenant_id, contractor_id, title, location_label, start_at, end_at, "
                "timezone, capacity, terms_version, version, status, currency, declared_pay_minor, pay_unit, "
                "required_skills, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, 'Lugar sintético', ?, ?, 'America/Santiago', ?, 1, 2, 'PUBLISHED', 'CLP', "
                "2500000, 'JORNADA', ?, ?, ?)",
                (
                    faena["id"],
                    TENANT,
                    CONTRACTOR,
                    faena["title"],
                    iso(start),
                    iso(end),
                    faena["capacity"],
                    dump(list(faena["skills"])),
                    moment,
                    moment,
                ),
            )
            conn.execute(
                "INSERT INTO faena_terms (id, tenant_id, faena_id, terms_version, terms_hash, snapshot, "
                "reviewed_by, published_at) VALUES (?, ?, ?, 1, ?, ?, ?, ?)",
                (new_id(), TENANT, faena["id"], terms_hash, dump(snapshot), CONTRACTOR, moment),
            )
            conn.execute(
                "INSERT INTO transport_options (id, tenant_id, faena_id, mode, pickup_zone, departure_at, seats, "
                "resource_id) VALUES (?, ?, ?, 'BUS', 'Centro', ?, ?, 'BUS1')",
                (
                    f"TR-{faena['id']}",
                    TENANT,
                    faena["id"],
                    iso(start - timedelta(hours=2)),
                    faena["capacity"],
                ),
            )
            faenas.append(
                {"id": faena["id"], "capacity": faena["capacity"], "terms_version": 1, "terms_hash": terms_hash}
            )

        conn.execute(
            "INSERT INTO demo_meta (id, demo_run_id, reset_epoch, updated_at) VALUES (1, ?, ?, ?)",
            (epoch, moment, moment),
        )

    # Los usuarios demo se crean después de los fixtures; la tabla `users` referencia al tenant.
    if passwords:
        upsert_demo_users(conn, clock, tenant_id=TENANT, passwords=passwords)

    return {
        "tenant_id": TENANT,
        "contractor_id": CONTRACTOR,
        "run_id": epoch,
        "faenas": faenas,
        "workers": [worker for worker, _ in WORKERS],
        # Cantidad, nunca los códigos: la salida de la CLI puede quedar en logs del hosting.
        "sesiones": len(codes),
        "usuarios": len(passwords or {}),
        "hash": logical_state_hash(conn),
    }


def demo_epoch(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute("SELECT demo_run_id, reset_epoch FROM demo_meta WHERE id = 1").fetchone()
    return dict(row) if row else None


def logical_state_hash(conn: sqlite3.Connection) -> str:
    workers = [
        {
            "id": row["id"],
            "alias": row["alias"],
            "profile_version": row["profile_version"],
            "active": row["active"],
            "opt_in": row["opt_in"],
            "skills": json.loads(row["skills_declared"]),
        }
        for row in conn.execute(
            "SELECT id, alias, profile_version, active, opt_in, skills_declared FROM workers ORDER BY id"
        )
    ]
    faenas = [
        {
            "id": row["id"],
            "capacity": row["capacity"],
            "terms_version": row["terms_version"],
            "status": row["status"],
            "skills": json.loads(row["required_skills"]),
        }
        for row in conn.execute(
            "SELECT id, capacity, terms_version, status, required_skills FROM faenas ORDER BY id"
        )
    ]
    transport = [
        {"id": row["id"], "seats": row["seats"], "resource": row["resource_id"]}
        for row in conn.execute(
            "SELECT id, seats, resource_id FROM transport_options ORDER BY id"
        )
    ]
    payload = {"workers": workers, "faenas": faenas, "transport": transport}
    return hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
