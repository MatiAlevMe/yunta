"""Pruebas del smoke real de los agentes con un cliente falso: no tocan la red ni el proveedor."""

from __future__ import annotations

from types import SimpleNamespace

from conftest import BASE
from yunta.agents.live_smoke import build_cases, run_smoke
from yunta.agents.llm_client import PROMPT_TEMPLATES
from yunta.contracts.clock import FrozenClock
from yunta.contracts.errors import ErrorCode, YuntaError

_HASH = "a" * 64


class _FakeLLM:
    """Duck type de ``MistralLLMClient``: registra llamadas, inserta una traza y puede fallar una vez."""

    def __init__(self, *, available: bool = True, fail_on: str | None = None) -> None:
        self._available = available
        self._fail_on = fail_on
        self.calls: list[dict] = []

    def available(self) -> bool:
        return self._available

    def complete_structured(self, **kwargs):
        if not self._available:  # pragma: no cover - run_smoke no debe llegar aquí
            raise AssertionError("no debe llamar al proveedor sin configuración")
        self.calls.append(kwargs)
        if kwargs["agent_name"] == self._fail_on:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "fallo simulado",
                {"reason_code": "LLM_INVALID_OUTPUT", "detalle": "ValidationError", "manual_edit_available": True},
            )
        trace_id = f"LLM-TEST-{len(self.calls):02d}"
        kwargs["conn"].execute(
            "INSERT INTO llm_traces (id, tenant_id, agent_name, prompt_version, provider, model, status, "
            "created_at, prompt_sha256, response_sha256) "
            "VALUES (?, 'T01', ?, 'test', 'mistral', 'test-model', 'OK', '2026-12-06T12:00:00+00:00', ?, ?)",
            (trace_id, kwargs["agent_name"], _HASH, _HASH),
        )
        return SimpleNamespace(
            trace_id=trace_id, latency_ms=7, input_tokens=11, output_tokens=5, model="test-model"
        )


def test_smoke_uses_real_templates_and_reports_all_agents_ok(conn):
    fake = _FakeLLM()
    lines: list[str] = []
    rc = run_smoke(fake, conn, FrozenClock(BASE), out=lines.append)
    cases = build_cases()

    assert rc == 0
    assert [call["agent_name"] for call in fake.calls] == [case.name for case in cases]
    assert all(case.template_key in PROMPT_TEMPLATES for case in cases)
    text = "\n".join(lines)
    assert text.count("[OK] ") == len(cases) and "[FAIL]" not in text
    assert "traces=hashes" in text and f"Resultado: {len(cases)}/{len(cases)}" in text
    # Nunca imprime el relato sintético ni el contenido de la respuesta.
    assert "poda de uva" not in text and "<untrusted_user_input>" not in text


def test_smoke_continues_after_a_failed_agent_and_returns_one(conn):
    fake = _FakeLLM(fail_on="smart_filter")
    lines: list[str] = []
    rc = run_smoke(fake, conn, FrozenClock(BASE), out=lines.append)
    text = "\n".join(lines)

    assert rc == 1
    assert "[FAIL] smart_filter reason=LLM_INVALID_OUTPUT detalle=ValidationError" in text
    assert "[OK] smart_enrichment_plan" in text  # un fallo no corta los demás contratos
    assert "Resultado: 5/6" in text


def test_smoke_without_provider_returns_two_and_makes_no_calls(conn):
    fake = _FakeLLM(available=False)
    lines: list[str] = []
    rc = run_smoke(fake, conn, FrozenClock(BASE), out=lines.append)

    assert rc == 2
    assert fake.calls == []
    assert "LLM no configurado" in lines[0]
