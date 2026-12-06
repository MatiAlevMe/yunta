"""Adaptador de What-If Prescriptivo (F08) y Económico (F14) en modo solo lectura."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import write_tx
from yunta.engines import ensure_optimization_on_path
from yunta.engines.snapshot_builder import build_snapshot
from yunta.services.common import new_id

ensure_optimization_on_path()

from yunta_opt.contracts import Candidate, Window  # noqa: E402
from yunta_what_if import (  # noqa: E402
    EconomicInput,
    Intervention,
    ScenarioRequest,
    diagnose,
    economics_port,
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
    output["tenant_id"] = tenant_id
    output["provenance"] = assumptions_source.lower()
    output["mutates_state"] = False
    return output
