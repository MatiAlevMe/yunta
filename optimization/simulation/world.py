"""Generación determinista de mundos sintéticos y draws CRN independientes para F15."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


def load_config(path: Path | None = None) -> dict[str, Any]:
    target = path or _CONFIG_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def config_hash(config: dict[str, Any]) -> str:
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ScenarioSpec:
    id: str
    split: str
    label: str
    description: str
    n_workers: int
    n_shifts: int
    slots_per_shift: int
    bus_capacity: int
    unknown_data_prob: float
    transport_constrained_prob: float
    cancel_prob: float
    delivery_prob: float
    response_prob: float
    finish_given_arrive_prob: float
    ack_prob: float
    cutoff_hours: float
    contribution_clp: int


def _load_scenarios() -> tuple[ScenarioSpec, ...]:
    cfg = load_config()
    return tuple(ScenarioSpec(**item) for item in cfg["scenarios"])


SCENARIOS: tuple[ScenarioSpec, ...] = _load_scenarios()
SCENARIO_MAP: dict[str, ScenarioSpec] = {s.id: s for s in SCENARIOS}


@dataclass(frozen=True)
class SimWorker:
    id: str
    true_skills: tuple[str, ...]
    observed_skills: tuple[str, ...]
    has_base_transport: bool
    needs_pickup: bool
    travel_minutes: int
    preference: int
    response_prob: float
    cancel_prob: float
    delivery_prob: float
    finish_prob: float
    ack_prob: float


@dataclass(frozen=True)
class SimShift:
    id: str
    required_skill: str
    capacity: int
    overlap_group: int
    start_min: float
    end_min: float
    cutoff_min: float


@dataclass(frozen=True)
class SyntheticWorld:
    scenario: ScenarioSpec
    replicate_id: int
    base_seed: int
    base_dt: datetime
    workers: tuple[SimWorker, ...]
    shifts: tuple[SimShift, ...]
    bus_capacity: int
    world_hash: str


def draw_u01(base_seed: int, scenario_id: str, replicate_id: int, *parts: object) -> float:
    """Draw uniforme [0, 1) determinista independiente del orden de invocación."""
    key = ":".join([str(base_seed), scenario_id, str(replicate_id), *(str(p) for p in parts)])
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    val = int.from_bytes(digest[:8], "big")
    return val / float(1 << 64)


def draw_exp_min(base_seed: int, scenario_id: str, replicate_id: int, mean_min: float, *parts: object) -> float:
    u = max(1e-6, min(0.999999, draw_u01(base_seed, scenario_id, replicate_id, *parts)))
    return -mean_min * math.log(1.0 - u)


def derive_seed(base_seed: int, scenario_id: str, replicate_id: int, salt: str = "world") -> int:
    digest = hashlib.sha256(f"{base_seed}:{scenario_id}:{replicate_id}:{salt}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def generate_world(scenario: ScenarioSpec, replicate_id: int, base_seed: int) -> SyntheticWorld:
    """Genera un mundo exógeno idéntico para todas las políticas bajo CRN por clave."""
    base_dt = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
    cutoff_min = scenario.cutoff_hours * 60.0
    start_min = cutoff_min + 60.0
    end_min = start_min + 480.0

    # Caso oráculo adversarial exacto F05: 2 faenas simultáneas, W1..W2 versátiles (PODA+COSECHA), W3..W4 solo PODA.
    # FIFO greedy en Shift 1 (PODA) consume W1 y W2 primero, dejando Shift 2 (COSECHA) con 0 candidatos -> 2/4.
    # F05 global asigna W3,W4 -> PODA y W1,W2 -> COSECHA -> 4/4 efectivas.
    if scenario.id == "adversarial_2x4":
        shifts = (
            SimShift("F-01", "poda", 2, 0, start_min, end_min, cutoff_min),
            SimShift("F-02", "cosecha", 2, 0, start_min, end_min, cutoff_min),
        )
        workers = (
            SimWorker("W-001", ("poda", "cosecha"), ("poda", "cosecha"), True, False, 20, 1, 1.0, 0.0, 1.0, 1.0, 1.0),
            SimWorker("W-002", ("poda", "cosecha"), ("poda", "cosecha"), True, False, 20, 1, 1.0, 0.0, 1.0, 1.0, 1.0),
            SimWorker("W-003", ("poda",), ("poda",), True, False, 20, 1, 1.0, 0.0, 1.0, 1.0, 1.0),
            SimWorker("W-004", ("poda",), ("poda",), True, False, 20, 1, 1.0, 0.0, 1.0, 1.0, 1.0),
        )
        canonical = json.dumps({"scenario": scenario.id, "seed": base_seed, "rep": replicate_id}, sort_keys=True)
        return SyntheticWorld(
            scenario=scenario,
            replicate_id=replicate_id,
            base_seed=base_seed,
            base_dt=base_dt,
            workers=workers,
            shifts=shifts,
            bus_capacity=scenario.bus_capacity,
            world_hash=hashlib.sha256(canonical.encode()).hexdigest(),
        )

    skill_pool = ("poda", "cosecha", "riego", "packing")
    shifts_list: list[SimShift] = []
    for idx in range(scenario.n_shifts):
        overlap_group = idx % 2
        if scenario.id == "localized_shortage":
            # Fuerza escasez en habilidades específicas y superposición horaria
            req_skill = "cosecha" if idx % 2 == 1 else "poda"
            overlap_group = 0 if idx < max(2, scenario.n_shifts // 2 + 1) else 1
        elif scenario.id == "demo_2x10":
            req_skill = ("poda", "cosecha")[idx % 2]
            overlap_group = 0
        else:
            req_skill = skill_pool[idx % len(skill_pool)]
        shifts_list.append(
            SimShift(
                id=f"F-{idx + 1:02d}",
                required_skill=req_skill,
                capacity=scenario.slots_per_shift,
                overlap_group=overlap_group,
                start_min=start_min + overlap_group * 540.0,
                end_min=end_min + overlap_group * 540.0,
                cutoff_min=cutoff_min + overlap_group * 540.0,
            )
        )

    workers_list: list[SimWorker] = []
    for idx in range(scenario.n_workers):
        wid = f"W-{idx + 1:03d}"
        if scenario.id == "localized_shortage":
            # Primeros 35% dominan ambas poda+cosecha; resto principalmente poda -> contienda resuelta por F05
            if idx < max(2, scenario.n_workers // 3):
                true_skills: tuple[str, ...] = ("poda", "cosecha")
            else:
                true_skills = ("poda",)
        elif scenario.id == "demo_2x10":
            if idx < 3:
                true_skills = ("poda", "cosecha")
            elif idx < 7:
                true_skills = ("poda",)
            else:
                true_skills = ("cosecha",)
        else:
            primary = skill_pool[idx % len(skill_pool)]
            secondary = skill_pool[(idx + 1) % len(skill_pool)]
            has_second = draw_u01(base_seed, scenario.id, replicate_id, wid, "skill2") < 0.48
            true_skills = tuple(sorted({primary, secondary})) if has_second else (primary,)

        data_unknown = draw_u01(base_seed, scenario.id, replicate_id, wid, "unknown") < scenario.unknown_data_prob
        observed_skills = () if data_unknown else true_skills

        needs_pickup = draw_u01(base_seed, scenario.id, replicate_id, wid, "pickup") < scenario.transport_constrained_prob
        if scenario.response_prob >= 1.0:
            resp_p = 1.0
        elif scenario.response_prob <= 0.0:
            resp_p = 0.0
        else:
            resp_p = max(0.25, min(0.98, scenario.response_prob + (draw_u01(base_seed, scenario.id, replicate_id, wid, "rp") - 0.5) * 0.14))
        canc_p = max(0.0, min(0.60, scenario.cancel_prob + (draw_u01(base_seed, scenario.id, replicate_id, wid, "cp") - 0.5) * 0.08))

        workers_list.append(
            SimWorker(
                id=wid,
                true_skills=true_skills,
                observed_skills=observed_skills,
                has_base_transport=not needs_pickup,
                needs_pickup=needs_pickup,
                travel_minutes=20 + int(draw_u01(base_seed, scenario.id, replicate_id, wid, "trv") * 25),
                preference=1 if not needs_pickup else 0,
                response_prob=resp_p,
                cancel_prob=canc_p if scenario.cancel_prob > 0.0 else 0.0,
                delivery_prob=scenario.delivery_prob,
                finish_prob=scenario.finish_given_arrive_prob,
                ack_prob=scenario.ack_prob,
            )
        )

    canonical_payload = {
        "scenario": scenario.id,
        "seed": base_seed,
        "rep": replicate_id,
        "workers": [(w.id, w.true_skills, w.observed_skills, w.needs_pickup) for w in workers_list],
        "shifts": [(s.id, s.required_skill, s.capacity, s.overlap_group) for s in shifts_list],
    }
    whash = hashlib.sha256(json.dumps(canonical_payload, sort_keys=True).encode("utf-8")).hexdigest()
    return SyntheticWorld(
        scenario=scenario,
        replicate_id=replicate_id,
        base_seed=base_seed,
        base_dt=base_dt,
        workers=tuple(workers_list),
        shifts=tuple(shifts_list),
        bus_capacity=scenario.bus_capacity,
        world_hash=whash,
    )
