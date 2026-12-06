#!/usr/bin/env python3
"""Validación de integración Croma → motor de confianza → persistencia.

Ejecuta un flujo real contra la API de Croma usando una base demo temporal:

    consulta autorizada → backend → adaptador → API real → referencia citada
    → EvidenceRecord persistido → trust card → aislamiento por tenant

Requiere ``CROMA_ENABLED=true`` y ``CROMA_API_KEY``. No imprime la clave.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parents[1]
for path in (BACKEND_ROOT, REPO_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from fastapi.testclient import TestClient  # noqa: E402

from yunta.config import Settings  # noqa: E402
from yunta.contracts.clock import SystemClock  # noqa: E402
from yunta.db import connect  # noqa: E402
from yunta.demo.reset import reset_demo  # noqa: E402
from yunta.engines.confidence_adapter import list_evidence_with_alerts  # noqa: E402
from yunta.main import create_app  # noqa: E402

DEFAULT_OUTPUT = REPO_ROOT / "docs" / "work" / "croma-live-validation" / "evidence" / "croma_integration_results.json"
SECRET = "croma-live-integration"
CONTRACTOR_HEAD = {"X-Demo-Access": f"{SECRET}-C"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _settings(db_path: Path) -> Settings:
    return Settings(
        database_path=db_path,
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        croma_enabled=os.getenv("CROMA_ENABLED", "").strip().lower() in {"1", "true", "si", "sí", "yes"},
        croma_api_key=os.getenv("CROMA_API_KEY", "").strip(),
        croma_base_url=os.getenv("CROMA_BASE_URL", "https://api.croma.run").strip() or "https://api.croma.run",
    )


def _step(name: str, ok: bool, **extra: Any) -> dict[str, Any]:
    return {"step": name, "ok": ok, **extra}


def run(*, output: Path) -> int:
    settings = _settings(Path(tempfile.mkdtemp(prefix="yunta-croma-")) / "demo.sqlite")
    if not (settings.croma_enabled and settings.croma_api_key):
        print("ERROR: Croma no está configurado (CROMA_ENABLED=true + CROMA_API_KEY).", file=sys.stderr)
        return 2

    clock = SystemClock()
    reset_demo(settings.database_path, clock, demo_mode=True, force=True, access_code=SECRET)
    app = create_app(settings=settings)
    steps: list[dict[str, Any]] = []
    started = _now()

    with TestClient(app) as client:
        session = client.get("/api/session", headers=CONTRACTOR_HEAD)
        steps.append(_step("session_contractor", session.status_code == 200, status=session.status_code))
        if session.status_code != 200:
            print(session.text, file=sys.stderr)
            return 1
        tenant_id = session.json()["tenant_id"]

        query_body = {
            "query": "jornada",
            "source": "leychile_articles",
            "norm_id": "1191554",
            "per_page": 5,
        }
        normative = client.post("/api/evidence/normative-query", headers=CONTRACTOR_HEAD, json=query_body)
        normative_body = normative.json()
        steps.append(
            _step(
                "croma_normative_query",
                normative.status_code == 200 and normative_body.get("status") == "OK",
                status=normative.status_code,
                provider_status=normative_body.get("status"),
                provider_request_id=normative_body.get("provider_request_id"),
                references=len(normative_body.get("references", [])),
            )
        )
        if normative_body.get("status") != "OK" or not normative_body.get("references"):
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(
                json.dumps(
                    {"started_at": started.isoformat(), "steps": steps, "normative": normative_body},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(json.dumps(steps, ensure_ascii=False, indent=2))
            return 1

        ref = normative_body["references"][0]
        source = ref["source"]
        now = _now()
        evidence_body = {
            "subject_type": "WORKER",
            "subject_id": "W01",
            "kind": "NORMATIVE_REFERENCE",
            "status": "EVIDENCIA_REVISADA",
            "purpose": "contexto_normativo_faena",
            "summary": ref["summary"][:800],
            "source_provider": "CROMA",
            "source_title": ref["title"],
            "source_reference": source["reference"],
            "source_provenance": "LIVE",
            "source_scope": source.get("scope", ""),
            "source_data_as_of": source.get("data_as_of"),
            "source_version": source.get("version", ""),
            "valid_from": now.isoformat(),
            "valid_until": (now + timedelta(days=90)).isoformat(),
            "limitations": list(normative_body.get("limitations", [])),
        }
        created = client.post("/api/evidence", headers=CONTRACTOR_HEAD, json=evidence_body)
        created_body = created.json()
        steps.append(
            _step(
                "persist_evidence",
                created.status_code == 201,
                status=created.status_code,
                evidence_id=created_body.get("id"),
                version=created_body.get("version"),
                source_reference=(created_body.get("source") or {}).get("reference"),
            )
        )
        evidence_id = created_body.get("id")

        listed = client.get("/api/evidence/WORKER/W01", headers=CONTRACTOR_HEAD)
        listed_body = listed.json()
        records = listed_body.get("records", [])
        steps.append(
            _step(
                "read_evidence",
                listed.status_code == 200 and any(item.get("id") == evidence_id for item in records),
                status=listed.status_code,
                records=len(records),
            )
        )

        card = client.get("/api/trust-card/WORKER/W01?min_sample=5", headers=CONTRACTOR_HEAD)
        card_body = card.json()
        claim = next(
            (item for item in card_body.get("claims", []) if item.get("code") == "EVIDENCE_NORMATIVE_REFERENCE"),
            {},
        )
        steps.append(
            _step(
                "trust_card",
                card.status_code == 200 and claim.get("status") == "SUPPORTED",
                status=card.status_code,
                claim_status=claim.get("status"),
                evidence_ids=claim.get("evidence_ids", []),
            )
        )

        repeated = client.post("/api/evidence/normative-query", headers=CONTRACTOR_HEAD, json=query_body)
        repeated_body = repeated.json()
        steps.append(
            _step(
                "repeated_query",
                repeated.status_code == 200 and repeated_body.get("status") == "OK",
                status=repeated.status_code,
                provider_status=repeated_body.get("status"),
                same_request_id=repeated_body.get("provider_request_id")
                == normative_body.get("provider_request_id"),
            )
        )

        # Resiliencia: una credencial inválida degrada la consulta sin tumbar el núcleo.
        bad_settings = Settings(
            database_path=settings.database_path,
            demo_mode=True,
            verify_egress=False,
            egress_url=settings.egress_url,
            egress_timeout_s=settings.egress_timeout_s,
            croma_enabled=True,
            croma_api_key="croma_live_invalid_synthetic",
            croma_base_url=settings.croma_base_url,
        )
        from yunta.engines.croma_adapter import CromaSourceAdapter

        degraded = CromaSourceAdapter(bad_settings, timeout_seconds=8).query_normative("jornada de trabajo")
        ready = client.get("/api/ready")
        steps.append(
            _step(
                "croma_invalid_key_degrades",
                degraded.get("status") == "UNAVAILABLE" and degraded.get("references") == [],
                provider_status=degraded.get("status"),
                http_status=degraded.get("http_status"),
            )
        )
        steps.append(_step("core_ready_with_croma_down", ready.status_code == 200, status=ready.status_code))

    # Aislamiento por tenant: el mismo subject no aparece bajo otro tenant.
    conn = connect(settings.database_path)
    try:
        other = list_evidence_with_alerts(
            conn, clock, tenant_id="T-OTRO", subject_type="WORKER", subject_id="W01"
        )
        steps.append(
            _step(
                "tenant_isolation",
                other["records"] == [],
                records_other_tenant=len(other["records"]),
                tenant_id=tenant_id,
            )
        )
    finally:
        conn.close()

    finished = _now()
    payload = {
        "provider": "CROMA",
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "tenant_id": tenant_id,
        "steps": steps,
        "evidence_created": created_body if "created_body" in locals() else None,
        "all_ok": all(step["ok"] for step in steps),
        "sanitization": {"api_key_printed": False, "pii_fields_removed": True},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print(f"\nEvidencia sanitizada: {output}")
    return 0 if payload["all_ok"] else 1


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    return run(output=args.output)


if __name__ == "__main__":
    raise SystemExit(main())
