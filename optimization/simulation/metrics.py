"""Métricas agregadas F15, splits tuning/holdout y bootstrap pareado (CI 95%)."""

from __future__ import annotations

import math
import random
import statistics
from typing import Any

from .engine import SimulationRunResult


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _safe_mean(vals: list[float]) -> float | None:
    return round(sum(vals) / len(vals), 6) if vals else None


def _safe_stdev(vals: list[float]) -> float | None:
    if len(vals) < 2:
        return 0.0 if len(vals) == 1 else None
    return round(statistics.stdev(vals), 6)


def paired_bootstrap_ci(
    vals_a: list[float],
    vals_b: list[float],
    *,
    resamples: int = 2000,
    seed: int = 20261206,
) -> dict[str, Any]:
    """Calcula bootstrap pareado (a - b) con IC 95%, media, mediana y DE."""
    n = min(len(vals_a), len(vals_b))
    if n == 0:
        return {
            "n": 0,
            "mean_diff": None,
            "median_diff": None,
            "sd": None,
            "ci95_low": None,
            "ci95_high": None,
            "pp_diff": None,
            "rel_pct": None,
            "inconclusive": True,
        }
    diffs = [vals_a[i] - vals_b[i] for i in range(n)]
    mean_d = sum(diffs) / n
    median_d = statistics.median(diffs)
    sd_d = statistics.stdev(diffs) if n > 1 else 0.0
    mean_b = sum(vals_b[:n]) / n

    rng = random.Random(seed)
    boot_means: list[float] = []
    for _ in range(max(50, resamples)):
        sample_sum = 0.0
        for _j in range(n):
            sample_sum += diffs[rng.randrange(n)]
        boot_means.append(sample_sum / n)
    boot_means.sort()
    ci_lo = _quantile(boot_means, 0.025)
    ci_hi = _quantile(boot_means, 0.975)

    rel_pct = ((mean_d / mean_b) * 100.0) if abs(mean_b) > 1e-12 else None
    return {
        "n": n,
        "mean_diff": round(mean_d, 6),
        "median_diff": round(median_d, 6),
        "sd": round(sd_d, 6),
        "ci95_low": round(ci_lo, 6),
        "ci95_high": round(ci_hi, 6),
        "pp_diff": round(mean_d * 100.0, 2),
        "rel_pct": round(rel_pct, 2) if rel_pct is not None else None,
        "inconclusive": (ci_lo <= 0.0 <= ci_hi),
    }


def summarize_runs(runs: list[SimulationRunResult]) -> dict[str, Any]:
    """Agrega una colección de corridas de una misma política o grupo."""
    valid_cov = [r.coverage_rate for r in runs if r.coverage_rate is not None]
    eff_list = [float(r.effective_jornadas) for r in runs]
    req_list = [float(r.required_jornadas) for r in runs]
    unprod_list = [float(r.unproductive_trips) for r in runs]
    admin_list = [float(r.admin_minutes) for r in runs]
    net_list = [float(r.net_contribution_clp) for r in runs]
    gross_list = [float(r.gross_value_clp) for r in runs]
    ttf_list = [float(r.time_to_fill_min) for r in runs if r.time_to_fill_min is not None]

    total_req = sum(r.required_jornadas for r in runs)
    total_eff = sum(r.effective_jornadas for r in runs)
    total_canc = sum(r.cancellations for r in runs)
    total_rec_ok = sum(r.recoveries_succeeded for r in runs)
    total_acc = sum(r.offers_accepted for r in runs)
    total_ack = sum(r.acked_confirmations for r in runs)

    return {
        "n": len(runs),
        "required_jornadas_total": total_req,
        "effective_jornadas_total": total_eff,
        "coverage_rate": _safe_mean(valid_cov),
        "coverage_pct": round(_safe_mean(valid_cov) * 100.0, 2) if valid_cov else None,
        "coverage_median": round(statistics.median(valid_cov), 6) if valid_cov else None,
        "coverage_sd": _safe_stdev(valid_cov),
        "effective_jornadas_mean": _safe_mean(eff_list),
        "required_jornadas_mean": _safe_mean(req_list),
        "unproductive_trips_mean": _safe_mean(unprod_list),
        "unproductive_trips_total": int(sum(unprod_list)),
        "admin_minutes_mean": _safe_mean(admin_list),
        "gross_value_clp_mean": _safe_mean(gross_list),
        "net_contribution_clp_mean": _safe_mean(net_list),
        "extra_cost_clp_total": sum(r.extra_cost_clp for r in runs),
        "recovery_rate_pct": round((total_rec_ok / total_canc) * 100.0, 2) if total_canc > 0 else None,
        "ack_rate_pct": round((total_ack / total_acc) * 100.0, 2) if total_acc > 0 else None,
        "time_to_fill_min_mean": _safe_mean(ttf_list),
        "invariant_violations": sum(r.invariant_violations for r in runs),
    }


def compute_all_metrics(
    runs: list[SimulationRunResult],
    *,
    bootstrap_resamples: int = 2000,
    seed: int = 20261206,
) -> dict[str, Any]:
    """Construye métricas por política, por escenario, por split y comparaciones pareadas."""
    by_policy: dict[str, list[SimulationRunResult]] = {}
    by_scen_policy: dict[tuple[str, str], list[SimulationRunResult]] = {}
    by_split_policy: dict[tuple[str, str], list[SimulationRunResult]] = {}

    for r in runs:
        if r.split != "oracle":
            by_policy.setdefault(r.policy_id, []).append(r)
        by_scen_policy.setdefault((r.scenario_id, r.policy_id), []).append(r)
        by_split_policy.setdefault((r.split, r.policy_id), []).append(r)

    policy_summary = {pid: summarize_runs(items) for pid, items in sorted(by_policy.items())}

    split_summary: dict[str, dict[str, Any]] = {}
    for (sp, pid), items in sorted(by_split_policy.items()):
        split_summary.setdefault(sp, {})[pid] = summarize_runs(items)

    scenario_summary: dict[str, dict[str, Any]] = {}
    for (sid, pid), items in sorted(by_scen_policy.items()):
        scenario_summary.setdefault(sid, {})[pid] = summarize_runs(items)

    # Comparaciones pareadas bajo CRN: (B2_yunta vs B1_digital), (B2_yunta vs B0_manual), (B1_digital vs B0_manual),
    # más ablaciones (B2_yunta vs B2_no_recovery), (B2_yunta vs B2_no_global), (B2_transport vs B2_yunta)
    pairs = [
        ("B2_yunta", "B1_digital"),
        ("B2_yunta", "B0_manual"),
        ("B1_digital", "B0_manual"),
        ("B2_yunta", "B2_no_recovery"),
        ("B2_yunta", "B2_no_global"),
        ("B2_transport", "B2_yunta"),
    ]
    indexed: dict[tuple[str, int, str], SimulationRunResult] = {
        (r.scenario_id, r.replicate_id, r.policy_id): r for r in runs
    }

    def pair_stats(pa: str, pb: str, scope_runs: list[SimulationRunResult], tag: str) -> dict[str, Any]:
        keys = sorted({(r.scenario_id, r.replicate_id) for r in scope_runs})
        cov_a: list[float] = []
        cov_b: list[float] = []
        eff_a: list[float] = []
        eff_b: list[float] = []
        for sid, rep in keys:
            ra = indexed.get((sid, rep, pa))
            rb = indexed.get((sid, rep, pb))
            if ra is None or rb is None:
                continue
            if ra.coverage_rate is not None and rb.coverage_rate is not None:
                cov_a.append(ra.coverage_rate)
                cov_b.append(rb.coverage_rate)
                eff_a.append(float(ra.effective_jornadas))
                eff_b.append(float(rb.effective_jornadas))
        return {
            "comparison": f"{pa} vs {pb}",
            "coverage": paired_bootstrap_ci(cov_a, cov_b, resamples=bootstrap_resamples, seed=seed + len(tag)),
            "effective_jornadas": paired_bootstrap_ci(eff_a, eff_b, resamples=bootstrap_resamples, seed=seed + 100 + len(tag)),
        }

    stochastic_runs = [r for r in runs if r.split != "oracle"]
    comparisons: dict[str, Any] = {"overall": {}, "tuning": {}, "holdout": {}, "per_scenario": {}}
    for pa, pb in pairs:
        if any(r.policy_id == pa for r in runs) and any(r.policy_id == pb for r in runs):
            cname = f"{pa}__vs__{pb}"
            comparisons["overall"][cname] = pair_stats(pa, pb, stochastic_runs, cname)
            t_runs = [r for r in stochastic_runs if r.split == "tuning"]
            h_runs = [r for r in stochastic_runs if r.split == "holdout"]
            if t_runs:
                comparisons["tuning"][cname] = pair_stats(pa, pb, t_runs, f"t:{cname}")
            if h_runs:
                comparisons["holdout"][cname] = pair_stats(pa, pb, h_runs, f"h:{cname}")
            for sid in sorted({r.scenario_id for r in runs}):
                s_runs = [r for r in runs if r.scenario_id == sid]
                comparisons["per_scenario"].setdefault(sid, {})[cname] = pair_stats(pa, pb, s_runs, f"{sid}:{cname}")

    return {
        "policy_summary": policy_summary,
        "split_summary": split_summary,
        "scenario_summary": scenario_summary,
        "comparisons": comparisons,
    }
