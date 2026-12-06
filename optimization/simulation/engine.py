"""Simulador discreto dirigido por eventos (F15) con CRN estrictos e invariantes duros."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Any

from .policies import PolicyConfig, plan_initial_queues
from .world import SimShift, SimWorker, SyntheticWorld, draw_exp_min, draw_u01

_ADMIN_MIN_MANUAL = 6.5
_ADMIN_MIN_DIGITAL = 1.2


@dataclass(frozen=True)
class SimulationRunResult:
    scenario_id: str
    split: str
    policy_id: str
    replicate_id: int
    world_hash: str
    required_jornadas: int
    effective_jornadas: int
    coverage_rate: float | None
    offers_sent: int
    offers_delivered: int
    offers_accepted: int
    cancellations: int
    recoveries_triggered: int
    recoveries_succeeded: int
    arrived_jornadas: int
    unproductive_trips: int
    acked_confirmations: int
    admin_minutes: float
    extra_cost_clp: int
    gross_value_clp: int
    net_contribution_clp: int
    invariant_violations: int
    time_to_fill_min: float | None
    sample_events: tuple[dict[str, Any], ...]


def _check_bus_ok(
    bus_used_by_overlap: dict[int, int],
    overlap_group: int,
    effective_bus_capacity: int,
) -> bool:
    return bus_used_by_overlap.get(overlap_group, 0) < effective_bus_capacity


def simulate_run(
    world: SyntheticWorld,
    policy: PolicyConfig,
    *,
    collect_events: bool = False,
) -> SimulationRunResult:
    """Ejecuta una réplica de simulación discreta para `(world, policy)`."""
    scenario = world.scenario
    sid_map: dict[str, SimShift] = {s.id: s for s in world.shifts}
    wid_map: dict[str, SimWorker] = {w.id: w for w in world.workers}

    # Estado operacional por turno y recurso
    confirmed_by_shift: dict[str, set[str]] = {s.id: set() for s in world.shifts}
    pending_by_shift: dict[str, dict[str, str]] = {s.id: {} for s in world.shifts}  # wid -> offer_id
    worker_busy_overlap: dict[tuple[str, int], str] = {}  # (wid, overlap_group) -> shift_id
    bus_used_by_overlap: dict[int, int] = {}
    tried_by_shift: dict[str, set[str]] = {s.id: set() for s in world.shifts}
    offer_state: dict[str, dict[str, Any]] = {}

    effective_bus_capacity = world.bus_capacity + (
        policy.extra_bus_seats if policy.use_transport_expansion else 0
    )
    pickup_unlocked = policy.use_transport_expansion

    enriched_workers: set[str] = set()
    admin_minutes = 0.0
    if policy.use_smart_enrichment:
        for w in world.workers:
            if not w.observed_skills and w.true_skills:
                if draw_u01(world.base_seed, scenario.id, world.replicate_id, "enrich", w.id) < 0.88:
                    enriched_workers.add(w.id)
                    admin_minutes += 0.8

    queues: dict[str, list[SimWorker]] = {s.id: [] for s in world.shifts}

    offers_sent = 0
    offers_delivered = 0
    offers_accepted = 0
    cancellations = 0
    recoveries_triggered = 0
    recoveries_succeeded = 0
    arrived_jornadas = 0
    effective_jornadas = 0
    unproductive_trips = 0
    acked_confirmations = 0
    invariant_violations = 0
    fill_times: list[float] = []
    sample_events: list[dict[str, Any]] = []
    recovery_source_shifts: set[str] = set()

    heap: list[tuple[float, int, str, dict[str, Any]]] = []
    seq = 0

    def push(t: float, etype: str, payload: dict[str, Any]) -> None:
        nonlocal seq
        seq += 1
        heapq.heappush(heap, (t, seq, etype, payload))

    def record_event(t: float, etype: str, detail: dict[str, Any]) -> None:
        if collect_events and len(sample_events) < 250:
            sample_events.append(
                {
                    "t_min": round(t, 2),
                    "scenario_id": scenario.id,
                    "policy_id": policy.id,
                    "replicate_id": world.replicate_id,
                    "event": etype,
                    **detail,
                }
            )

    def assert_invariants(phase: str) -> None:
        nonlocal invariant_violations
        # 1. Capacidad por turno
        for s in world.shifts:
            if len(confirmed_by_shift[s.id]) > s.capacity:
                invariant_violations += 1
                record_event(0.0, "INVARIANT_VIOLATION", {"phase": phase, "reason": "shift_capacity", "shift_id": s.id})
        # 2. Capacidad BUS1 por grupo de traslape
        for og, used in bus_used_by_overlap.items():
            if used > effective_bus_capacity:
                invariant_violations += 1
                record_event(0.0, "INVARIANT_VIOLATION", {"phase": phase, "reason": "bus_capacity", "overlap_group": og})
        # 3. Ningún trabajador con doble compromiso en el mismo overlap_group ni sin true_skill
        seen_overlap: dict[tuple[str, int], str] = {}
        for s in world.shifts:
            for wid in confirmed_by_shift[s.id]:
                w = wid_map[wid]
                if s.required_skill not in w.true_skills:
                    invariant_violations += 1
                key = (wid, s.overlap_group)
                if key in seen_overlap:
                    invariant_violations += 1
                seen_overlap[key] = s.id

    def worker_can_take_offer(w: SimWorker, shift: SimShift) -> bool:
        if (w.id, shift.overlap_group) in worker_busy_overlap:
            return False
        if not _check_bus_ok(bus_used_by_overlap, shift.overlap_group, effective_bus_capacity):
            return False
        skills = w.true_skills if (w.id in enriched_workers and policy.use_smart_enrichment) else w.observed_skills
        if shift.required_skill not in skills:
            return False
        if w.needs_pickup and not pickup_unlocked:
            return False
        return True

    def dispatch_wave(t: float, shift: SimShift, *, is_recovery: bool = False) -> None:
        nonlocal offers_sent, admin_minutes, recoveries_triggered
        if t >= shift.cutoff_min:
            return
        needed = shift.capacity - len(confirmed_by_shift[shift.id]) - len(pending_by_shift[shift.id])
        if needed <= 0:
            return
        if not _check_bus_ok(bus_used_by_overlap, shift.overlap_group, effective_bus_capacity):
            return

        dispatched_here = 0
        for w in queues[shift.id]:
            if dispatched_here >= needed:
                break
            if w.id in tried_by_shift[shift.id]:
                continue
            if not worker_can_take_offer(w, shift):
                continue

            tried_by_shift[shift.id].add(w.id)
            offers_sent += 1
            if is_recovery:
                recovery_source_shifts.add(shift.id)
            admin_minutes += _ADMIN_MIN_MANUAL if policy.manual_mode else _ADMIN_MIN_DIGITAL

            offer_id = f"O-{shift.id}-{w.id}-{offers_sent}"
            worker_busy_overlap[(w.id, shift.overlap_group)] = f"PENDING:{offer_id}"
            pending_by_shift[shift.id][w.id] = offer_id
            offer_state[offer_id] = {
                "shift_id": shift.id,
                "worker_id": w.id,
                "status": "PENDING",
                "is_recovery": is_recovery,
                "attempt": offers_sent,
            }
            record_event(t, "OFFER", {"offer_id": offer_id, "shift_id": shift.id, "worker_id": w.id, "is_recovery": is_recovery})
            push(t, "OFFER_SENT", {"offer_id": offer_id, "shift_id": shift.id, "worker_id": w.id})
            dispatched_here += 1

        # En modo manual, la falta de lock atómico genera citaciones informales paralelas/tardías improductivas
        if policy.manual_mode and not is_recovery:
            extra_u = draw_u01(world.base_seed, scenario.id, world.replicate_id, "manual_stale", shift.id)
            if extra_u < 0.22 and len(queues[shift.id]) > shift.capacity:
                push(shift.start_min - 5.0, "MANUAL_UNCONFIRMED_ARRIVAL", {"shift_id": shift.id})

        if is_recovery and dispatched_here > 0:
            recoveries_triggered += 1

    push(0.0, "FAENA_PUBLISHED", {})
    max_end = max((s.end_min for s in world.shifts), default=600.0)
    push(max_end + 1.0, "CLOSE", {})

    while heap:
        t, _seq, etype, payload = heapq.heappop(heap)

        if etype == "FAENA_PUBLISHED":
            queues = plan_initial_queues(
                world,
                policy,
                enriched_workers=enriched_workers,
                pickup_unlocked=pickup_unlocked,
                effective_bus_capacity=effective_bus_capacity,
            )
            record_event(t, "FAENA_PUBLISHED", {"shifts": len(world.shifts), "enriched": len(enriched_workers)})
            for s in world.shifts:
                dispatch_wave(t, s, is_recovery=False)

        elif etype == "OFFER_SENT":
            oid = payload["offer_id"]
            st = offer_state[oid]
            s = sid_map[st["shift_id"]]
            w = wid_map[st["worker_id"]]
            delay = policy.outreach_delay_min + draw_exp_min(
                world.base_seed, scenario.id, world.replicate_id, 2.0, "dlv_t", s.id, w.id, oid
            )
            ttl = 65.0 if policy.manual_mode else 45.0
            push(t + ttl, "RESERVATION_EXPIRED", {"offer_id": oid})

            delivered = draw_u01(world.base_seed, scenario.id, world.replicate_id, "dlv", s.id, w.id, st["attempt"]) < w.delivery_prob
            if delivered and (t + delay) < s.cutoff_min:
                push(t + delay, "MESSAGE_DELIVERED", {"offer_id": oid})

        elif etype == "MESSAGE_DELIVERED":
            oid = payload["offer_id"]
            st = offer_state[oid]
            if st["status"] != "PENDING":
                continue
            offers_delivered += 1
            s = sid_map[st["shift_id"]]
            w = wid_map[st["worker_id"]]
            record_event(t, "MESSAGE_DELIVERED", {"offer_id": oid, "shift_id": s.id, "worker_id": w.id})
            resp_mean = 24.0 if policy.manual_mode else 10.0
            resp_delay = draw_exp_min(world.base_seed, scenario.id, world.replicate_id, resp_mean, "rsp_t", s.id, w.id)
            push(t + resp_delay, "RESPONSE", {"offer_id": oid})

        elif etype == "RESPONSE":
            oid = payload["offer_id"]
            st = offer_state[oid]
            if st["status"] != "PENDING":
                continue
            s = sid_map[st["shift_id"]]
            w = wid_map[st["worker_id"]]
            pending_by_shift[s.id].pop(w.id, None)

            if t >= s.cutoff_min:
                st["status"] = "EXPIRED_CUTOFF"
                worker_busy_overlap.pop((w.id, s.overlap_group), None)
                continue

            accepted_draw = draw_u01(world.base_seed, scenario.id, world.replicate_id, "acc", s.id, w.id, st["attempt"]) < w.response_prob
            can_confirm = (
                accepted_draw
                and len(confirmed_by_shift[s.id]) < s.capacity
                and _check_bus_ok(bus_used_by_overlap, s.overlap_group, effective_bus_capacity)
                and s.required_skill in w.true_skills
            )

            if can_confirm:
                st["status"] = "ACCEPTED"
                offers_accepted += 1
                if st["is_recovery"]:
                    recoveries_succeeded += 1
                confirmed_by_shift[s.id].add(w.id)
                worker_busy_overlap[(w.id, s.overlap_group)] = s.id
                bus_used_by_overlap[s.overlap_group] = bus_used_by_overlap.get(s.overlap_group, 0) + 1
                if len(confirmed_by_shift[s.id]) == s.capacity:
                    fill_times.append(t)
                record_event(t, "RESPONSE", {"offer_id": oid, "decision": "ACCEPT", "shift_id": s.id, "worker_id": w.id})

                # ACK explícito previo a la salida
                ack_ok = draw_u01(world.base_seed, scenario.id, world.replicate_id, "ack", s.id, w.id) < w.ack_prob
                if ack_ok:
                    push(t + 3.0, "ACK", {"shift_id": s.id, "worker_id": w.id})

                # Cancelación exógena bajo CRN
                cancels = draw_u01(world.base_seed, scenario.id, world.replicate_id, "canc", s.id, w.id) < w.cancel_prob
                if cancels:
                    span = max(5.0, (s.cutoff_min - 8.0) - t)
                    frac = draw_u01(world.base_seed, scenario.id, world.replicate_id, "canc_t", s.id, w.id)
                    # 88% pre-cutoff (recuperables), 12% sobre la hora post-cutoff
                    if frac < 0.88 and t < s.cutoff_min - 10.0:
                        cancel_t = min(s.cutoff_min - 6.0, t + 8.0 + frac * (span * 0.8))
                    else:
                        cancel_t = s.cutoff_min + 15.0
                    push(cancel_t, "CANCEL", {"shift_id": s.id, "worker_id": w.id})
                else:
                    push(max(t + 1.0, s.start_min - w.travel_minutes), "DEPART", {"shift_id": s.id, "worker_id": w.id})
            else:
                st["status"] = "DECLINED"
                worker_busy_overlap.pop((w.id, s.overlap_group), None)
                record_event(t, "RESPONSE", {"offer_id": oid, "decision": "DECLINE", "shift_id": s.id, "worker_id": w.id})
                if policy.waitlist_enabled and (t + policy.recovery_delay_min) < s.cutoff_min:
                    push(t + policy.recovery_delay_min, "RECOVER", {"shift_id": s.id})

        elif etype == "RESERVATION_EXPIRED":
            oid = payload["offer_id"]
            st = offer_state[oid]
            if st["status"] != "PENDING":
                continue
            s = sid_map[st["shift_id"]]
            w = wid_map[st["worker_id"]]
            st["status"] = "EXPIRED"
            pending_by_shift[s.id].pop(w.id, None)
            worker_busy_overlap.pop((w.id, s.overlap_group), None)
            record_event(t, "RESERVATION_EXPIRED", {"offer_id": oid, "shift_id": s.id, "worker_id": w.id})
            if policy.waitlist_enabled and (t + policy.recovery_delay_min) < s.cutoff_min:
                push(t + policy.recovery_delay_min, "RECOVER", {"shift_id": s.id})

        elif etype == "ACK":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            if wid in confirmed_by_shift[sid]:
                acked_confirmations += 1
                record_event(t, "ACK", {"shift_id": sid, "worker_id": wid})

        elif etype == "CANCEL":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            s = sid_map[sid]
            if wid not in confirmed_by_shift[sid]:
                continue
            cancellations += 1
            confirmed_by_shift[sid].remove(wid)
            worker_busy_overlap.pop((wid, s.overlap_group), None)
            bus_used_by_overlap[s.overlap_group] = max(0, bus_used_by_overlap.get(s.overlap_group, 0) - 1)
            admin_minutes += _ADMIN_MIN_MANUAL if policy.manual_mode else _ADMIN_MIN_DIGITAL
            record_event(t, "CANCEL", {"shift_id": sid, "worker_id": wid, "pre_cutoff": t < s.cutoff_min})
            if policy.use_smart_recovery and (t + policy.recovery_delay_min) < s.cutoff_min:
                push(t + policy.recovery_delay_min, "RECOVER", {"shift_id": sid})

        elif etype == "RECOVER":
            sid = payload["shift_id"]
            s = sid_map[sid]
            dispatch_wave(t, s, is_recovery=True)

        elif etype == "MANUAL_UNCONFIRMED_ARRIVAL":
            unproductive_trips += 1
            record_event(t, "MANUAL_UNCONFIRMED_ARRIVAL", {"shift_id": payload["shift_id"]})

        elif etype == "DEPART":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            s = sid_map[sid]
            if wid not in confirmed_by_shift[sid]:
                unproductive_trips += 1
                continue
            record_event(t, "DEPART", {"shift_id": sid, "worker_id": wid})
            push(s.start_min, "ARRIVE", {"shift_id": sid, "worker_id": wid})

        elif etype == "ARRIVE":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            s = sid_map[sid]
            w = wid_map[wid]
            if wid not in confirmed_by_shift[sid] or s.required_skill not in w.true_skills:
                unproductive_trips += 1
                continue
            arrived_jornadas += 1
            record_event(t, "ARRIVE", {"shift_id": sid, "worker_id": wid})
            push(s.start_min + 1.0, "START", {"shift_id": sid, "worker_id": wid})

        elif etype == "START":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            s = sid_map[sid]
            w = wid_map[wid]
            record_event(t, "START", {"shift_id": sid, "worker_id": wid})
            completes = draw_u01(world.base_seed, scenario.id, world.replicate_id, "fin", sid, wid) < w.finish_prob
            if completes:
                push(s.end_min, "FINISH", {"shift_id": sid, "worker_id": wid})
            else:
                unproductive_trips += 1

        elif etype == "FINISH":
            sid = payload["shift_id"]
            wid = payload["worker_id"]
            effective_jornadas += 1
            record_event(t, "FINISH", {"shift_id": sid, "worker_id": wid})

        elif etype == "CLOSE":
            assert_invariants("CLOSE")
            record_event(t, "CLOSE", {"effective_jornadas": effective_jornadas})

    assert_invariants("POST_RUN")
    req_jornadas = sum(s.capacity for s in world.shifts)
    coverage_rate: float | None = (
        round(effective_jornadas / req_jornadas, 6) if req_jornadas > 0 else None
    )
    extra_cost = policy.extra_pickup_cost_clp if policy.use_transport_expansion else 0
    gross_value = effective_jornadas * scenario.contribution_clp
    net_value = gross_value - extra_cost
    ttf = round(sum(fill_times) / len(fill_times), 2) if fill_times else None

    return SimulationRunResult(
        scenario_id=scenario.id,
        split=scenario.split,
        policy_id=policy.id,
        replicate_id=world.replicate_id,
        world_hash=world.world_hash,
        required_jornadas=req_jornadas,
        effective_jornadas=effective_jornadas,
        coverage_rate=coverage_rate,
        offers_sent=offers_sent,
        offers_delivered=offers_delivered,
        offers_accepted=offers_accepted,
        cancellations=cancellations,
        recoveries_triggered=recoveries_triggered,
        recoveries_succeeded=recoveries_succeeded,
        arrived_jornadas=arrived_jornadas,
        unproductive_trips=unproductive_trips,
        acked_confirmations=acked_confirmations,
        admin_minutes=round(admin_minutes, 2),
        extra_cost_clp=extra_cost,
        gross_value_clp=gross_value,
        net_contribution_clp=net_value,
        invariant_violations=invariant_violations,
        time_to_fill_min=ttf,
        sample_events=tuple(sample_events),
    )


def run_suite(
    *,
    replicates: int = 100,
    base_seed: int = 20261206,
    scenario_filter: list[str] | tuple[str, ...] | None = None,
    policy_filter: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Ejecuta todos los escenarios y políticas bajo CRN compartiendo `world_hash` por réplica."""
    from datetime import datetime, timezone

    from .policies import ALL_POLICIES, POLICIES
    from .world import SCENARIOS, config_hash, generate_world, load_config

    cfg = load_config()
    selected_scenarios = [
        s for s in SCENARIOS if not scenario_filter or s.id in scenario_filter
    ]
    selected_policies = [
        pid for pid in ALL_POLICIES if not policy_filter or pid in policy_filter
    ]

    runs: list[SimulationRunResult] = []
    sample_events: list[dict[str, Any]] = []
    scenario_rep_counts: dict[str, int] = {}

    for scen in selected_scenarios:
        n_reps = 1 if scen.split == "oracle" else max(1, int(replicates))
        scenario_rep_counts[scen.id] = n_reps
        for rep_id in range(n_reps):
            world = generate_world(scen, rep_id, base_seed)
            for pid in selected_policies:
                collect = rep_id == 0 and scen.id in ("demo_2x10", "adversarial_2x4", "localized_shortage")
                res = simulate_run(world, POLICIES[pid], collect_events=collect)
                runs.append(res)
                if res.sample_events:
                    sample_events.extend(res.sample_events)

    manifest = {
        "schema_version": cfg.get("schema_version", 2),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_seed": base_seed,
        "replicates_stochastic": max(1, int(replicates)),
        "bootstrap_resamples": int(cfg.get("bootstrap_resamples", 2000)),
        "config_hash": config_hash(cfg),
        "scenarios": [s.id for s in selected_scenarios],
        "policies": selected_policies,
        "scenario_replicates": scenario_rep_counts,
        "total_runs": len(runs),
        "primary_kpi": "coverage_rate = effective_jornadas(FINISH) / required_jornadas",
    }
    return {
        "manifest": manifest,
        "runs": runs,
        "sample_events": sample_events,
    }
