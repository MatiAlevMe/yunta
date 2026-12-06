"""Puertos de extensión del Core (INTEGRACION_BACKEND §3 y C17).

El Core no importa implementaciones concretas: ``api`` y ``main`` componen adaptadores.
Un adaptador deshabilitado devuelve ``False`` en ``available`` y un error tipado; nunca
simula una función no construida.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Protocol


class Capability(StrEnum):
    OPTIMIZER = "optimizer"
    PROFILE_AGENT = "profile_agent"
    CHANNEL = "channel"
    SOURCE = "source"
    VOICE = "voice"


class Port(Protocol):
    capability: Capability

    def available(self) -> bool: ...


class OptimizerPort(Port):
    def propose(self, snapshot: dict[str, Any]) -> dict[str, Any]: ...


class ProfileAgentPort(Port):
    def propose_patch(self, session: dict[str, Any]) -> dict[str, Any]: ...


class ChannelPort(Port):
    def send(self, recipient_ref: str, template_code: str, payload: dict[str, Any]) -> str: ...


class SourcePort(Port):
    def fetch(self, reference: str) -> dict[str, Any]: ...


class VoicePort(Port):
    def transcribe(self, audio: bytes) -> str: ...
