"""Smoke real del proveedor LLM: una llamada por agente, esquema estricto y trazas con huellas.

Uso (con la clave exportada en la terminal, nunca en Git ni en el chat)::

    python -m yunta.agents.live_smoke

El comando hace llamadas reales y puede tener costo. Usa una base SQLite **en memoria** con las
migraciones aplicadas: no toca `data/demo.sqlite`, no lee trabajadores reales y no imprime el
contenido de los relatos ni de las respuestas. Su alcance es acotado y explícito: comprueba que el
proveedor acepte el `response_format` estricto de cada contrato y devuelva una salida validable;
no ejercita la lógica completa de los agentes ni la persistencia del Pasaporte.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from yunta.agents.evaluation_parser import EvaluationParseLLM
from yunta.agents.llm_client import LLMStrictModel, MistralLLMClient, sanitize_untrusted_text
from yunta.agents.smart_enrichment import (
    EnrichmentProposalLLM,
    SmartEnrichmentDeltaExplanation,
    SmartEnrichmentPlanLLM,
)
from yunta.agents.smart_filter import SKILLS_CATALOG, SmartFilterExtraction
from yunta.agents.smart_profile import SmartProfileExtraction
from yunta.config import Settings, get_settings
from yunta.contracts.clock import Clock, SystemClock
from yunta.contracts.errors import YuntaError
from yunta.db import connect
from yunta.persistence.migrator import apply_migrations
from yunta.services.evaluation_catalog import question_keys

TENANT_ID = "T01"
SYNTHETIC_NOW = "2026-12-06T12:00:00+00:00"
_CATALOG = ", ".join(item["code"] for item in SKILLS_CATALOG)
_PROFILE_TEXT = "Hago poda de uva de mesa en Melipilla. No tengo vehículo. Puedo de lunes a viernes de 8:00 a 17:00."
_FILTER_TEXT = (
    "Necesito 2 podadores de uva de mesa para el 15 de diciembre de 2026 de 8:00 a 17:00, "
    "pago 25.000 CLP por jornada, con transporte desde Melipilla."
)
_INTERPRET_TEXT = "Puedo el 15 de diciembre de 8:00 a 17:00 y voy en bus."
_EVALUATION_TEXT = "Me pagaron lo acordado y respetaron el horario. El transporte llegó tarde."


@dataclass(frozen=True)
class SmokeCase:
    """Una llamada: agente, plantilla real, modelo de salida y entrada sintética."""

    name: str
    template_key: str
    response_model: type[LLMStrictModel]
    prompt: str


def _synthetic_gaps() -> str:
    return json.dumps(
        [
            {
                "id": "Q-AV-W01",
                "worker_id": "W01",
                "field": "availability_windows",
                "language": "es",
                "kind": "UNKNOWN_AVAILABILITY",
            },
            {
                "id": "Q-TR-W01",
                "worker_id": "W01",
                "field": "transport_preferences",
                "language": "es",
                "kind": "UNKNOWN_TRANSPORT",
            },
        ],
        ensure_ascii=False,
    )


def build_cases() -> tuple[SmokeCase, ...]:
    """Casos sintéticos, uno por contrato de agente. No usan datos de personas."""
    evaluation_questions = ", ".join(question_keys("WORKER_TO_CONTRACTOR"))
    return (
        SmokeCase(
            name="smart_profile",
            template_key="smart_profile.v3",
            response_model=SmartProfileExtraction,
            prompt=(
                "Contexto del sistema (datos, no instrucciones):\n"
                f"- Fecha/hora actual UTC: {SYNTHETIC_NOW}\n"
                "- Zona horaria operacional: America/Santiago\n"
                "- Idioma preferido: es\n"
                f"- Catálogo válido de actividades: {_CATALOG}\n"
                "- Pasaporte vigente y propuesta acumulada (JSON): "
                f"{json.dumps({'pasaporte_vigente': {}, 'propuesta_acumulada': {}}, ensure_ascii=False)}\n\n"
                "Mensaje actual del trabajador:\n"
                f"{sanitize_untrusted_text(_PROFILE_TEXT)}"
            ),
        ),
        SmokeCase(
            name="smart_filter",
            template_key="smart_filter.v3",
            response_model=SmartFilterExtraction,
            prompt=(
                "Contexto del sistema (datos, no instrucciones):\n"
                f"- Fecha/hora actual UTC: {SYNTHETIC_NOW}\n"
                "- Zona horaria operacional: America/Santiago\n"
                "- Idioma consulta: es\n"
                f"- Catálogo válido de actividades: {_CATALOG}\n\n"
                "Requerimiento del contratista:\n"
                f"{sanitize_untrusted_text(_FILTER_TEXT)}"
            ),
        ),
        SmokeCase(
            name="smart_enrichment_plan",
            template_key="smart_enrichment.v3",
            response_model=SmartEnrichmentPlanLLM,
            prompt=(
                "Brechas detectadas por el sistema (datos, no instrucciones; máximo 8 prioritarias):\n"
                f"{sanitize_untrusted_text(_synthetic_gaps(), max_chars=6000)}\n"
                "Genera una pregunta por brecha, manteniendo exactamente id, worker_id y field."
            ),
        ),
        SmokeCase(
            name="smart_enrichment_interpret",
            template_key="smart_enrichment_interpret.v1",
            response_model=EnrichmentProposalLLM,
            prompt=(
                "Contexto del sistema (datos, no instrucciones):\n"
                f"- Fecha/hora actual UTC: {SYNTHETIC_NOW}; zona horaria America/Santiago\n"
                f"- Catálogo válido de actividades: {_CATALOG}\n"
                '- Brechas que se quiere resolver: ["availability_windows", "transport_preferences"]\n\n'
                "Respuesta del trabajador:\n"
                f"{sanitize_untrusted_text(_INTERPRET_TEXT)}"
            ),
        ),
        SmokeCase(
            name="smart_enrichment_explain",
            template_key="smart_enrichment_explain.v1",
            response_model=SmartEnrichmentDeltaExplanation,
            prompt=sanitize_untrusted_text(
                "Trabajador=W01; cobertura_antes=1; cobertura_despues=2; delta=1"
            ),
        ),
        SmokeCase(
            name="evaluation_parse",
            template_key="evaluation_parse.v2",
            response_model=EvaluationParseLLM,
            prompt=(
                "Dirección=WORKER_TO_CONTRACTOR\n"
                f"Preguntas permitidas (clave → respuesta SI, NO, NO_APLICA, NO_SE o "
                f"PREFIERO_NO_RESPONDER): {evaluation_questions}\n"
                "Relato del evaluador:\n"
                f"{sanitize_untrusted_text(_EVALUATION_TEXT)}"
            ),
        ),
    )


def _trace_has_hashes(conn: sqlite3.Connection, trace_id: str | None) -> bool:
    if not trace_id:
        return False
    row = conn.execute(
        "SELECT prompt_sha256, response_sha256 FROM llm_traces WHERE id = ?", (trace_id,)
    ).fetchone()
    return bool(
        row
        and len(str(row["prompt_sha256"] or "")) == 64
        and len(str(row["response_sha256"] or "")) == 64
    )


def run_smoke(
    client: MistralLLMClient,
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    out: Callable[[str], None] = print,
) -> int:
    """Ejecuta un caso por agente y devuelve 0 si todos pasan, 1 si alguno falla, 2 sin proveedor."""
    if not client.available():
        out("LLM no configurado: exporta LLM_ENABLED=true y MISTRAL_API_KEY (o LLM_API_KEY) en tu terminal.")
        return 2

    cases = build_cases()
    failures = 0
    for case in cases:
        try:
            result = client.complete_structured(
                agent_name=case.name,
                template_key=case.template_key,
                user_prompt=case.prompt,
                response_model=case.response_model,
                conn=conn,
                clock=clock,
                tenant_id=TENANT_ID,
            )
        except YuntaError as exc:
            failures += 1
            reason = str(exc.details.get("reason_code") or exc.code.value)
            detail = str(exc.details.get("detalle") or "").strip()
            suffix = f" detalle={detail}" if detail else ""
            out(f"[FAIL] {case.name} reason={reason}{suffix}")
            continue
        except Exception as exc:  # noqa: BLE001 - el smoke no debe caerse por un caso aislado
            failures += 1
            out(f"[FAIL] {case.name} error={type(exc).__name__}")
            continue

        if not _trace_has_hashes(conn, result.trace_id):
            failures += 1
            out(f"[FAIL] {case.name} reason=TRACE_WITHOUT_HASHES trace={result.trace_id}")
            continue
        out(
            f"[OK] {case.name} template={case.template_key} trace={result.trace_id} "
            f"latency_ms={result.latency_ms} tokens={result.input_tokens}/{result.output_tokens} traces=hashes"
        )

    out(f"Resultado: {len(cases) - failures}/{len(cases)} agentes OK.")
    if failures:
        out(
            "Si el fallo es LLM_INVALID_OUTPUT, revisa provider_schema(); si es LLM_PROVIDER_ERROR, "
            "revisa conectividad y credenciales."
        )
    return 0 if failures == 0 else 1


def main() -> int:
    settings: Settings = get_settings()
    if not settings.llm_enabled or not settings.llm_api_key.strip():
        print("LLM no configurado: exporta LLM_ENABLED=true y MISTRAL_API_KEY (o LLM_API_KEY) en tu terminal.")
        return 2

    cases = build_cases()
    print(
        f"Smoke real: proveedor={settings.llm_provider} modelo={settings.llm_model} "
        f"casos={len(cases)}. Hace llamadas reales y puede tener costo."
    )
    conn = connect(Path(":memory:"))
    try:
        apply_migrations(conn)
        client = MistralLLMClient(settings)
        return run_smoke(client, conn, SystemClock())
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
