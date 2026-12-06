"""Adaptador del Optimizador Multifaena YOE/F05 (solo lectura sobre cupos; ADR 0004 D7)."""

from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from typing import Any

from yunta.config import Settings
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.extensions import CONTRACT_VERSION, ExtensionManifest
from yunta.contracts.ports import Capability
from yunta.db import write_tx
from yunta.domain import policy
from yunta.domain.compatibility import CompatibilityStatus, evaluate
from yunta.engines import ensure_optimization_on_path
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services import assignments
from yunta.services.common import load_faena, load_list
from yunta.services.transport import configured as transport_configured

ensure_optimization_on_path()

from yunta_opt import opportunity_cost, prepare, solve, validate_plan  # noqa: E402
from yunta_opt.contracts import (  # noqa: E402
    Candidate,
    Commitment,
    Plan,
    Resource,
    Shift,
    Snapshot,
    Window,
    Worker,
)


OPTIMIZER_MANIFEST = ExtensionManifest(
    extension_id="yunta.yoe_optimizer",
    version="1.0.0",
    capability=Capability.OPTIMIZER,
    contract_version=CONTRACT_VERSION,
    description="Motor matemático prescriptivo multifaena YOE (F05), solo lectura.",
    enabled=True,
)


def serialize_plan(plan: Plan, *, candidate_meta: dict[str, dict[str, str]] | None = None) -> dict[str, Any]:
    meta = candidate_meta or {}
    proposals = [
        {
            "option_id": oid,
            "worker_id": meta.get(oid, {}).get("worker_id"),
            "faena_id": meta.get(oid, {}).get("faena_id"),
            "transport_option_id": meta.get(oid, {}).get("transport_option_id"),
        }
        for oid in plan.option_ids
    ]
    return {
        "snapshot_hash": plan.snapshot_hash,
        "solver_status": plan.solver_status,
        "solver_version": "yoe-v1.0-demo",
        "policy_id": "yoe-v1.0-demo",
        "mutates_state": False,
        "provenance": "synthetic",
        "option_ids": list(plan.option_ids),
        "proposals": proposals,
        "coverage": plan.coverage,
        "deficits": [{"faena_id": fid, "deficit": gap} for fid, gap in plan.deficits],
        "stage_values": list(plan.stage_values),
        "bounds": list(plan.bounds) if plan.bounds is not None else None,
        "reasons": list(plan.reasons),
        "forced_option_id": plan.forced_option_id,
        "excluded": [
            {"option_id": oid, "reasons": list(reasons)} for oid, reasons in plan.excluded
        ],
        "objective_bounds": [
            {
                "name": b.name,
                "value": b.value,
                "lower": b.lower,
                "upper": b.upper,
                "proven": b.proven,
            }
            for b in plan.objective_bounds
        ],
    }


def _parse_window(raw: Any) -> Window:
    if isinstance(raw, Window):
        return raw
    if isinstance(raw, dict):
        return Window(
            datetime.fromisoformat(str(raw["start"])),
            datetime.fromisoformat(str(raw["end"])),
        )
    raise ValueError("Ventana inválida en snapshot")


def _snapshot_from_dict(payload: dict[str, Any]) -> tuple[Snapshot, dict[str, dict[str, str]]]:
    if isinstance(payload.get("snapshot"), Snapshot):
        return payload["snapshot"], dict(payload.get("candidate_meta") or {})
    if not payload.get("workers") or not payload.get("shifts"):
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Snapshot incompleto para ejecutar el solver YOE",
            {"required": ["workers", "shifts", "horizon"]},
        )
    as_of_raw = payload.get("as_of")
    as_of = (
        as_of_raw
        if isinstance(as_of_raw, datetime)
        else datetime.fromisoformat(str(as_of_raw))
        if as_of_raw
        else datetime.now(timezone.utc)
    )
    horizon_raw = payload.get("horizon")
    horizon = _parse_window(horizon_raw) if horizon_raw else Window(as_of, as_of)
    workers = tuple(
        w
        if isinstance(w, Worker)
        else Worker(
            id=str(w["id"]),
            availability=tuple(_parse_window(win) for win in w.get("availability", ())),
            skills=tuple(str(s) for s in w.get("skills", ())),
            allows_contact=bool(w.get("allows_contact", True)),
            wait_minutes=int(w.get("wait_minutes", 0)),
        )
        for w in payload["workers"]
    )
    shifts = tuple(
        s
        if isinstance(s, Shift)
        else Shift(
            id=str(s["id"]),
            window=_parse_window(s["window"]),
            capacity=int(s["capacity"]),
            cutoff=datetime.fromisoformat(str(s["cutoff"])),
            skills=tuple(str(sk) for sk in s.get("skills", ())),
            published=bool(s.get("published", True)),
        )
        for s in payload["shifts"]
    )
    resources = tuple(
        r
        if isinstance(r, Resource)
        else Resource(id=str(r["id"]), capacity=int(r["capacity"]))
        for r in payload.get("resources", ())
    )
    candidate_meta: dict[str, dict[str, str]] = {}
    candidates = []
    for c in payload.get("candidates", ()):
        if isinstance(c, Candidate):
            candidates.append(c)
            candidate_meta[c.id] = {"worker_id": c.worker_id, "faena_id": c.shift_id}
        else:
            cand = Candidate(
                id=str(c["id"]),
                worker_id=str(c["worker_id"]),
                shift_id=str(c["shift_id"]),
                occupancy=_parse_window(c["occupancy"]),
                resources=tuple((str(rid), int(qty)) for rid, qty in c.get("resources", ())),
                preference=c.get("preference"),
                travel_minutes=c.get("travel_minutes"),
                continuity=bool(c.get("continuity", False)),
                terms_allowed=bool(c.get("terms_allowed", True)),
            )
            candidates.append(cand)
            candidate_meta[cand.id] = {"worker_id": cand.worker_id, "faena_id": cand.shift_id}
    commitments = tuple(
        cm
        if isinstance(cm, Commitment)
        else Commitment(
            id=str(cm["id"]),
            worker_id=str(cm["worker_id"]),
            shift_id=str(cm["shift_id"]),
            occupancy=_parse_window(cm["occupancy"]),
            resources=tuple((str(rid), int(qty)) for rid, qty in cm.get("resources", ())),
        )
        for cm in payload.get("commitments", ())
    )
    snap = Snapshot(
        tenant_id=str(payload.get("tenant_id", "T01")),
        version=max(1, int(payload.get("version", 1))),
        as_of=as_of,
        horizon=horizon,
        workers=workers,
        shifts=shifts,
        resources=resources,
        candidates=tuple(candidates),
        commitments=commitments,
    )
    return snap, candidate_meta


class YoeOptimizerAdapter:
    """Implementación del puerto ``OptimizerPort`` registrada en el Core."""

    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Ejecuta el motor matemático YOE F05 sobre un snapshot estructurado (sin mutar estado)."""
        if snapshot.get("conn") is not None and snapshot.get("clock") is not None and snapshot.get("tenant_id"):
            return propose_for_tenant(
                snapshot["conn"],
                snapshot["clock"],
                str(snapshot["tenant_id"]),
                timeout_seconds=float(snapshot.get("timeout_seconds", 2.0)),
            )
        snap, candidate_meta = _snapshot_from_dict(snapshot)
        problem = prepare(snap)
        plan = solve(problem, timeout_seconds=float(snapshot.get("timeout_seconds", 2.0)))
        validate_plan(plan, problem)
        result = serialize_plan(plan, candidate_meta=candidate_meta)
        result["unfilled"] = [dict(d) for d in result.get("deficits", ())]
        return result


def propose_for_tenant(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Ejecuta el solver F05 sobre el snapshot persistido del tenant sin reservar ni confirmar cupos."""
    built = build_snapshot(conn, clock, tenant_id)
    problem = prepare(built.snapshot)
    plan = solve(problem, timeout_seconds=timeout_seconds)
    validate_plan(plan, problem)
    payload = serialize_plan(plan, candidate_meta=built.candidate_meta)
    payload["tenant_id"] = tenant_id
    payload["as_of"] = built.snapshot.as_of.isoformat()
    payload["note"] = (
        "Propuesta prescriptiva F05 de solo lectura. La convocatoria operativa vigente sigue siendo FIFO (D1/D7)."
    )
    return payload


def evaluate_opportunity_cost(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    option_id: str,
    *,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Calcula el costo de oportunidad al forzar una opción específica en el snapshot actual."""
    built = build_snapshot(conn, clock, tenant_id)
    problem = prepare(built.snapshot)
    try:
        comparison = opportunity_cost(problem, option_id, timeout_seconds=timeout_seconds)
    except ValueError as exc:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Opción de optimización desconocida",
            {"option_id": option_id, "detalle": str(exc)},
        ) from exc
    return {
        "tenant_id": tenant_id,
        "option_id": option_id,
        "coverage_delta": comparison.coverage_delta,
        "baseline": serialize_plan(comparison.baseline, candidate_meta=built.candidate_meta),
        "forced": serialize_plan(comparison.alternative, candidate_meta=built.candidate_meta),
        "mutates_state": False,
    }


def offer_batch_fifo(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    faena_id: str,
    actor_id: str = "CONTRACTOR",
    worker_ids: list[str] | None = None,
    max_offers: int | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """Despacha ofertas FIFO compatibles (D1) sin reservar ni auto-confirmar cupos."""
    faena = load_faena(conn, faena_id, tenant_id)
    if faena["status"] != "PUBLISHED":
        raise YuntaError(ErrorCode.INVALID_STATE, "La faena no está publicada", {"faena_id": faena_id})

    confirmed_cnt = conn.execute(
        "SELECT COUNT(*) FROM assignments WHERE faena_id = ? AND state = 'CONFIRMADA'",
        (faena_id,),
    ).fetchone()[0]
    residual = max(0, int(faena["capacity"]) - int(confirmed_cnt))

    candidate_rows = conn.execute(
        "SELECT w.*, wl.id AS waitlist_id, wl.first_yes_received_at, wl.tie_break_id "
        "FROM workers w "
        "LEFT JOIN waitlist wl ON wl.worker_id = w.id AND wl.faena_id = ? AND wl.state = 'EN_ESPERA' "
        "WHERE w.tenant_id = ? AND w.active = 1 "
        "ORDER BY wl.first_yes_received_at IS NULL, wl.first_yes_received_at, wl.tie_break_id, w.id",
        (faena_id, tenant_id),
    ).fetchall()

    requested_set = set(worker_ids) if worker_ids else None
    faena_start = policy.parse(str(faena["start_at"]))
    faena_end = policy.parse(str(faena["end_at"]))
    dispatched: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    required_skills = load_list(faena["required_skills"])
    transport_by_worker = None
    if transport_configured(conn, faena_id):
        built = build_snapshot(conn, clock, tenant_id, faena_ids_filter={faena_id}, realtime_clock=True)
        transport_by_worker = {}
        for option in sorted(prepare(built.snapshot).options, key=lambda row: (-(row.preference or 0), row.id)):
            transport_id = built.candidate_meta[option.id].get("transport_option_id")
            if transport_id:
                transport_by_worker.setdefault(option.worker_id, transport_id)

    for row in candidate_rows:
        wid = str(row["id"])
        if not bool(row["opt_in"]) and row["waitlist_id"] is None:
            skipped.append({"worker_id": wid, "reason": "CONTACT_NOT_ALLOWED"})
            continue
        if requested_set is not None and wid not in requested_set:
            continue
        if max_offers is not None and len(dispatched) >= max_offers:
            break
        if transport_by_worker is not None and wid not in transport_by_worker:
            skipped.append({"worker_id": wid, "reason": "NO_ELIGIBLE_TRANSPORT"})
            continue
        compat = evaluate(
            worker_skills=load_list(row["skills_declared"]),
            required_skills=required_skills,
            worker_profile_version=int(row["profile_version"]),
            faena_version=int(faena["version"]),
        )
        if compat.status is not CompatibilityStatus.ELIGIBLE:
            skipped.append({"worker_id": wid, "reason": compat.status.value})
            continue
        existing = conn.execute(
            "SELECT state FROM assignments WHERE worker_id = ? AND faena_id = ? "
            "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA')",
            (wid, faena_id),
        ).fetchone()
        if existing is not None:
            skipped.append({"worker_id": wid, "reason": f"ALREADY_{existing['state']}"})
            continue
        overlap_rows = conn.execute(
            "SELECT f.id, f.start_at, f.end_at FROM assignments a JOIN faenas f ON f.id = a.faena_id "
            "WHERE a.worker_id = ? AND a.state IN ('CONFIRMADA', 'ASISTIO')",
            (wid,),
        ).fetchall()
        if any(
            policy.parse(str(ov["start_at"])) < faena_end and faena_start < policy.parse(str(ov["end_at"]))
            for ov in overlap_rows
        ):
            skipped.append({"worker_id": wid, "reason": "DOUBLE_COMMITMENT"})
            continue

        item_key = f"{idempotency_key}:{faena_id}:{wid}" if idempotency_key else None
        try:
            res = assignments.offer(
                conn,
                clock,
                tenant_id=tenant_id,
                faena_id=faena_id,
                worker_id=wid,
                actor_id=actor_id,
                idempotency_key=item_key,
                allow_waitlist_consent=row["waitlist_id"] is not None,
                transport_option_id=transport_by_worker[wid] if transport_by_worker is not None else None,
            )
            dispatched.append(
                {
                    "assignment_id": res["id"],
                    "worker_id": wid,
                    "faena_id": faena_id,
                    "state": res["state"],
                }
            )
        except YuntaError as exc:
            skipped.append({"worker_id": wid, "reason": exc.code.value})

    return {
        "policy": "FIFO_COMPATIBLE",
        "tenant_id": tenant_id,
        "faena_id": faena_id,
        "residual_capacity": residual,
        "dispatched": dispatched,
        "skipped": skipped,
        "mutates_state": bool(dispatched),
    }


def dispatch_approved_proposal(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    settings: Settings,
    actor_id: str,
    expected_snapshot_hash: str,
    approve: bool,
    option_ids: list[str] | None = None,
    fallback_to_fifo: bool = False,
    idempotency_key: str | None = None,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Ejecuta convocatoria gobernada sobre una propuesta YOE (bajo bandera ADR 0006) con fallback FIFO."""
    if not approve:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Se requiere aprobación operacional explícita (`approve=true`) para convocar.",
        )

    with write_tx(conn, allow_nested=True):
        if not settings.optimized_waves_enabled:
            if fallback_to_fifo:
                faena_rows = conn.execute(
                    "SELECT id FROM faenas WHERE tenant_id = ? AND status = 'PUBLISHED' ORDER BY start_at, id",
                    (tenant_id,),
                ).fetchall()
                all_dispatched: list[dict[str, Any]] = []
                all_skipped: list[dict[str, str]] = []
                for frow in faena_rows:
                    batch = offer_batch_fifo(
                        conn,
                        clock,
                        tenant_id=tenant_id,
                        faena_id=str(frow["id"]),
                        actor_id=actor_id,
                        idempotency_key=idempotency_key,
                    )
                    all_dispatched.extend(batch["dispatched"])
                    all_skipped.extend(batch["skipped"])
                return {
                    "mode": "FIFO_COMPATIBLE_FALLBACK",
                    "optimized_waves_enabled": False,
                    "snapshot_hash": expected_snapshot_hash,
                    "dispatched": all_dispatched,
                    "skipped": all_skipped,
                    "mutates_state": bool(all_dispatched),
                    "note": "OPTIMIZED_WAVES_ENABLED=false; convocatoria ejecutada mediante baseline FIFO_COMPATIBLE.",
                }
            raise YuntaError(
                ErrorCode.FORBIDDEN,
                "Las olas optimizadas F05 están apagadas (OPTIMIZED_WAVES_ENABLED=false; ADR 0006). "
                "Usa FIFO_COMPATIBLE o activa la bandera tras autorización.",
                {"feature_flag": "OPTIMIZED_WAVES_ENABLED"},
            )

        built = build_snapshot(conn, clock, tenant_id)
        problem = prepare(built.snapshot)
        plan = solve(problem, timeout_seconds=timeout_seconds)
        validate_plan(plan, problem)

        if plan.snapshot_hash != expected_snapshot_hash:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "Snapshot obsoleto antes de convocar: recalcula la propuesta YOE.",
                {
                    "reason_code": "STALE_SNAPSHOT",
                    "expected": expected_snapshot_hash,
                    "actual": plan.snapshot_hash,
                },
            )

        chosen_ids = list(plan.option_ids)
        if option_ids is not None:
            allowed = set(plan.option_ids)
            invalid = [oid for oid in option_ids if oid not in allowed]
            if invalid:
                raise YuntaError(
                    ErrorCode.VALIDATION_ERROR,
                    "Las opciones seleccionadas no pertenecen al plan vigente.",
                    {"invalid_option_ids": invalid},
                )
            chosen_ids = list(option_ids)

        residual_map = dict(problem.residual)
        dispatched: list[dict[str, Any]] = []
        skipped: list[dict[str, str]] = []

        for oid in chosen_ids:
            meta = built.candidate_meta.get(oid)
            if not meta:
                skipped.append({"option_id": oid, "reason": "UNKNOWN_OPTION"})
                continue
            fid = meta["faena_id"]
            wid = meta["worker_id"]
            if residual_map.get(fid, 0) <= 0:
                skipped.append({"option_id": oid, "worker_id": wid, "faena_id": fid, "reason": "NO_RESIDUAL_CAPACITY"})
                continue
            item_key = f"{idempotency_key}:{oid}" if idempotency_key else None
            try:
                res = assignments.offer(
                    conn,
                    clock,
                    tenant_id=tenant_id,
                    faena_id=fid,
                    worker_id=wid,
                    actor_id=actor_id,
                    idempotency_key=item_key,
                    transport_option_id=meta.get("transport_option_id"),
                )
                dispatched.append(
                    {
                        "option_id": oid,
                        "assignment_id": res["id"],
                        "worker_id": wid,
                        "faena_id": fid,
                        "state": res["state"],
                    }
                )
            except YuntaError as exc:
                skipped.append({"option_id": oid, "worker_id": wid, "faena_id": fid, "reason": exc.code.value})

        return {
            "mode": "OPTIMIZED_WAVES",
            "optimized_waves_enabled": True,
            "snapshot_hash": plan.snapshot_hash,
            "dispatched": dispatched,
            "skipped": skipped,
            "mutates_state": bool(dispatched),
            "note": "Ofertas enviadas sin reserva de cupo; requiere aceptación explícita del trabajador.",
        }
