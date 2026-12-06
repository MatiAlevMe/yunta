"""Registro de puertos con capacidades explícitas (C17/C18).

El Core no importa adaptadores concretos: ``main`` compone el registro. Un puerto
deshabilitado, un timeout o un resultado inválido producen error tipado y el Core sigue
operativo.
"""

from __future__ import annotations

from typing import Any, Callable

from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability, Port
from yunta.integrations.base import DisabledPort


class PortRegistry:
    def __init__(self, ports: dict[Capability, Port] | None = None) -> None:
        self._ports: dict[Capability, Port] = {
            capability: DisabledPort(capability) for capability in Capability
        }
        for capability, port in (ports or {}).items():
            self._ports[capability] = port

    def register(self, capability: Capability, port: Port) -> None:
        self._ports[capability] = port

    def get(self, capability: Capability) -> Port:
        return self._ports[capability]

    def available(self, capability: Capability) -> bool:
        return self._ports[capability].available()

    def capabilities(self) -> dict[str, bool]:
        return {capability.value: self.available(capability) for capability in Capability}

    def call(
        self,
        capability: Capability,
        method: str,
        /,
        *args: Any,
        expected: type | tuple[type, ...] | None = None,
        **kwargs: Any,
    ) -> Any:
        port = self._ports[capability]
        if not port.available():
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Capacidad no disponible",
                {"capability": capability.value},
            )
        function: Callable[..., Any] = getattr(port, method)
        try:
            result = function(*args, **kwargs)
        except TimeoutError as exc:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "El proveedor no respondió a tiempo",
                {"capability": capability.value},
                retryable=True,
            ) from exc
        except YuntaError:
            raise
        except Exception as exc:  # adaptador roto: error tipado, no éxito ficticio
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Fallo del adaptador",
                {"capability": capability.value, "error": type(exc).__name__},
                retryable=True,
            ) from exc
        if expected is not None and not isinstance(result, expected):
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Resultado inválido del adaptador",
                {"capability": capability.value, "tipo": type(result).__name__},
            )
        return result
