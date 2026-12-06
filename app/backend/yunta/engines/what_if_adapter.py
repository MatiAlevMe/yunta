"""Adaptador de What-If Prescriptivo (F08) y Económico (F14) en modo solo lectura."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from yunta.config import Settings
from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines import ensure_optimization_on_path
from yunta.engines.optimizer_adapter import dispatch_approved_proposal, propose_for_tenant
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services.common import new_id
from yunta.services.idempotency import IdempotencyScope, lookup, store

ensure_optimization_on_path()

from yunta_opt.contracts import Candidate, Window  # noqa: E402
from yunta_opt.snapshot import snapshot_hash  # noqa: E402
from yunta_what_if import (  # noqa: E402
    EconomicInput,
    Intervention,
    ScenarioRequest,
    diagnose,
    economics_port,
    recommend,
    scenario_port,
)


def _serialize_result(result) -> dict[str, Any]:
    raw = dict(result.to_dict())
    raw["mutates_state"] = False
    raw["provenance"] = "synthetic"
    return raw


def diagnose_tenant(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Ejecuta el diagnóstico contrafactual base F08 sobre el snapshot del tenant."""
    built = build_snapshot(conn, clock, tenant_id)
    response_rows = conn.execute(
        "SELECT worker_id, faena_id, state FROM assignments WHERE tenant_id = ?",
        (tenant_id,),
    ).fetchall()
    state_map = {
        "RECHAZADA": "DECLINED",
        "OFERTA_ENVIADA": "PENDING",
    }
    response_states = tuple(
        (f"OPT-{r['worker_id']}-{r['faena_id']}", state_map[str(r["state"])])
        for r in response_rows
        if str(r["state"]) in state_map
    )
    result = diagnose(built.snapshot, response_states=response_states, timeout_seconds=timeout_seconds)
    payload = _serialize_result(result)
    payload["tenant_id"] = tenant_id
    payload["as_of"] = built.snapshot.as_of.isoformat()
    return payload


def run_scenario(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    actor_id: str,
    scenario_id: str | None,
    interventions_data: list[dict[str, Any]],
    expected_snapshot_hash: str | None = None,
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Simula intervenciones hipotéticas F08 sin mutar faenas ni cupos y guarda el artefacto."""
    built = build_snapshot(conn, clock, tenant_id)
    shift_windows = {shift.id: shift.window for shift in built.snapshot.shifts}

    interventions: list[Intervention] = []
    for idx, item in enumerate(interventions_data):
        kind = str(item.get("kind") or "ADD_PICKUP")
        if kind != "ADD_PICKUP":
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Tipo de intervención no soportado",
                {"kind": kind},
            )
        candidates: list[Candidate] = []
        for cand in item.get("candidates", []):
            faena_id = str(cand["faena_id"])
            worker_id = str(cand["worker_id"])
            if cand.get("start_at") and cand.get("end_at"):
                win = Window(
                    datetime.fromisoformat(str(cand["start_at"])),
                    datetime.fromisoformat(str(cand["end_at"])),
                )
            elif faena_id in shift_windows:
                win = shift_windows[faena_id]
            else:
                raise YuntaError(
                    ErrorCode.VALIDATION_ERROR,
                    "La intervención referencia una faena inexistente o no publicada",
                    {"faena_id": faena_id},
                )
            res_pairs = tuple(
                (str(res_id), int(qty)) for res_id, qty in cand.get("resources", [])
            )
            candidates.append(
                Candidate(
                    id=str(cand.get("id") or f"SCEN-{idx}-{worker_id}-{faena_id}"),
                    worker_id=worker_id,
                    shift_id=faena_id,
                    occupancy=win,
                    resources=res_pairs,
                    preference=cand.get("preference"),
                    travel_minutes=cand.get("travel_minutes"),
                    continuity=bool(cand.get("continuity", False)),
                    terms_allowed=bool(cand.get("terms_allowed", True)),
                )
            )
        extra_cap = tuple(
            (str(res_id), int(amount)) for res_id, amount in item.get("extra_capacity", [])
        )
        interventions.append(
            Intervention(
                id=str(item.get("id") or f"INT-{idx + 1}"),
                kind=kind,
                candidates=tuple(candidates),
                extra_capacity=extra_cap,
                cost_minor=item.get("cost_minor"),
                assumptions=tuple(str(a) for a in item.get("assumptions", ())),
            )
        )

    scen_id = (scenario_id or new_id("SCN-")).strip()
    request = ScenarioRequest(
        scenario_id=scen_id,
        snapshot=built.snapshot,
        interventions=tuple(interventions),
        expected_snapshot_hash=expected_snapshot_hash,
        timeout_seconds=timeout_seconds,
    )
    try:
        result = scenario_port().simulate(request)
    except ValueError as exc:
        raise YuntaError(
            ErrorCode.CONFLICT if "mismatch" in str(exc) else ErrorCode.VALIDATION_ERROR,
            "No se pudo simular el escenario What-If",
            {"detalle": str(exc)},
        ) from exc

    serialized = _serialize_result(result)
    serialized["tenant_id"] = tenant_id
    serialized["as_of"] = built.snapshot.as_of.isoformat()
    now_iso = iso(clock.now())
    with write_tx(conn):
        conn.execute(
            "INSERT INTO scenarios (id, tenant_id, base_snapshot_hash, status, request_json, result_json, "
            "created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET base_snapshot_hash=excluded.base_snapshot_hash, "
            "status=excluded.status, request_json=excluded.request_json, result_json=excluded.result_json",
            (
                scen_id,
                tenant_id,
                result.base_snapshot_hash,
                result.status.value,
                json.dumps(interventions_data, ensure_ascii=False),
                json.dumps(serialized, ensure_ascii=False),
                actor_id,
                now_iso,
            ),
        )
    return serialized


def get_scenario(conn: sqlite3.Connection, tenant_id: str, scenario_id: str) -> dict[str, Any]:
    row = conn.execute(
        "SELECT result_json, created_by, created_at FROM scenarios WHERE id = ? AND tenant_id = ?",
        (scenario_id, tenant_id),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Escenario no encontrado", {"scenario_id": scenario_id})
    payload = json.loads(row["result_json"])
    payload["created_by"] = row["created_by"]
    payload["created_at"] = row["created_at"]
    return payload


def evaluate_scenario_economics(
    conn: sqlite3.Connection,
    tenant_id: str,
    scenario_id: str,
    *,
    currency: str,
    contribution_per_journey_minor: int,
    incremental_action_cost_minor: int,
    realization_rate_bps: int,
    assumptions_source: str,
    note: str,
    existing_cost_minor: int = 0,
    additional_journeys_override: int | None = None,
) -> dict[str, Any]:
    """Calcula economía exacta F14 en Decimal sobre un escenario persistido."""
    scenario = get_scenario(conn, tenant_id, scenario_id)
    delta = additional_journeys_override
    if delta is None:
        raw_delta = scenario.get("coverage_delta")
        delta = int(raw_delta) if raw_delta is not None else 0

    econ_input = EconomicInput(
        scenario_id=scenario_id,
        scenario_version=1,
        currency=currency.upper(),
        additional_journeys_potential=delta,
        contribution_per_journey_minor=contribution_per_journey_minor,
        incremental_action_cost_minor=incremental_action_cost_minor,
        realization_rate_bps=realization_rate_bps,
        assumptions_source=assumptions_source,
        note=note,
        existing_cost_minor=existing_cost_minor,
    )
    try:
        res = economics_port().evaluate(econ_input)
    except ValueError as exc:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Supuestos económicos inválidos",
            {"detalle": str(exc)},
        ) from exc

    output = dict(res.to_dict())
    sensitivity = []
    for rate_bps in (5000, 6500, 8000, 9500, 10000):
        sens_res = economics_port().evaluate(
            EconomicInput(
                scenario_id=scenario_id,
                scenario_version=1,
                currency=currency.upper(),
                additional_journeys_potential=delta,
                contribution_per_journey_minor=contribution_per_journey_minor,
                incremental_action_cost_minor=incremental_action_cost_minor,
                realization_rate_bps=rate_bps,
                assumptions_source=assumptions_source,
                note=note,
                existing_cost_minor=existing_cost_minor,
            )
        )
        sens_dict = dict(sens_res.to_dict())
        sensitivity.append(
            {
                "realization_rate_bps": rate_bps,
                "expected_journeys": sens_dict["expected_journeys"],
                "expected_contribution_minor": sens_dict["expected_contribution_minor"],
                "net_benefit_minor": sens_dict["net_benefit_minor"],
                "roi_bps": sens_dict["roi_bps"],
            }
        )
    output["realization_sensitivity"] = sensitivity
    output["tenant_id"] = tenant_id
    output["provenance"] = assumptions_source.lower()
    output["assumptions_source"] = assumptions_source
    output["note"] = note
    output["disclaimer"] = (
        "Estimación contrafactual aritmética basada en supuestos declarados; "
        "no representa ingresos realizados ni compromisos contables."
    )
    output["mutates_state"] = False
    return output


def _build_interventions(
    interventions_data: list[dict[str, Any]],
    shift_windows: dict[str, Window],
) -> list[Intervention]:
    interventions: list[Intervention] = []
    for idx, item in enumerate(interventions_data):
        kind = str(item.get("kind") or "ADD_PICKUP")
        if kind != "ADD_PICKUP":
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "Tipo de intervención no soportado",
                {"kind": kind},
            )
        candidates: list[Candidate] = []
        for cand in item.get("candidates", []):
            faena_id = str(cand["faena_id"])
            worker_id = str(cand["worker_id"])
            if cand.get("start_at") and cand.get("end_at"):
                win = Window(
                    datetime.fromisoformat(str(cand["start_at"])),
                    datetime.fromisoformat(str(cand["end_at"])),
                )
            elif faena_id in shift_windows:
                win = shift_windows[faena_id]
            else:
                raise YuntaError(
                    ErrorCode.VALIDATION_ERROR,
                    "La intervención referencia una faena inexistente o no publicada",
                    {"faena_id": faena_id},
                )
            res_pairs = tuple(
                (str(res_id), int(qty)) for res_id, qty in cand.get("resources", [])
            )
            candidates.append(
                Candidate(
                    id=str(cand.get("id") or f"SCEN-{idx}-{worker_id}-{faena_id}"),
                    worker_id=worker_id,
                    shift_id=faena_id,
                    occupancy=win,
                    resources=res_pairs,
                    preference=cand.get("preference"),
                    travel_minutes=cand.get("travel_minutes"),
                    continuity=bool(cand.get("continuity", False)),
                    terms_allowed=bool(cand.get("terms_allowed", True)),
                )
            )
        extra_cap = tuple(
            (str(res_id), int(amount)) for res_id, amount in item.get("extra_capacity", [])
        )
        interventions.append(
            Intervention(
                id=str(item.get("id") or f"INT-{idx + 1}"),
                kind=kind,
                candidates=tuple(candidates),
                extra_capacity=extra_cap,
                cost_minor=item.get("cost_minor"),
                assumptions=tuple(str(a) for a in item.get("assumptions", ())),
            )
        )
    return interventions


def compare_scenarios(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    *,
    alternatives: list[dict[str, Any]],
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Compara múltiples intervenciones factibles F08 y las ordena por cobertura y costo."""
    built = build_snapshot(conn, clock, tenant_id)
    shift_windows = {shift.id: shift.window for shift in built.snapshot.shifts}
    interventions = _build_interventions(alternatives, shift_windows)
    try:
        ranked = recommend(built.snapshot, tuple(interventions), timeout_seconds=timeout_seconds)
    except ValueError as exc:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Alternativas de comparación What-If inválidas",
            {"detalle": str(exc)},
        ) from exc

    return {
        "tenant_id": tenant_id,
        "base_snapshot_hash": snapshot_hash(built.snapshot),
        "as_of": built.snapshot.as_of.isoformat(),
        "mutates_state": False,
        "comparisons": [_serialize_result(item) for item in ranked],
    }


def apply_scenario(
    conn: sqlite3.Connection,
    clock: Clock,
    tenant_id: str,
    settings: Settings,
    *,
    scenario_id: str,
    actor_id: str,
    approve: bool,
    expected_version: int,
    expected_snapshot_hash: str,
    idempotency_key: str,
    dispatch_offers: bool = False,
    fallback_to_fifo: bool = True,
) -> dict[str, Any]:
    """Aplica un escenario What-If aprobado con revalidación de snapshot, idempotencia y reoptimización F05."""
    if not settings.what_if_apply_enabled:
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La aplicación de escenarios What-If está apagada (WHAT_IF_APPLY_ENABLED=false; ADR 0006).",
            {"feature_flag": "WHAT_IF_APPLY_ENABLED"},
        )
    if not approve:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "La aplicación de escenarios requiere aprobación humana explícita (`approve=true`).",
        )
    if not idempotency_key.strip():
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Se requiere `idempotency_key` para aplicar un escenario.",
        )

    scope = IdempotencyScope(tenant_id, actor_id, f"scenario.apply:{scenario_id}", idempotency_key)
    payload = {
        "expected_version": expected_version,
        "expected_snapshot_hash": expected_snapshot_hash,
        "dispatch_offers": dispatch_offers,
        "fallback_to_fifo": fallback_to_fifo,
    }
    with write_tx(conn):
        replay = lookup(conn, scope, payload)
        if replay is not None:
            return {**replay, "idempotent_replay": True, "mutates_state": False}

        existing_app = conn.execute(
            "SELECT * FROM scenario_applications WHERE tenant_id = ? AND scenario_id = ? AND idempotency_key = ?",
            (tenant_id, scenario_id, idempotency_key),
        ).fetchone()
        if existing_app is not None:
            if existing_app["applied_by"] != actor_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "La aplicación pertenece a otro actor")
            if (existing_app["base_snapshot_hash"] != expected_snapshot_hash
                    or existing_app["expected_version"] != expected_version):
                raise YuntaError(ErrorCode.IDEMPOTENCY_KEY_CONFLICT, "La clave ya se usó con otro snapshot")
            return {
                "application_id": str(existing_app["id"]),
                "tenant_id": tenant_id,
                "scenario_id": scenario_id,
                "idempotency_key": idempotency_key,
                "base_snapshot_hash": str(existing_app["base_snapshot_hash"]),
                "post_snapshot_hash": str(existing_app["post_snapshot_hash"]),
                "expected_version": int(existing_app["expected_version"]),
                "applied_changes": json.loads(existing_app["applied_changes_json"]),
                "reoptimized": json.loads(existing_app["reoptimized_proposals_json"]),
                "dispatched_offer_ids": json.loads(existing_app["dispatched_offer_ids_json"]),
                "idempotent_replay": True,
                "mutates_state": False,
            }

        row = conn.execute(
            "SELECT * FROM scenarios WHERE id = ? AND tenant_id = ?",
            (scenario_id, tenant_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Escenario no encontrado", {"scenario_id": scenario_id})

        built = build_snapshot(conn, clock, tenant_id)
        live_hash = snapshot_hash(built.snapshot)
        if expected_version != built.snapshot.version:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "La versión del snapshot cambió antes de aplicar el escenario.",
                {
                    "reason_code": "STALE_SNAPSHOT",
                    "expected_version": expected_version,
                    "actual_version": built.snapshot.version,
                },
            )
        if expected_snapshot_hash != live_hash or str(row["base_snapshot_hash"]) != live_hash:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "El snapshot operativo cambió desde la simulación: recalcula antes de aplicar.",
                {
                    "reason_code": "STALE_SNAPSHOT",
                    "expected_snapshot_hash": expected_snapshot_hash,
                    "scenario_base_snapshot_hash": str(row["base_snapshot_hash"]),
                    "live_snapshot_hash": live_hash,
                },
            )

        interventions_data = json.loads(row["request_json"])
        if not interventions_data:
            raise YuntaError(
                ErrorCode.VALIDATION_ERROR,
                "El escenario no contiene intervenciones aplicables.",
                {"scenario_id": scenario_id},
            )

        now_iso = iso(clock.now())
        applied_changes: list[dict[str, Any]] = []
        touched_faenas: set[str] = set()

        for item in interventions_data:
            if str(item.get("kind") or "ADD_PICKUP") != "ADD_PICKUP":
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "Tipo de intervención no soportado")
            for res_id, delta_qty in item.get("extra_capacity", []):
                qty_int = int(delta_qty)
                if qty_int <= 0:
                    raise YuntaError(ErrorCode.VALIDATION_ERROR, "La capacidad adicional debe ser positiva")
                existing_res = conn.execute(
                    "SELECT id, capacity FROM transport_resources WHERE id = ? AND tenant_id = ?",
                    (str(res_id), tenant_id),
                ).fetchone()
                if existing_res is not None:
                    new_cap = int(existing_res["capacity"]) + qty_int
                    conn.execute(
                        "UPDATE transport_resources SET capacity = ? WHERE id = ? AND tenant_id = ?",
                        (new_cap, str(res_id), tenant_id),
                    )
                else:
                    conn.execute(
                        "INSERT INTO transport_resources (id, tenant_id, mode, label, capacity) VALUES (?, ?, 'VAN', ?, ?)",
                        (str(res_id), tenant_id, f"Recurso What-If {res_id}", qty_int),
                    )
                applied_changes.append(
                    {"kind": "EXTRA_CAPACITY", "resource_id": str(res_id), "delta": qty_int}
                )

            for cand in item.get("candidates", []):
                fid = str(cand["faena_id"])
                faena_row = conn.execute(
                    "SELECT id, start_at FROM faenas WHERE id = ? AND tenant_id = ? AND status = 'PUBLISHED'",
                    (fid, tenant_id),
                ).fetchone()
                if faena_row is None:
                    raise YuntaError(
                        ErrorCode.CONFLICT,
                        "La faena de la intervención ya no está publicada.",
                        {"faena_id": fid},
                    )
                touched_faenas.add(fid)
                res_list = cand.get("resources") or []
                res_id = str(res_list[0][0]) if res_list else None
                pickup_id = f"TO-{new_id('')[:10]}"
                conn.execute(
                    "INSERT INTO transport_options (id, tenant_id, faena_id, mode, pickup_zone, "
                    "departure_at, seats, resource_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        pickup_id,
                        tenant_id,
                        fid,
                        "VAN",
                        f"Ruta What-If {cand.get('id', cand.get('worker_id', 'extra'))}",
                        str(cand.get("start_at") or faena_row["start_at"]),
                        max(1, int(cand.get("seats", 1))),
                        res_id,
                    ),
                )
                applied_changes.append(
                    {
                        "kind": "ADD_PICKUP",
                        "faena_id": fid,
                        "transport_option_id": pickup_id,
                        "resource_id": res_id,
                    }
                )

        for fid in sorted(touched_faenas):
            conn.execute(
                "UPDATE faenas SET version = version + 1, updated_at = ? WHERE id = ? AND tenant_id = ?",
                (now_iso, fid, tenant_id),
            )

        reoptimized = propose_for_tenant(conn, clock, tenant_id)
        dispatched_offer_ids: list[str] = []
        if dispatch_offers:
            dispatch_res = dispatch_approved_proposal(
                conn,
                clock,
                tenant_id=tenant_id,
                settings=settings,
                actor_id=actor_id,
                expected_snapshot_hash=reoptimized["snapshot_hash"],
                approve=True,
                fallback_to_fifo=fallback_to_fifo,
                idempotency_key=f"whatif:{scenario_id}:{idempotency_key}",
            )
            dispatched_offer_ids = [
                str(item["assignment_id"]) for item in dispatch_res.get("dispatched", ())
            ]

        app_id = new_id("SCNAPP-")
        conn.execute(
            "INSERT INTO scenario_applications (id, tenant_id, scenario_id, idempotency_key, "
            "base_snapshot_hash, post_snapshot_hash, expected_version, applied_changes_json, "
            "reoptimized_proposals_json, dispatched_offer_ids_json, applied_by, applied_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                app_id,
                tenant_id,
                scenario_id,
                idempotency_key,
                live_hash,
                reoptimized["snapshot_hash"],
                expected_version,
                json.dumps(applied_changes, ensure_ascii=False),
                json.dumps(reoptimized.get("proposals", ()), ensure_ascii=False),
                json.dumps(dispatched_offer_ids, ensure_ascii=False),
                actor_id,
                now_iso,
            ),
        )

        result = {
            "application_id": app_id,
            "tenant_id": tenant_id,
            "scenario_id": scenario_id,
            "idempotency_key": idempotency_key,
            "base_snapshot_hash": live_hash,
            "post_snapshot_hash": reoptimized["snapshot_hash"],
            "expected_version": expected_version,
            "applied_changes": applied_changes,
            "reoptimized": reoptimized,
            "dispatched_offer_ids": dispatched_offer_ids,
            "idempotent_replay": False,
            "mutates_state": True,
            "note": "Intervención aplicada sin modificar cupos confirmados ni ejecutar cobros automáticos.",
        }
        store(conn, scope, payload, result)
        return result
