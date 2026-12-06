"""Ediciones del Pasaporte Laboral con versionado auditable (migración 010).

Principios:

* La fuente de verdad es el Pasaporte (``worker_competencies``, ``worker_availability_rules``,
  ``worker_passport_profiles``); ``workers.skills_declared`` es solo un caché derivado para el optimizador.
* Cada cambio lógico es **una** transacción, **una** subida de ``profile_version``, **un** evento
  ``worker.updated`` y **una** fila append-only en ``passport_revisions`` con el antes y el después.
* Las funciones ``_apply_*`` no abren transacción ni suben la versión: las compone ``apply_patch`` para que
  una confirmación de entrevista sea atómica (todo o nada).
* El LLM nunca llama a este módulo: solo lo hacen las rutas/servicios tras una confirmación humana.
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.db import write_tx
from yunta.services.common import dump, emit, load_list, load_worker, new_id

TIME_FORMAT = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
RULE_KINDS = frozenset({"WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"})
SUPPORTED_LANGUAGES = frozenset({"es", "es-CL", "ht"})
REVIEW_DECISIONS = frozenset({"DECLARED", "DOCUMENT_BACKED", "DISPUTED", "PENDING_REVIEW"})
LIVE_BACKING = ("DECLARED", "OPERATIONAL_BACKED", "DOCUMENT_BACKED")
_LIST_PROFILE_FIELDS = {
    "preferred_zones": "preferred_zones_json",
    "preferred_shift_types": "preferred_shift_types_json",
    "preferred_pickup_zones": "preferred_pickup_zones_json",
}
_NULLABLE_FIELDS = frozenset({"max_travel_minutes", "min_pay_minor", "min_pay_unit", "zone_label"})
_SCALAR_PROFILE_FIELDS = (
    "zone_label",
    "max_travel_minutes",
    "min_pay_minor",
    "min_pay_unit",
    "continuity_opt_in",
    "whatsapp_interview_opt_in",
)


@dataclass(frozen=True)
class Origin:
    """Procedencia de un cambio: quién lo confirmó y qué inferencias LLM lo originaron."""

    source: str = "MANUAL"
    actor_type: ActorType = ActorType.WORKER
    actor_id: str | None = None
    llm_trace_ids: tuple[str, ...] = ()
    interview_session_id: str | None = None
    enrichment_plan_id: str | None = None
    reason: str = ""


@dataclass(frozen=True)
class EditResult:
    profile_version: int
    revision_id: str | None
    changes: dict[str, Any]
    changed: bool = True


@contextmanager
def tx(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Abre una transacción de escritura o se une a la que ya está abierta (composición atómica)."""
    if conn.in_transaction:
        yield conn
    else:
        with write_tx(conn):
            yield conn


def parse_utc(raw: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError as exc:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, f"`{field}` no es una fecha ISO válida", {"campo": field}) from exc
    if parsed.tzinfo is None:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            f"`{field}` debe incluir zona horaria (por ejemplo `Z` o `-03:00`)",
            {"campo": field},
        )
    return parsed.astimezone(timezone.utc)


# --------------------------------------------------------------------------------------------
# Validación pura (reutilizada por los agentes para validar propuestas ANTES de pedir confirmación)
# --------------------------------------------------------------------------------------------


def _normalize_time(value: Any) -> str | None:
    """Normaliza horas declaradas por una persona o el LLM a ``HH:MM``.

    Acepta ``8:00``, ``08:00``, ``08:00:00`` y ``8:00 AM/PM``. No inventa una hora ausente.
    """
    raw = str(value or "").strip().upper().replace(".", "")
    if not raw:
        return None
    match = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM)?$", raw)
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    suffix = match.group(4)
    if suffix:
        if hour < 1 or hour > 12:
            return None
        if suffix == "AM":
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return f"{hour:02d}:{minute:02d}"


def validate_availability_rule(rule: dict[str, Any]) -> dict[str, Any]:
    """Valida y normaliza una regla de disponibilidad; lanza ``VALIDATION_ERROR`` si es inconsistente."""
    kind = str(rule.get("rule_kind") or "")
    if kind not in RULE_KINDS:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Tipo de regla inválido", {"rule_kind": kind})
    out: dict[str, Any] = {
        "rule_kind": kind,
        "weekday": None,
        "start_time": None,
        "end_time": None,
        "start_at": None,
        "end_at": None,
        "is_hard_constraint": bool(rule.get("is_hard_constraint", True)),
        "reason": str(rule.get("reason") or "").strip()[:200],
    }
    weekday, start_time, end_time = rule.get("weekday"), rule.get("start_time"), rule.get("end_time")
    start_at, end_at = rule.get("start_at"), rule.get("end_at")
    if kind == "WEEKLY":
        start_norm, end_norm = _normalize_time(start_time), _normalize_time(end_time)
        if weekday is None or not (0 <= int(weekday) <= 6) or not start_norm or not end_norm:
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Regla semanal requiere `weekday` (0-6), `start_time` y `end_time` en formato HH:MM",
            )
        if end_norm <= start_norm:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`end_time` debe ser mayor que `start_time`")
        out.update(weekday=int(weekday), start_time=start_norm, end_time=end_norm)
    elif kind in {"EXACT", "EXCEPTION_UNAVAILABLE"}:
        if not start_at or not end_at:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Se requieren `start_at` y `end_at` ISO con zona horaria")
        sdt, edt = parse_utc(str(start_at), "start_at"), parse_utc(str(end_at), "end_at")
        if edt <= sdt:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`end_at` debe ser posterior a `start_at`")
        out.update(start_at=iso(sdt), end_at=iso(edt))
    else:  # PREFERENCE: blanda; exige alguna señal concreta para no guardar reglas vacías
        has_time = bool(weekday is not None and start_time and end_time)
        has_range = bool(start_at and end_at)
        if not (has_time or has_range or out["reason"]):
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "La preferencia necesita horario, rango o descripción")
        if has_time:
            start_norm, end_norm = _normalize_time(start_time), _normalize_time(end_time)
            if not (0 <= int(weekday) <= 6) or not start_norm or not end_norm:
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "Preferencia horaria inválida")
            out.update(weekday=int(weekday), start_time=start_norm, end_time=end_norm)
        if has_range:
            sdt, edt = parse_utc(str(start_at), "start_at"), parse_utc(str(end_at), "end_at")
            if edt <= sdt:
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "`end_at` debe ser posterior a `start_at`")
            out.update(start_at=iso(sdt), end_at=iso(edt))
        out["is_hard_constraint"] = False
    return out


def _clean_list(values: Any, field: str, *, upper: bool = False) -> list[str]:
    if not isinstance(values, (list, tuple)):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, f"`{field}` debe ser una lista", {"campo": field})
    cleaned = [(str(v).strip().upper().replace(" ", "_") if upper else str(v).strip()) for v in values if str(v).strip()]
    if len(cleaned) > 20 or any(len(v) > 80 for v in cleaned):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, f"`{field}` excede el tamaño permitido", {"campo": field})
    return list(dict.fromkeys(cleaned))


# --------------------------------------------------------------------------------------------
# Núcleo transaccional
# --------------------------------------------------------------------------------------------


def ensure_passport_row(conn: sqlite3.Connection, clock: Clock, tenant_id: str, worker_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?", (worker_id, tenant_id)
    ).fetchone()
    if row is not None:
        return row
    with tx(conn):
        conn.execute(
            "INSERT OR IGNORE INTO worker_passport_profiles "
            "(worker_id, tenant_id, zone_label, availability_status, updated_at) VALUES (?, ?, '', 'UNKNOWN', ?)",
            (worker_id, tenant_id, iso(clock.now())),
        )
        recompute_availability_status(conn, tenant_id, worker_id)
    return conn.execute(
        "SELECT * FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?", (worker_id, tenant_id)
    ).fetchone()


def recompute_availability_status(conn: sqlite3.Connection, tenant_id: str, worker_id: str) -> str:
    """Estado derivado: nunca se declara a mano. Sin ventanas ni reglas es UNKNOWN (jamás disponible)."""
    avail = conn.execute(
        "SELECT COUNT(*) FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND state = 'AVAILABLE'",
        (tenant_id, worker_id),
    ).fetchone()[0]
    kinds = {
        str(r["rule_kind"])
        for r in conn.execute(
            "SELECT rule_kind FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1",
            (tenant_id, worker_id),
        ).fetchall()
    }
    if int(avail) > 0 or kinds & {"WEEKLY", "EXACT"}:
        status = "PARTIAL" if "EXCEPTION_UNAVAILABLE" in kinds else "AVAILABLE"
    elif "EXCEPTION_UNAVAILABLE" in kinds:
        status = "UNAVAILABLE"
    else:
        status = "UNKNOWN"
    conn.execute(
        "UPDATE worker_passport_profiles SET availability_status = ? WHERE worker_id = ? AND tenant_id = ?",
        (status, worker_id, tenant_id),
    )
    return status


def sync_skills_cache(conn: sqlite3.Connection, tenant_id: str, worker_id: str) -> list[str]:
    """Reconstruye ``workers.skills_declared`` desde las competencias vigentes y del catálogo."""
    catalog = {str(r["code"]) for r in conn.execute("SELECT code FROM competency_catalog WHERE active = 1").fetchall()}
    marks = ",".join("?" for _ in LIVE_BACKING)
    rows = conn.execute(
        f"SELECT DISTINCT activity_code FROM worker_competencies WHERE tenant_id = ? AND worker_id = ? "
        f"AND backing_status IN ({marks}) ORDER BY activity_code",
        (tenant_id, worker_id, *LIVE_BACKING),
    ).fetchall()
    declared = [str(r["activity_code"]) for r in rows if str(r["activity_code"]) in catalog]
    conn.execute(
        "UPDATE workers SET skills_declared = ? WHERE id = ? AND tenant_id = ?",
        (dump(declared), worker_id, tenant_id),
    )
    return declared


def _materialize_legacy_skills(conn: sqlite3.Connection, now_iso: str, tenant_id: str, worker_id: str) -> None:
    """Migra a ``worker_competencies`` las habilidades que solo existían en el caché (una sola fuente)."""
    wrow = load_worker(conn, worker_id, tenant_id)
    have = {
        str(r["activity_code"]).lower()
        for r in conn.execute(
            "SELECT activity_code FROM worker_competencies WHERE tenant_id = ? AND worker_id = ?",
            (tenant_id, worker_id),
        ).fetchall()
    }
    for idx, raw in enumerate(load_list(wrow["skills_declared"]), start=1):
        code = raw.strip().lower()
        if not code or code in have:
            continue
        in_catalog = conn.execute("SELECT 1 FROM competency_catalog WHERE code = ? AND active = 1", (code,)).fetchone()
        conn.execute(
            "INSERT INTO worker_competencies (id, tenant_id, worker_id, activity_code, tasks_description, "
            "backing_status, updated_at) VALUES (?, ?, ?, ?, 'Habilidad declarada previamente', ?, ?)",
            (f"COMP-{worker_id}-L{idx}-{code}"[:64], tenant_id, worker_id, code, "DECLARED" if in_catalog else "PENDING_REVIEW", now_iso),
        )
        have.add(code)


def _check_expected(conn: sqlite3.Connection, tenant_id: str, worker_id: str, expected: int | None) -> int:
    current = int(load_worker(conn, worker_id, tenant_id)["profile_version"])
    if expected is not None and current != int(expected):
        raise YuntaError(
            ErrorCode.CONFLICT,
            "El perfil cambió mientras se editaba; recarga antes de guardar.",
            {"actual": current, "esperado": int(expected), "reason_code": "STALE_PROFILE_VERSION"},
        )
    return current


def _begin(
    conn: sqlite3.Connection, clock: Clock, tenant_id: str, worker_id: str, expected: int | None
) -> int:
    """Inicio común de toda edición: versión esperada, fila de pasaporte y habilidades heredadas."""
    current = _check_expected(conn, tenant_id, worker_id, expected)
    ensure_passport_row(conn, clock, tenant_id, worker_id)
    _materialize_legacy_skills(conn, iso(clock.now()), tenant_id, worker_id)
    return current


def _finish(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    action: str,
    origin: Origin,
    changes: dict[str, Any],
    windows: list[tuple[str, str, str]] | None = None,
) -> EditResult:
    """Sube la versión una vez, emite un evento y registra la revisión (todo en la transacción abierta)."""
    now_iso = iso(clock.now())
    actor_id = origin.actor_id or worker_id
    new_version = int(load_worker(conn, worker_id, tenant_id)["profile_version"]) + 1
    conn.execute(
        "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
        (new_version, now_iso, worker_id, tenant_id),
    )
    revision_id = new_id("REV-")
    event_id = emit(
        conn,
        clock,
        tenant_id=tenant_id,
        event_type=EventType.WORKER_UPDATED,
        aggregate_id=worker_id,
        aggregate_version=new_version,
        actor_type=origin.actor_type,
        actor_id=actor_id,
        data={"source": f"passport_{action.lower()}", "revision_id": revision_id, "campos": sorted(changes.keys())},
    )
    for start_at, end_at, state in windows or []:
        conn.execute(
            "INSERT INTO worker_availability (id, tenant_id, worker_id, start_at, end_at, state, "
            "source_event_id, confirmed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (new_id("AV-"), tenant_id, worker_id, start_at, end_at, state, event_id, now_iso),
        )
    sync_skills_cache(conn, tenant_id, worker_id)
    recompute_availability_status(conn, tenant_id, worker_id)
    conn.execute(
        "INSERT INTO passport_revisions (id, tenant_id, worker_id, profile_version, action, source, actor_type, "
        "actor_id, changes_json, llm_trace_ids_json, interview_session_id, enrichment_plan_id, reason, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            revision_id,
            tenant_id,
            worker_id,
            new_version,
            action,
            origin.source,
            origin.actor_type.value,
            actor_id,
            json.dumps(changes, ensure_ascii=False, default=str),
            json.dumps(list(origin.llm_trace_ids)),
            origin.interview_session_id,
            origin.enrichment_plan_id,
            origin.reason[:300],
            now_iso,
        ),
    )
    return EditResult(profile_version=new_version, revision_id=revision_id, changes=changes)


# --------------------------------------------------------------------------------------------
# Primitivas (sin transacción propia ni subida de versión)
# --------------------------------------------------------------------------------------------


def _apply_profile_fields(
    conn: sqlite3.Connection, clock: Clock, tenant_id: str, worker_id: str, changes: dict[str, Any]
) -> dict[str, Any]:
    now_iso = iso(clock.now())
    wrow = load_worker(conn, worker_id, tenant_id)
    prow = ensure_passport_row(conn, clock, tenant_id, worker_id)
    diff: dict[str, Any] = {}
    worker_sets: dict[str, Any] = {}
    prof_sets: dict[str, Any] = {}

    def record(name: str, before: Any, after: Any) -> None:
        if before != after:
            diff[name] = {"from": before, "to": after}

    for key, value in changes.items():
        if value is None and key not in _NULLABLE_FIELDS:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, f"`{key}` no admite null", {"campo": key})
    if "alias" in changes:
        alias = str(changes["alias"]).strip()
        if not (2 <= len(alias) <= 80):
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`alias` debe tener entre 2 y 80 caracteres")
        record("alias", str(wrow["alias"]), alias)
        worker_sets["alias"] = alias
    if "language" in changes:
        lang = str(changes["language"]).strip()
        if lang not in SUPPORTED_LANGUAGES:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Idioma no soportado", {"language": lang})
        record("language", str(wrow["language"]), lang)
        worker_sets["language"] = lang
    if "opt_in" in changes:
        record("opt_in", bool(wrow["opt_in"]), bool(changes["opt_in"]))
        worker_sets["opt_in"] = int(bool(changes["opt_in"]))
    if "transport_preferences" in changes:
        modes = _clean_list(changes["transport_preferences"], "transport_preferences", upper=True)
        record("transport_preferences", load_list(wrow["transport_preferences"]), modes)
        worker_sets["transport_preferences"] = dump(modes)
    for field, col in _LIST_PROFILE_FIELDS.items():
        if field in changes:
            values = _clean_list(changes[field], field)
            record(field, load_list(prow[col]), values)
            prof_sets[col] = json.dumps(values, ensure_ascii=False)
    if "preferred_schedule" in changes:
        schedule = changes["preferred_schedule"]
        if not isinstance(schedule, dict) or len(json.dumps(schedule)) > 1000:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`preferred_schedule` inválido o demasiado grande")
        previous = json.loads(prow["preferred_schedule_json"] or "{}")
        record("preferred_schedule", previous, schedule)
        prof_sets["preferred_schedule_json"] = json.dumps(schedule, ensure_ascii=False)
    for field in _SCALAR_PROFILE_FIELDS:
        if field not in changes:
            continue
        value = changes[field]
        if field == "zone_label":
            value = str(value or "").strip()[:120]
        elif field in {"continuity_opt_in", "whatsapp_interview_opt_in"}:
            value = int(bool(value))
        elif field == "min_pay_unit" and value is not None and value not in {"JORNADA", "HORA", "TRATO"}:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "Unidad de pago inválida", {"min_pay_unit": value})
        elif field == "max_travel_minutes" and value is not None and not (5 <= int(value) <= 240):
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`max_travel_minutes` debe estar entre 5 y 240")
        elif field == "min_pay_minor" and value is not None and int(value) < 0:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "`min_pay_minor` no puede ser negativo")
        if field in {"max_travel_minutes", "min_pay_minor"} and value is not None:
            value = int(value)
        before = prow[field]
        record(field, before, value)
        prof_sets[field] = value
    if prof_sets.get("min_pay_minor") is not None and "min_pay_unit" not in changes and not prow["min_pay_unit"]:
        prof_sets["min_pay_unit"] = "JORNADA"
        diff.setdefault("min_pay_unit", {"from": None, "to": "JORNADA"})
    if not diff:
        return {}
    if worker_sets:
        conn.execute(
            f"UPDATE workers SET {', '.join(f'{k} = ?' for k in worker_sets)} WHERE id = ? AND tenant_id = ?",
            (*worker_sets.values(), worker_id, tenant_id),
        )
    prof_sets["updated_at"] = now_iso
    conn.execute(
        f"UPDATE worker_passport_profiles SET {', '.join(f'{k} = ?' for k in prof_sets)} "
        "WHERE worker_id = ? AND tenant_id = ?",
        (*prof_sets.values(), worker_id, tenant_id),
    )
    return diff


def _apply_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    activity_code: str,
    crop_code: str | None = None,
    seasons_declared: int | None = None,
    years_declared: float | None = None,
    tasks_description: str = "",
    competency_id: str | None = None,
    merge: bool = False,
) -> dict[str, Any]:
    """Upsert por id o por clave natural ``(actividad, cultivo)``: repetir la operación no duplica.

    Con ``merge=True`` (parches propuestos por un LLM) un dato no mencionado **no borra** lo ya declarado:
    ``None``/vacío conserva el valor existente. Sin ``merge`` (edición manual) el cuerpo reemplaza.
    """
    code = (activity_code or "").strip().lower()
    if not code:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica `activity_code` para la competencia")
    crop = (crop_code or "").strip().lower() or None
    now_iso = iso(clock.now())
    in_catalog = conn.execute("SELECT 1 FROM competency_catalog WHERE code = ? AND active = 1", (code,)).fetchone() is not None
    desired = "DECLARED" if in_catalog else "PENDING_REVIEW"

    existing = None
    if competency_id:
        existing = conn.execute(
            "SELECT * FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (competency_id, tenant_id, worker_id),
        ).fetchone()
        if existing is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Competencia no encontrada", {"competency_id": competency_id})
    else:
        existing = conn.execute(
            "SELECT * FROM worker_competencies WHERE tenant_id = ? AND worker_id = ? AND activity_code = ? "
            "AND COALESCE(crop_code, '') = ? ORDER BY updated_at DESC LIMIT 1",
            (tenant_id, worker_id, code, crop or ""),
        ).fetchone()
    desc = (tasks_description or "").strip()[:300]
    if merge and existing is not None:
        if seasons_declared is None:
            seasons_declared = existing["seasons_declared"]
        if years_declared is None:
            years_declared = existing["years_declared"]
        if not desc:
            desc = str(existing["tasks_description"] or "")
    if existing is None:
        cid = new_id("COMP-")
        conn.execute(
            "INSERT INTO worker_competencies (id, tenant_id, worker_id, activity_code, crop_code, seasons_declared, "
            "years_declared, tasks_description, backing_status, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (cid, tenant_id, worker_id, code, crop, seasons_declared, years_declared, desc, desired, now_iso),
        )
        return {
            "id": cid,
            "from": None,
            "to": {"activity_code": code, "crop_code": crop, "seasons_declared": seasons_declared,
                   "years_declared": years_declared, "tasks_description": desc, "backing_status": desired},
        }
    before = {
        "activity_code": str(existing["activity_code"]),
        "crop_code": existing["crop_code"],
        "seasons_declared": existing["seasons_declared"],
        "years_declared": existing["years_declared"],
        "tasks_description": str(existing["tasks_description"] or ""),
        "backing_status": str(existing["backing_status"]),
    }
    # Cambiar la actividad invalida el respaldo previo y las evidencias vinculadas; no así editar el texto.
    code_changed = before["activity_code"] != code
    status = desired if code_changed or before["backing_status"] == "PENDING_REVIEW" else before["backing_status"]
    evidence = "[]" if code_changed else (existing["evidence_ids_json"] or "[]")
    after = {"activity_code": code, "crop_code": crop, "seasons_declared": seasons_declared,
             "years_declared": years_declared, "tasks_description": desc, "backing_status": status}
    if after == before and evidence == (existing["evidence_ids_json"] or "[]"):
        return {}
    conn.execute(
        "UPDATE worker_competencies SET activity_code = ?, crop_code = ?, seasons_declared = ?, years_declared = ?, "
        "tasks_description = ?, backing_status = ?, evidence_ids_json = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
        (code, crop, seasons_declared, years_declared, desc, status, evidence, now_iso, existing["id"], tenant_id),
    )
    return {"id": str(existing["id"]), "from": before, "to": after}


def _apply_rule(
    conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, worker_id: str, rule: dict[str, Any]
) -> tuple[dict[str, Any], list[tuple[str, str, str]]]:
    clean = validate_availability_rule(rule)
    duplicate = conn.execute(
        "SELECT id FROM worker_availability_rules WHERE tenant_id = ? AND worker_id = ? AND active = 1 "
        "AND rule_kind = ? AND COALESCE(weekday, -1) = ? AND COALESCE(start_time, '') = ? AND COALESCE(end_time, '') = ? "
        "AND COALESCE(start_at, '') = ? AND COALESCE(end_at, '') = ?",
        (
            tenant_id, worker_id, clean["rule_kind"], -1 if clean["weekday"] is None else clean["weekday"],
            clean["start_time"] or "", clean["end_time"] or "", clean["start_at"] or "", clean["end_at"] or "",
        ),
    ).fetchone()
    if duplicate is not None:
        return {}, []
    now_iso = iso(clock.now())
    rule_id = new_id("AVR-")
    conn.execute(
        "INSERT INTO worker_availability_rules (id, tenant_id, worker_id, rule_kind, weekday, start_time, end_time, "
        "start_at, end_at, is_hard_constraint, reason, active, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
        (
            rule_id, tenant_id, worker_id, clean["rule_kind"], clean["weekday"], clean["start_time"], clean["end_time"],
            clean["start_at"], clean["end_at"], int(clean["is_hard_constraint"]), clean["reason"], now_iso, now_iso,
        ),
    )
    windows: list[tuple[str, str, str]] = []
    # Las reglas semanales NO se materializan: el snapshot las expande en cada construcción.
    if clean["rule_kind"] == "EXACT":
        windows.append((clean["start_at"], clean["end_at"], "AVAILABLE"))
    elif clean["rule_kind"] == "EXCEPTION_UNAVAILABLE":
        windows.append((clean["start_at"], clean["end_at"], "UNAVAILABLE"))
    return {"id": rule_id, "to": clean}, windows


# --------------------------------------------------------------------------------------------
# Operaciones públicas
# --------------------------------------------------------------------------------------------


def update_profile(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    expected_profile_version: int | None,
    changes: dict[str, Any],
    origin: Origin | None = None,
) -> EditResult:
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        current = _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        diff = _apply_profile_fields(conn, clock, tenant_id, worker_id, changes)
        if not diff:
            return EditResult(profile_version=current, revision_id=None, changes={}, changed=False)
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="PROFILE_UPDATED",
                       origin=origin, changes={"profile": diff})


def upsert_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    activity_code: str,
    crop_code: str | None = None,
    seasons_declared: int | None = None,
    years_declared: float | None = None,
    tasks_description: str = "",
    competency_id: str | None = None,
    expected_profile_version: int | None = None,
    origin: Origin | None = None,
) -> EditResult:
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        current = _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        change = _apply_competency(
            conn, clock, tenant_id=tenant_id, worker_id=worker_id, activity_code=activity_code, crop_code=crop_code,
            seasons_declared=seasons_declared, years_declared=years_declared, tasks_description=tasks_description,
            competency_id=competency_id,
        )
        if not change:
            return EditResult(profile_version=current, revision_id=None, changes={}, changed=False)
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="COMPETENCY_UPSERTED",
                       origin=origin, changes={"competency": change})


def remove_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    expected_profile_version: int | None = None,
    origin: Origin | None = None,
) -> EditResult:
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        row = conn.execute(
            "SELECT * FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (competency_id, tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Competencia no encontrada")
        conn.execute("DELETE FROM worker_competencies WHERE id = ? AND tenant_id = ?", (competency_id, tenant_id))
        removed = {"id": competency_id, "from": {"activity_code": str(row["activity_code"]),
                                                  "crop_code": row["crop_code"], "backing_status": str(row["backing_status"])}}
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="COMPETENCY_REMOVED",
                       origin=origin, changes={"competency": removed})


def link_evidence(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    evidence_id: str,
    unlink: bool = False,
    expected_profile_version: int | None = None,
    origin: Origin | None = None,
) -> EditResult:
    """Vincula/desvincula evidencia propia del trabajador a una competencia (la evidencia la revisa F09)."""
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        current = _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        row = conn.execute(
            "SELECT * FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (competency_id, tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Competencia no encontrada")
        evidence = conn.execute(
            "SELECT id FROM evidence_records WHERE id = ? AND tenant_id = ? AND subject_type = 'WORKER' AND subject_id = ?",
            (evidence_id, tenant_id, worker_id),
        ).fetchone()
        if evidence is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Evidencia no encontrada para este trabajador")
        ids = load_list(row["evidence_ids_json"])
        updated = [e for e in ids if e != evidence_id] if unlink else list(dict.fromkeys([*ids, evidence_id]))
        if updated == ids:
            return EditResult(profile_version=current, revision_id=None, changes={}, changed=False)
        status = str(row["backing_status"])
        if unlink and not updated and status == "DOCUMENT_BACKED":
            status = "DECLARED"
        conn.execute(
            "UPDATE worker_competencies SET evidence_ids_json = ?, backing_status = ?, updated_at = ? WHERE id = ?",
            (json.dumps(updated), status, iso(clock.now()), competency_id),
        )
        return _finish(
            conn, clock, tenant_id=tenant_id, worker_id=worker_id,
            action="EVIDENCE_UNLINKED" if unlink else "EVIDENCE_LINKED", origin=origin,
            changes={"competency": {"id": competency_id, "evidence_ids": {"from": ids, "to": updated}}},
        )


def review_competency(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    competency_id: str,
    decision: str,
    reason: str,
    reviewer_id: str,
    reviewer_type: ActorType = ActorType.REVIEWER,
) -> EditResult:
    """Corrección autorizada del respaldo de una competencia (revisión humana; nunca la dispara un LLM)."""
    if decision not in REVIEW_DECISIONS:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Decisión de revisión inválida", {"decision": decision})
    if decision in {"DISPUTED", "PENDING_REVIEW"} and not reason.strip():
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Indica el motivo de la revisión")
    with tx(conn):
        _begin(conn, clock, tenant_id, worker_id, None)
        row = conn.execute(
            "SELECT * FROM worker_competencies WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (competency_id, tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Competencia no encontrada")
        if decision == "DOCUMENT_BACKED":
            ids = load_list(row["evidence_ids_json"])
            reviewed = [
                r for r in conn.execute(
                    f"SELECT id FROM evidence_records WHERE tenant_id = ? AND status = 'EVIDENCIA_REVISADA' "
                    f"AND id IN ({','.join('?' for _ in ids) or 'NULL'})", (tenant_id, *ids)
                ).fetchall()
            ]
            if not reviewed:
                raise YuntaError(
                    ErrorCode.CONFLICT,
                    "Respaldo documental requiere al menos una evidencia revisada vinculada a la competencia.",
                    {"reason_code": "EVIDENCE_REQUIRED"},
                )
        before = str(row["backing_status"])
        if before == decision:
            return EditResult(profile_version=int(load_worker(conn, worker_id, tenant_id)["profile_version"]),
                              revision_id=None, changes={}, changed=False)
        conn.execute(
            "UPDATE worker_competencies SET backing_status = ?, updated_at = ? WHERE id = ?",
            (decision, iso(clock.now()), competency_id),
        )
        return _finish(
            conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="COMPETENCY_REVIEWED",
            origin=Origin(source="REVIEW", actor_type=reviewer_type, actor_id=reviewer_id, reason=reason.strip()),
            changes={"competency": {"id": competency_id, "backing_status": {"from": before, "to": decision}}},
        )


def add_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule: dict[str, Any],
    expected_profile_version: int | None = None,
    origin: Origin | None = None,
) -> EditResult:
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        current = _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        change, windows = _apply_rule(conn, clock, tenant_id=tenant_id, worker_id=worker_id, rule=rule)
        if not change:
            return EditResult(profile_version=current, revision_id=None, changes={}, changed=False)
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="AVAILABILITY_ADDED",
                       origin=origin, changes={"availability_rule": change}, windows=windows)


def remove_rule(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    rule_id: str,
    expected_profile_version: int | None = None,
    origin: Origin | None = None,
) -> EditResult:
    origin = origin or Origin(actor_id=worker_id)
    with tx(conn):
        _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        rule = conn.execute(
            "SELECT * FROM worker_availability_rules WHERE id = ? AND tenant_id = ? AND worker_id = ? AND active = 1",
            (rule_id, tenant_id, worker_id),
        ).fetchone()
        if rule is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Regla de disponibilidad no encontrada")
        conn.execute("UPDATE worker_availability_rules SET active = 0, updated_at = ? WHERE id = ?", (iso(clock.now()), rule_id))
        state = {"EXACT": "AVAILABLE", "EXCEPTION_UNAVAILABLE": "UNAVAILABLE"}.get(str(rule["rule_kind"]))
        if state and rule["start_at"] and rule["end_at"]:
            conn.execute(
                "DELETE FROM worker_availability WHERE tenant_id = ? AND worker_id = ? AND start_at = ? "
                "AND end_at = ? AND state = ?",
                (tenant_id, worker_id, rule["start_at"], rule["end_at"], state),
            )
        removed = {"id": rule_id, "from": {k: rule[k] for k in ("rule_kind", "weekday", "start_time", "end_time", "start_at", "end_at")}}
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action="AVAILABILITY_REMOVED",
                       origin=origin, changes={"availability_rule": removed})


def apply_patch(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    patch: dict[str, Any],
    origin: Origin,
    action: str,
    expected_profile_version: int | None = None,
) -> EditResult:
    """Aplica una propuesta ya **confirmada por una persona** como un único cambio atómico y versionado.

    ``patch`` admite ``competencies`` (lista), ``availability_rules`` (lista) y ``profile`` (dict de campos).
    Si alguna parte es inválida se revierte todo: no quedan cambios parciales.
    """
    if action not in {"INTERVIEW_CONFIRMED", "ENRICHMENT_CONFIRMED"}:
        raise ValueError("acción de parche no soportada")
    with tx(conn):
        current = _begin(conn, clock, tenant_id, worker_id, expected_profile_version)
        changes: dict[str, Any] = {}
        competencies = [
            c for c in (
                _apply_competency(
                    conn, clock, tenant_id=tenant_id, worker_id=worker_id, activity_code=str(item["activity_code"]),
                    crop_code=item.get("crop_code"), seasons_declared=item.get("seasons_declared"),
                    years_declared=item.get("years_declared"), tasks_description=str(item.get("tasks_description") or ""),
                    merge=True,
                )
                for item in patch.get("competencies", [])
            ) if c
        ]
        if competencies:
            changes["competencies"] = competencies
        rules: list[dict[str, Any]] = []
        windows: list[tuple[str, str, str]] = []
        for raw_rule in patch.get("availability_rules", []):
            change, rule_windows = _apply_rule(conn, clock, tenant_id=tenant_id, worker_id=worker_id, rule=raw_rule)
            if change:
                rules.append(change)
                windows.extend(rule_windows)
        if rules:
            changes["availability_rules"] = rules
        profile_diff = _apply_profile_fields(conn, clock, tenant_id, worker_id, dict(patch.get("profile") or {}))
        if profile_diff:
            changes["profile"] = profile_diff
        if not changes:
            return EditResult(profile_version=current, revision_id=None, changes={}, changed=False)
        return _finish(conn, clock, tenant_id=tenant_id, worker_id=worker_id, action=action, origin=origin,
                       changes=changes, windows=windows)


def list_revisions(
    conn: sqlite3.Connection, *, tenant_id: str, worker_id: str, limit: int = 50
) -> list[dict[str, Any]]:
    load_worker(conn, worker_id, tenant_id)
    rows = conn.execute(
        "SELECT * FROM passport_revisions WHERE tenant_id = ? AND worker_id = ? "
        "ORDER BY profile_version DESC, created_at DESC LIMIT ?",
        (tenant_id, worker_id, max(1, min(limit, 200))),
    ).fetchall()
    return [
        {
            "id": str(r["id"]),
            "profile_version": int(r["profile_version"]),
            "action": str(r["action"]),
            "source": str(r["source"]),
            "actor_type": str(r["actor_type"]),
            "actor_id": str(r["actor_id"]),
            "changes": json.loads(r["changes_json"]),
            "llm_trace_ids": json.loads(r["llm_trace_ids_json"]),
            "interview_session_id": r["interview_session_id"],
            "enrichment_plan_id": r["enrichment_plan_id"],
            "reason": str(r["reason"] or ""),
            "created_at": str(r["created_at"]),
        }
        for r in rows
    ]
