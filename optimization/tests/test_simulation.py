"""Tests obligatorios S01-S13 para el benchmark discreto F15 (`15_Simulacion_Impacto.md`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

_ROOT = Path(__file__).resolve().parents[2]
_OPT = _ROOT / "optimization"
_BACKEND = _ROOT / "app" / "backend"
for _p in (_OPT, _BACKEND, _ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from simulation.engine import run_suite, simulate_run  # noqa: E402
from simulation.metrics import compute_all_metrics, paired_bootstrap_ci  # noqa: E402
from simulation.policies import ALL_POLICIES, POLICIES  # noqa: E402
from simulation.report import build_summary_payload, write_artifacts  # noqa: E402
from simulation.world import SCENARIO_MAP, ScenarioSpec, draw_u01, generate_world  # noqa: E402


def test_s01_crn_identidad_mundos():
    scen = SCENARIO_MAP["demo_2x10"]
    w1 = generate_world(scen, 0, 20261206)
    w2 = generate_world(scen, 0, 20261206)
    w_diff = generate_world(scen, 0, 20261299)
    assert w1.world_hash == w2.world_hash
    assert w1.world_hash != w_diff.world_hash
    # Draw independiente del orden de invocación
    assert draw_u01(20261206, "demo_2x10", 3, "a", 1) == draw_u01(20261206, "demo_2x10", 3, "a", 1)
    assert draw_u01(20261206, "demo_2x10", 3, "a", 1) != draw_u01(20261206, "demo_2x10", 3, "a", 2)

    r_b0 = simulate_run(w1, POLICIES["B0_manual"])
    r_b1 = simulate_run(w1, POLICIES["B1_digital"])
    r_b2 = simulate_run(w1, POLICIES["B2_yunta"])
    assert r_b0.world_hash == r_b1.world_hash == r_b2.world_hash


def test_s02_oraculo_adversarial_2x4():
    scen = SCENARIO_MAP["adversarial_2x4"]
    w = generate_world(scen, 0, 20261206)
    r_b0 = simulate_run(w, POLICIES["B0_manual"])
    r_b1 = simulate_run(w, POLICIES["B1_digital"])
    r_nog = simulate_run(w, POLICIES["B2_no_global"])
    r_b2 = simulate_run(w, POLICIES["B2_yunta"])

    assert r_b0.effective_jornadas == 2
    assert r_b1.effective_jornadas == 2
    assert r_nog.effective_jornadas == 2
    assert r_b2.effective_jornadas == 4
    assert r_b2.coverage_rate == 1.0


def test_s03_zero_demand_sin_division_por_cero():
    zero_scen = ScenarioSpec(
        id="zero_demand",
        split="oracle",
        label="Cero demanda",
        description="Escenario borde sin turnos",
        n_workers=5,
        n_shifts=0,
        slots_per_shift=2,
        bus_capacity=4,
        unknown_data_prob=0.0,
        transport_constrained_prob=0.0,
        cancel_prob=0.0,
        delivery_prob=1.0,
        response_prob=1.0,
        finish_given_arrive_prob=1.0,
        ack_prob=1.0,
        cutoff_hours=6.0,
        contribution_clp=20000,
    )
    w = generate_world(zero_scen, 0, 20261206)
    res = simulate_run(w, POLICIES["B2_yunta"])
    assert res.required_jornadas == 0
    assert res.effective_jornadas == 0
    assert res.coverage_rate is None

    ci = paired_bootstrap_ci([], [])
    assert ci["inconclusive"] is True
    assert ci["mean_diff"] is None


def test_s04_dominance_sin_bajas_y_equilibrio():
    suite = run_suite(
        replicates=15,
        base_seed=20261206,
        scenario_filter=["cancellations_low", "balanced"],
        policy_filter=["B0_manual", "B1_digital", "B2_yunta"],
    )
    summary = build_summary_payload(suite)
    low = summary["scenario_summary"]["cancellations_low"]
    assert low["B2_yunta"]["coverage_rate"] >= low["B1_digital"]["coverage_rate"]
    assert low["B1_digital"]["coverage_rate"] >= low["B0_manual"]["coverage_rate"]


def test_s05_cancellations_recovery_ablation():
    suite = run_suite(
        replicates=25,
        base_seed=20261206,
        scenario_filter=["cancellations_high"],
        policy_filter=["B2_yunta", "B2_no_recovery"],
    )
    summary = build_summary_payload(suite)
    sc = summary["scenario_summary"]["cancellations_high"]
    assert sc["B2_yunta"]["coverage_rate"] > sc["B2_no_recovery"]["coverage_rate"]
    assert sc["B2_yunta"]["recovery_rate_pct"] is not None
    assert sc["B2_yunta"]["recovery_rate_pct"] > 0.0
    assert sc["B2_no_recovery"]["recovery_rate_pct"] == 0.0


def test_s06_global_optimization_ablation():
    suite = run_suite(
        replicates=25,
        base_seed=20261206,
        scenario_filter=["localized_shortage"],
        policy_filter=["B2_yunta", "B2_no_global"],
    )
    summary = build_summary_payload(suite)
    sc = summary["scenario_summary"]["localized_shortage"]
    assert sc["B2_yunta"]["coverage_rate"] >= sc["B2_no_global"]["coverage_rate"]


def test_s07_invariantes_duros_cero_violaciones():
    suite = run_suite(replicates=8, base_seed=20261206)
    for run in suite["runs"]:
        assert run.invariant_violations == 0, f"Violación en {run.scenario_id}/{run.policy_id}/rep{run.replicate_id}"
        assert run.effective_jornadas <= run.required_jornadas


def test_s08_kpi_primario_basado_en_finish():
    no_finish = ScenarioSpec(
        id="no_finish_probe",
        split="oracle",
        label="No finish",
        description="Todos llegan pero nadie termina jornada -> 0 efectivas",
        n_workers=12,
        n_shifts=1,
        slots_per_shift=3,
        bus_capacity=6,
        unknown_data_prob=0.0,
        transport_constrained_prob=0.0,
        cancel_prob=0.0,
        delivery_prob=1.0,
        response_prob=1.0,
        finish_given_arrive_prob=0.0,
        ack_prob=1.0,
        cutoff_hours=6.0,
        contribution_clp=25000,
    )
    w = generate_world(no_finish, 0, 20261206)
    res = simulate_run(w, POLICIES["B2_yunta"])
    assert res.offers_accepted == 3
    assert res.arrived_jornadas == 3
    assert res.effective_jornadas == 0
    assert res.coverage_rate == 0.0


def test_s09_transporte_separa_algoritmo_de_recursos():
    suite = run_suite(
        replicates=20,
        base_seed=20261206,
        scenario_filter=["transport_barrier"],
        policy_filter=["B2_yunta", "B2_transport"],
    )
    summary = build_summary_payload(suite)
    sc = summary["scenario_summary"]["transport_barrier"]
    assert sc["B2_transport"]["coverage_rate"] > sc["B2_yunta"]["coverage_rate"]
    assert sc["B2_transport"]["extra_cost_clp_total"] == 20 * 18000
    assert sc["B2_yunta"]["extra_cost_clp_total"] == 0


def test_s10_holdout_y_bootstrap_pareado():
    suite = run_suite(
        replicates=12,
        base_seed=20261206,
        policy_filter=["B0_manual", "B1_digital", "B2_yunta"],
    )
    agg = compute_all_metrics(suite["runs"], bootstrap_resamples=300, seed=20261206)
    assert set(agg["split_summary"].keys()) == {"oracle", "tuning", "holdout"}
    cov_cmp = agg["comparisons"]["holdout"]["B2_yunta__vs__B0_manual"]["coverage"]
    assert cov_cmp["n"] == 5 * 12
    assert cov_cmp["ci95_low"] <= cov_cmp["mean_diff"] <= cov_cmp["ci95_high"]


def test_s11_reproducibilidad_y_artefactos_completos(tmp_path: Path):
    s1 = run_suite(replicates=4, base_seed=20261206, scenario_filter=["demo_2x10", "adversarial_2x4"])
    s2 = run_suite(replicates=4, base_seed=20261206, scenario_filter=["demo_2x10", "adversarial_2x4"])
    p1 = write_artifacts(s1, tmp_path / "run1")
    p2 = write_artifacts(s2, tmp_path / "run2")

    assert set(p1.keys()) == {"manifest", "summary", "events_sample", "report", "svg", "csv"}
    for path in p1.values():
        assert path.exists() and path.stat().st_size > 0

    j1 = json.loads(p1["summary"].read_text(encoding="utf-8"))
    j2 = json.loads(p2["summary"].read_text(encoding="utf-8"))
    assert j1 == j2


def test_s12_api_simulation_error_corrupto_y_valido(tmp_path: Path):
    from yunta.config import Settings
    from yunta.contracts.clock import SystemClock
    from yunta.demo.reset import reset_demo
    from yunta.main import create_app

    db_path = tmp_path / "demo.sqlite"
    reset_demo(
        db_path,
        SystemClock(),
        demo_mode=True,
        force=True,
        access_code="demo-s12",
        passwords={"contratista": "demo-c01"},
    )

    bad_dir = tmp_path / "bad_sim"
    bad_dir.mkdir(parents=True, exist_ok=True)
    (bad_dir / "manifest.json").write_text("{}", encoding="utf-8")
    (bad_dir / "summary.json").write_text("{corrupt", encoding="utf-8")

    app = create_app(
        settings=Settings(
            database_path=db_path,
            demo_mode=True,
            verify_egress=False,
            egress_url="https://example.invalid",
            egress_timeout_s=1.0,
            demo_access_code="demo-s12",
            demo_password_contratista="demo-c01",
            session_cookie_secure=False,
            simulation_artifacts_dir=bad_dir,
        )
    )
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"username": "contratista", "password": "demo-c01"})
        assert login.status_code == 200
        r = client.get("/api/simulation/latest")
        assert r.status_code == 409
        body = r.json()
        assert body["error"]["details"]["reason_code"] == "INVALID_SIMULATION_ARTIFACT"


def test_s13_unproductive_trips_y_admin_time():
    suite = run_suite(
        replicates=15,
        base_seed=20261206,
        scenario_filter=["demo_2x10", "cancellations_high"],
        policy_filter=list(ALL_POLICIES),
    )
    summary = build_summary_payload(suite)
    b0 = summary["policy_summary"]["B0_manual"]
    b2 = summary["policy_summary"]["B2_yunta"]
    assert b2["admin_minutes_mean"] < b0["admin_minutes_mean"]
    assert b2["unproductive_trips_mean"] <= b0["unproductive_trips_mean"]
