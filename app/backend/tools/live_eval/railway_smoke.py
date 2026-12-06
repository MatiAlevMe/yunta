"""Sondeo autenticado de motores y proveedores en una demo sintética autorizada."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from tools.live_eval.runner import LiveEval, load_env_file


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--env-file", default=".env.validation")
    parser.add_argument("--evaluation-assignment", help="asignación sintética accesible al contratista")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    load_env_file(args.env_file)
    access_code = (os.getenv("DEMO_ACCESS_CODE") or os.getenv("DEMO_ACCES_CODE") or "").strip()
    if len(access_code) < 16:
        parser.error("Falta DEMO_ACCESS_CODE en el entorno autorizado")
    client = LiveEval(args.base_url, access_code, retries=0)
    checks = {}
    try:
        health = client.health()
        readiness = health["/api/ready"]
        status = health["/api/salud"]
        if status.get("body", {}).get("modo_demo") is not True or readiness.get("body", {}).get("estado") != "ready":
            print("La instancia no se verificó como demo lista para pruebas.")
            return 2
        capability = client.request("GET", "/api/capabilities", "C01")
        if capability.status != 200:
            print(f"Falta acceso al contratista de pruebas. HTTP {capability.status}.")
            return 2
        checks["feature_flags"] = capability.body.get("feature_flags", {})
        checks["integrations"] = {
            kind: {key: value for key, value in details.items() if key in {"status", "mode", "reason_code"}}
            for kind, details in capability.body.get("integrations", {}).items()
        }
        recovery = client.request("GET", "/api/faenas/A/recovery-plan?include_diagnostic=false", "C01")
        checks["F07"] = {
            "verified": recovery.status == 200 and recovery.body.get("policy") == "FIFO_COMPATIBLE",
            "http_status": recovery.status, "latency_ms": recovery.elapsed_ms,
        }
        calls = {
            "F05": ("/api/optimization/propose", {}, lambda b: bool(b.get("snapshot_hash"))),
            "What-If": ("/api/scenarios/diagnose", {}, lambda b: bool(b.get("base_snapshot_hash"))),
            "Croma": ("/api/evidence/normative-query",
                      {"query": "¿Cómo se registra la asistencia en el trabajo agrícola en Chile?"},
                      lambda b: b.get("status") == "OK" and bool(b.get("references"))),
            "Smart Filter": ("/api/agents/filter/parse",
                             {"query": "Busco dos personas para poda en Curicó por $25.000 la jornada.",
                              "language": "es"},
                             lambda b: b.get("extracted", {}).get("capacity") == 2
                             and "poda" in b.get("extracted", {}).get("required_skills", [])
                             and b.get("extracted", {}).get("wage_clp") == 25000),
            "Smart Enrichment": ("/api/agents/enrichment/plan", {},
                                 lambda b: bool(b.get("plan_id")) and isinstance(b.get("questions"), list)
                                 and b.get("mutates_state") is False),
        }
        if args.evaluation_assignment:
            calls["Evaluation Parser"] = (
                "/api/agents/evaluations/parse",
                {"assignment_id": args.evaluation_assignment, "direction": "CONTRACTOR_TO_WORKER",
                 "text": "Realizó la actividad acordada, observé la competencia declarada y volvería a convocarle."},
                lambda b: {row.get("question"): row.get("answer") for row in b.get("proposed_answers", [])} == {
                    "actividad_realizada": "SI", "competencia_observada": "SI", "volveria_a_convocar": "SI",
                } and b.get("requires_confirmation") is True,
            )
        else:
            checks["Evaluation Parser"] = {"verified": False, "reason": "SYNTHETIC_ASSIGNMENT_REQUIRED"}
        for name, (path, payload, validate) in calls.items():
            response = client.request("POST", path, "C01", payload)
            body = response.body
            metrics = body.get("llm_metrics") or {}
            croma = name == "Croma"
            llm = name in {"Smart Filter", "Smart Enrichment", "Evaluation Parser"}
            extraction = body.get("extraction_mode") or ""
            provider = metrics.get("provider") or ("mistral" if extraction.startswith("llm:mistral:") else None)
            checks[name] = {
                "verified": response.status == 200 and validate(body) and
                (not llm or provider == "mistral"),
                "http_status": response.status, "latency_ms": response.elapsed_ms,
                **({"provider_status": body.get("status"), "references": len(body.get("references", []))} if croma else {}),
                **({"provider": provider, "telemetry_available": bool(metrics),
                    **{key: metrics.get(key) for key in ("model", "input_tokens", "output_tokens", "cost_usd")}}
                   if llm else {}),
            }
        checks["health"] = {"status": status["status"], "ready": readiness["status"],
                            "migrations": readiness.get("body", {}).get("migraciones", {}).get("aplicadas")}
    finally:
        client.close()
    args.out.write_text(json.dumps(checks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return int(any(not checks[name]["verified"] for name in (*calls, "F07", "Evaluation Parser")))


if __name__ == "__main__":
    raise SystemExit(main())
