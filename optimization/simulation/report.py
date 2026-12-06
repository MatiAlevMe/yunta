"""Generación de artefactos reproducibles F15: JSON, CSV, SVG y reporte Markdown."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .engine import SimulationRunResult
from .metrics import compute_all_metrics
from .policies import POLICIES
from .world import SCENARIO_MAP


def build_summary_payload(suite: dict[str, Any]) -> dict[str, Any]:
    manifest = suite["manifest"]
    runs: list[SimulationRunResult] = suite["runs"]
    agg = compute_all_metrics(
        runs,
        bootstrap_resamples=int(manifest.get("bootstrap_resamples", 2000)),
        seed=int(manifest.get("base_seed", 20261206)),
    )
    policies_meta = {
        pid: {"label": POLICIES[pid].label, "is_baseline": POLICIES[pid].is_baseline}
        for pid in manifest["policies"]
        if pid in POLICIES
    }
    scenarios_meta = {
        sid: {
            "label": SCENARIO_MAP[sid].label,
            "split": SCENARIO_MAP[sid].split,
            "description": SCENARIO_MAP[sid].description,
        }
        for sid in manifest["scenarios"]
        if sid in SCENARIO_MAP
    }
    return {
        "schema_version": manifest["schema_version"],
        "base_seed": manifest["base_seed"],
        "config_hash": manifest["config_hash"],
        "primary_kpi": manifest["primary_kpi"],
        "policies_meta": policies_meta,
        "scenarios_meta": scenarios_meta,
        **agg,
    }


def _render_svg_comparison(summary: dict[str, Any]) -> str:
    policy_summary = summary["policy_summary"]
    order = [p for p in ("B0_manual", "B1_digital", "B2_yunta", "B2_no_global", "B2_no_recovery", "B2_transport") if p in policy_summary]
    colors = {
        "B0_manual": "#94a3b8",
        "B1_digital": "#3b82f6",
        "B2_yunta": "#10b981",
        "B2_no_global": "#f59e0b",
        "B2_no_recovery": "#ef4444",
        "B2_transport": "#0f766e",
    }
    width, height = 760, 44 + len(order) * 44
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="16" y="24" font-family="Segoe UI, Arial" font-size="14" font-weight="bold" fill="#0f172a">F15 Cobertura Efectiva por Política (FINISH / Requeridas)</text>',
    ]
    bar_x0, max_w = 240, 420
    for idx, pid in enumerate(order):
        y = 42 + idx * 42
        cov = float(policy_summary[pid].get("coverage_pct") or 0.0)
        bw = round((cov / 100.0) * max_w, 1)
        label = POLICIES[pid].label if pid in POLICIES else pid
        lines.append(f'<text x="16" y="{y + 18}" font-family="Segoe UI, Arial" font-size="12" fill="#334155">{label[:34]}</text>')
        lines.append(f'<rect x="{bar_x0}" y="{y + 4}" width="{max_w}" height="20" rx="4" fill="#f1f5f9"/>')
        lines.append(f'<rect x="{bar_x0}" y="{y + 4}" width="{bw}" height="20" rx="4" fill="{colors.get(pid, "#334155")}"/>')
        lines.append(f'<text x="{bar_x0 + max_w + 10}" y="{y + 18}" font-family="Segoe UI, Arial" font-size="12" font-weight="bold" fill="#0f172a">{cov:.2f}%</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def _render_markdown_report(manifest: dict[str, Any], summary: dict[str, Any]) -> str:
    lines = [
        "# Benchmark de Impacto F15 — Simulación Discreta bajo CRN",
        "",
        f"- **Seed base:** `{manifest['base_seed']}` | **Réplicas estocásticas:** `{manifest['replicates_stochastic']}` | **Total corridas:** `{manifest['total_runs']}`",
        f"- **Config hash:** `{manifest['config_hash']}`",
        f"- **KPI primario:** `{manifest['primary_kpi']}`",
        "",
        "## Resumen global (escenarios tuning + holdout)",
        "",
        "| Política | Cobertura efectiva | SD | Viajes improd./corrida | Min admin/corrida | Contribución neta media (CLP) | Violaciones invariante |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for pid, st in summary["policy_summary"].items():
        lines.append(
            f"| `{pid}` | {st['coverage_pct']}% | {st['coverage_sd']} | {st['unproductive_trips_mean']} | {st['admin_minutes_mean']} | {st['net_contribution_clp_mean']} | {st['invariant_violations']} |"
        )
    lines.extend(["", "## Comparaciones pareadas bajo CRN (IC 95% bootstrap)", ""])
    for split_name in ("overall", "tuning", "holdout"):
        comp_group = summary["comparisons"].get(split_name, {})
        if not comp_group:
            continue
        lines.append(f"### Split `{split_name}`")
        lines.append("")
        lines.append("| Comparación | Δ Cobertura (pp) | Δ Rel (%) | IC 95% (frac) | Concluyente |")
        lines.append("|---|---:|---:|---:|---|")
        for _cname, payload in comp_group.items():
            cov = payload["coverage"]
            lines.append(
                f"| `{payload['comparison']}` | {cov['pp_diff']} pp | {cov['rel_pct']}% | [{cov['ci95_low']}, {cov['ci95_high']}] | {'No' if cov['inconclusive'] else 'Sí'} |"
            )
        lines.append("")
    lines.extend(["## Oráculo adversarial 2x4 (`adversarial_2x4`)", ""])
    adv = summary["scenario_summary"].get("adversarial_2x4", {})
    for pid, st in adv.items():
        lines.append(f"- `{pid}`: {st['effective_jornadas_total']}/{st['required_jornadas_total']} ({st['coverage_pct']}%)")
    return "\n".join(lines) + "\n"


def write_artifacts(suite: dict[str, Any], out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = suite["manifest"]
    runs: list[SimulationRunResult] = suite["runs"]
    summary = build_summary_payload(suite)

    p_manifest = out_dir / "manifest.json"
    p_summary = out_dir / "summary.json"
    p_events = out_dir / "events_sample.jsonl"
    p_report = out_dir / "report.md"
    p_svg = out_dir / "coverage_comparison.svg"
    p_csv = out_dir / "runs_summary.csv"

    p_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    p_summary.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    p_events.write_text(
        "\n".join(json.dumps(ev, ensure_ascii=False) for ev in suite["sample_events"]) + "\n",
        encoding="utf-8",
    )
    p_report.write_text(_render_markdown_report(manifest, summary), encoding="utf-8")
    p_svg.write_text(_render_svg_comparison(summary), encoding="utf-8")

    with p_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "scenario_id", "split", "policy_id", "replicate_id", "world_hash",
            "required_jornadas", "effective_jornadas", "coverage_rate",
            "offers_sent", "offers_accepted", "cancellations",
            "recoveries_triggered", "recoveries_succeeded", "unproductive_trips",
            "acked_confirmations", "admin_minutes", "extra_cost_clp",
            "net_contribution_clp", "invariant_violations", "time_to_fill_min",
        ])
        for r in runs:
            writer.writerow([
                r.scenario_id, r.split, r.policy_id, r.replicate_id, r.world_hash,
                r.required_jornadas, r.effective_jornadas, r.coverage_rate,
                r.offers_sent, r.offers_accepted, r.cancellations,
                r.recoveries_triggered, r.recoveries_succeeded, r.unproductive_trips,
                r.acked_confirmations, r.admin_minutes, r.extra_cost_clp,
                r.net_contribution_clp, r.invariant_violations, r.time_to_fill_min,
            ])

    return {
        "manifest": p_manifest,
        "summary": p_summary,
        "events_sample": p_events,
        "report": p_report,
        "svg": p_svg,
        "csv": p_csv,
    }
