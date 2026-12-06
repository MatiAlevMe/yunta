"""Políticas comparables F15 (`15_Simulacion_Impacto.md`) usando el solver real `yunta_opt`."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

_OPT_ROOT = Path(__file__).resolve().parents[1]
if str(_OPT_ROOT) not in sys.path:
    sys.path.insert(0, str(_OPT_ROOT))

from yunta_opt.contracts import Candidate, Resource, Shift, Snapshot, Window, Worker  # noqa: E402
from yunta_opt.options import prepare  # noqa: E402
from yunta_opt.solver import solve, validate_plan  # noqa: E402

from .world import SimWorker, SyntheticWorld  # noqa: E402


@dataclass(frozen=True)
class PolicyConfig:
    id: str
    label: str
    is_baseline: bool
    use_global_solver: bool
    use_smart_recovery: bool
    use_smart_enrichment: bool
    use_transport_expansion: bool
    outreach_delay_min: float
    recovery_delay_min: float
    manual_mode: bool
    waitlist_enabled: bool
    parallel_wave_size: int
    extra_bus_seats: int = 0
    extra_pickup_cost_clp: int = 0


POLICIES: dict[str, PolicyConfig] = {
    "B0_manual": PolicyConfig(
        id="B0_manual",
        label="B0: Coordinación manual tradicional",
        is_baseline=True,
        use_global_solver=False,
        use_smart_recovery=False,
        use_smart_enrichment=False,
        use_transport_expansion=False,
        outreach_delay_min=35.0,
        recovery_delay_min=40.0,
        manual_mode=True,
        waitlist_enabled=False,
        parallel_wave_size=2,
    ),
    "B1_digital": PolicyConfig(
        id="B1_digital",
        label="B1: Digital FIFO + recuperación simple",
        is_baseline=True,
        use_global_solver=False,
        use_smart_recovery=True,
        use_smart_enrichment=False,
        use_transport_expansion=False,
        outreach_delay_min=4.0,
        recovery_delay_min=4.0,
        manual_mode=False,
        waitlist_enabled=True,
        parallel_wave_size=2,
    ),
    "B2_yunta": PolicyConfig(
        id="B2_yunta",
        label="B2: Yunta (F05 solver global + F07 recuperación)",
        is_baseline=True,
        use_global_solver=True,
        use_smart_recovery=True,
        use_smart_enrichment=True,
        use_transport_expansion=False,
        outreach_delay_min=4.0,
        recovery_delay_min=4.0,
        manual_mode=False,
        waitlist_enabled=True,
        parallel_wave_size=2,
    ),
    "B2_no_recovery": PolicyConfig(
        id="B2_no_recovery",
        label="Ablación: Yunta sin recuperación dinámica",
        is_baseline=False,
        use_global_solver=True,
        use_smart_recovery=False,
        use_smart_enrichment=True,
        use_transport_expansion=False,
        outreach_delay_min=4.0,
        recovery_delay_min=4.0,
        manual_mode=False,
        waitlist_enabled=False,
        parallel_wave_size=2,
    ),
    "B2_no_global": PolicyConfig(
        id="B2_no_global",
        label="Ablación: Yunta sin optimización global F05",
        is_baseline=False,
        use_global_solver=False,
        use_smart_recovery=True,
        use_smart_enrichment=True,
        use_transport_expansion=False,
        outreach_delay_min=4.0,
        recovery_delay_min=4.0,
        manual_mode=False,
        waitlist_enabled=True,
        parallel_wave_size=2,
    ),
    "B2_transport": PolicyConfig(
        id="B2_transport",
        label="B2 + expansión de transporte autorizada (recurso separado)",
        is_baseline=False,
        use_global_solver=True,
        use_smart_recovery=True,
        use_smart_enrichment=True,
        use_transport_expansion=True,
        outreach_delay_min=4.0,
        recovery_delay_min=4.0,
        manual_mode=False,
        waitlist_enabled=True,
        parallel_wave_size=2,
        extra_bus_seats=6,
        extra_pickup_cost_clp=18000,
    ),
}

BASELINE_POLICIES: tuple[str, ...] = ("B0_manual", "B1_digital", "B2_yunta")
ABLATION_POLICIES: tuple[str, ...] = ("B2_no_recovery", "B2_no_global", "B2_transport")
ALL_POLICIES: tuple[str, ...] = BASELINE_POLICIES + ABLATION_POLICIES

_QUEUE_CACHE: dict[tuple[Any, ...], dict[str, tuple[SimWorker, ...]]] = {}


def plan_initial_queues(
    world: SyntheticWorld,
    policy: PolicyConfig,
    *,
    enriched_workers: set[str],
    pickup_unlocked: bool,
    effective_bus_capacity: int,
) -> dict[str, list[SimWorker]]:
    """Calcula colas iniciales usando el solver real ``yunta_opt`` cuando ``use_global_solver=True``."""

    def is_eligible(w: SimWorker, shift_skill: str) -> bool:
        skills = w.true_skills if (w.id in enriched_workers and policy.use_smart_enrichment) else w.observed_skills
        if shift_skill not in skills:
            return False
        if w.needs_pickup and not pickup_unlocked:
            return False
        return True

    if not policy.use_global_solver:
        return {
            s.id: [w for w in world.workers if is_eligible(w, s.required_skill)]
            for s in world.shifts
        }

    cache_key = (
        world.world_hash,
        policy.use_global_solver,
        policy.use_smart_enrichment,
        tuple(sorted(enriched_workers)) if policy.use_smart_enrichment else (),
        pickup_unlocked,
        effective_bus_capacity,
    )
    cached = _QUEUE_CACHE.get(cache_key)
    if cached is not None:
        return {sid: list(items) for sid, items in cached.items()}

    # Construye Snapshot real de `yunta_opt` y ejecuta `prepare -> solve -> validate_plan`
    max_end = max((s.end_min for s in world.shifts), default=1000.0)
    horizon = Window(world.base_dt, world.base_dt + timedelta(minutes=max_end + 120.0))

    opt_workers = tuple(
        Worker(
            id=w.id,
            availability=(horizon,),
            skills=(
                tuple(sorted(set(w.true_skills)))
                if (w.id in enriched_workers and policy.use_smart_enrichment)
                else tuple(sorted(set(w.observed_skills)))
            ),
            allows_contact=True,
            wait_minutes=0,
        )
        for w in world.workers
    )
    opt_shifts = tuple(
        Shift(
            id=s.id,
            window=Window(
                world.base_dt + timedelta(minutes=s.start_min),
                world.base_dt + timedelta(minutes=s.end_min),
            ),
            capacity=s.capacity,
            cutoff=world.base_dt + timedelta(minutes=s.cutoff_min),
            skills=(s.required_skill,),
            published=True,
        )
        for s in world.shifts
    )
    opt_resources = (Resource(id="BUS1", capacity=max(0, effective_bus_capacity)),)

    candidates: list[Candidate] = []
    meta: dict[str, tuple[str, SimWorker]] = {}
    for s in world.shifts:
        swin = Window(
            world.base_dt + timedelta(minutes=s.start_min),
            world.base_dt + timedelta(minutes=s.end_min),
        )
        for w in world.workers:
            if not is_eligible(w, s.required_skill):
                continue
            cid = f"C-{w.id}-{s.id}"
            candidates.append(
                Candidate(
                    id=cid,
                    worker_id=w.id,
                    shift_id=s.id,
                    occupancy=swin,
                    resources=(("BUS1", 1),),
                    preference=w.preference,
                    travel_minutes=w.travel_minutes,
                    continuity=False,
                    terms_allowed=True,
                )
            )
            meta[cid] = (s.id, w)

    snap = Snapshot(
        tenant_id="SIM",
        version=1,
        as_of=world.base_dt,
        horizon=horizon,
        workers=opt_workers,
        shifts=opt_shifts,
        resources=opt_resources,
        candidates=tuple(candidates),
        commitments=(),
    )
    problem = prepare(snap)
    plan = solve(problem, timeout_seconds=1.5)
    validate_plan(plan, problem)

    queues: dict[str, list[SimWorker]] = {s.id: [] for s in world.shifts}
    selected_workers: dict[str, set[str]] = {s.id: set() for s in world.shifts}
    for oid in plan.option_ids:
        sid, w = meta[oid]
        queues[sid].append(w)
        selected_workers[sid].add(w.id)

    # Anexa respaldo compatible detrás de las opciones recomendadas por el solver global
    for s in world.shifts:
        for w in world.workers:
            if w.id not in selected_workers[s.id] and is_eligible(w, s.required_skill):
                queues[s.id].append(w)
    if len(_QUEUE_CACHE) > 2048:
        _QUEUE_CACHE.clear()
    _QUEUE_CACHE[cache_key] = {sid: tuple(items) for sid, items in queues.items()}
    return queues
