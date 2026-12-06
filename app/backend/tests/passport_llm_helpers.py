"""Apoyos de las pruebas del Pasaporte y los agentes LLM.

``ScriptedLLM`` reemplaza **solo al proveedor** (Mistral): entrega salidas ya estructuradas y registra los prompts
que recibió. Sirve para probar el contrato y la lógica del servidor; no demuestra que Mistral real funcione
(eso queda como verificación pendiente con credenciales autorizadas).
"""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from conftest import BASE
from yunta import main
from yunta.agents.llm_client import LLMCallResult
from yunta.api.deps import get_clock
from yunta.contracts.clock import FrozenClock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect
from yunta.demo.reset import reset_demo

SECRET = "passport-llm-secret-2026"


def head(suffix: str) -> dict[str, str]:
    return {"X-Demo-Access": f"{SECRET}-{suffix}"}


C_HEAD, W1, W2, W3, W4 = head("C"), head("W01"), head("W02"), head("W03"), head("W04")


class ScriptedLLM:
    """Responde por tipo de modelo; cada valor puede ser una instancia, un callable o una excepción."""

    def __init__(self, *scripts: tuple[type, Any]):
        self.scripts: dict[type, list[Any]] = {}
        for model, value in scripts:
            self.scripts.setdefault(model, []).append(value)
        self.calls: list[dict[str, Any]] = []

    def available(self) -> bool:
        return True

    def push(self, model: type, value: Any) -> None:
        self.scripts.setdefault(model, []).append(value)

    def complete_structured(self, *, response_model, **kwargs):
        self.calls.append({"model": response_model, **kwargs})
        queue = self.scripts.get(response_model)
        if not queue:
            raise AssertionError(f"LLM sin guion para {response_model.__name__}")
        value = queue.pop(0) if len(queue) > 1 else queue[0]
        if callable(value) and not isinstance(value, type):
            value = value(kwargs)
        if isinstance(value, Exception):
            raise value
        return LLMCallResult(
            parsed=value, raw_content=value.model_dump_json(), tool_calls=[], prompt_version="scripted.v1",
            provider="scripted", model="scripted", input_tokens=1, output_tokens=1, latency_ms=0, cost_usd="0",
            trace_id=f"LLM-SCRIPTED-{len(self.calls)}", prompt_sha256="0" * 64,
        )


def llm_down() -> YuntaError:
    return YuntaError(
        ErrorCode.PROVIDER_UNAVAILABLE, "Proveedor LLM no disponible",
        {"reason_code": "LLM_PROVIDER_ERROR", "manual_edit_available": True},
    )


def build_app(
    tmp_path, monkeypatch, llm: Any = None, *, optimized_waves: bool = False, clock: FrozenClock | None = None
):
    db_path = tmp_path / "demo.sqlite"
    clock = clock or FrozenClock(BASE)
    env = {
        "DATABASE_PATH": str(db_path), "DEMO_MODE": "true", "DEMO_ACCESS_CODE": SECRET,
        "DEMO_SEED_IF_EMPTY": "false", "VERIFY_EGRESS": "false",
        "OPTIMIZED_WAVES_ENABLED": "true" if optimized_waves else "false",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    reset_demo(db_path, clock, demo_mode=True, force=True, access_code=SECRET)
    app = main.create_app(llm_client=llm)
    app.dependency_overrides[get_clock] = lambda: clock
    return app, db_path, clock


def db(db_path):
    conn = connect(db_path)
    return conn


def client_for(app) -> TestClient:
    return TestClient(app)

