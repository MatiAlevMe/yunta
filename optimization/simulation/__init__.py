"""Motor de simulación discreta de impacto operacional y económico (F15)."""

from .engine import SimulationRunResult, run_suite, simulate_run
from .metrics import compute_all_metrics, paired_bootstrap_ci
from .policies import ABLATION_POLICIES, ALL_POLICIES, BASELINE_POLICIES, POLICIES
from .report import build_summary_payload, write_artifacts
from .world import SCENARIO_MAP, SCENARIOS, generate_world

__all__ = [
    "ABLATION_POLICIES",
    "ALL_POLICIES",
    "BASELINE_POLICIES",
    "POLICIES",
    "SCENARIOS",
    "SCENARIO_MAP",
    "SimulationRunResult",
    "build_summary_payload",
    "compute_all_metrics",
    "generate_world",
    "paired_bootstrap_ci",
    "run_suite",
    "simulate_run",
    "write_artifacts",
]
