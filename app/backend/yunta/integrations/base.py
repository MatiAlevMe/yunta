"""Adaptadores locales: canal simulado rotulado y puertos deshabilitados honestos.

Ningún adaptador simulado confirma cupos ni simula una integración real. Las capacidades
deshabilitadas devuelven error tipado, no un éxito ficticio.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from yunta.contracts.enums import DeliveryState
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability, SendResult


@dataclass
class DisabledPort:
    capability: Capability
    reason: str = "no configurado"

    def available(self) -> bool:
        return False

    def __getattr__(self, name: str):
        def _unavailable(*_args: Any, **_kwargs: Any) -> Any:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Capacidad no disponible",
                {"capability": self.capability.value, "reason": self.reason},
                retryable=False,
            )

        return _unavailable


class SimulatedChannel:
    """Canal de demo rotulado. El estado del proveedor no confirma una asignación."""

    capability = Capability.CHANNEL
    simulated = True

    def __init__(
        self,
        outcome: DeliveryState = DeliveryState.DELIVERED,
        fail_after: int | None = None,
        error: str | None = None,
    ) -> None:
        self.outcome = outcome
        self.fail_after = fail_after
        self.error = error
        self.calls = 0

    def available(self) -> bool:
        return True

    def send(self, recipient_ref: str, template_code: str, payload: dict[str, Any]) -> SendResult:
        self.calls += 1
        if self.outcome is DeliveryState.FAILED:
            return SendResult(DeliveryState.FAILED, error=self.error or "SIMULATED_FAILURE")
        if self.outcome is DeliveryState.SUBMITTED:
            return SendResult(DeliveryState.UNKNOWN, error="SIN_ACUSE")
        if self.outcome is DeliveryState.SENT:
            return SendResult(DeliveryState.SENT)
        return SendResult(DeliveryState.DELIVERED, provider_message_id=f"sim-{self.calls}")
