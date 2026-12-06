"""Adaptadores locales y registro de puertos."""

from yunta.integrations.base import DisabledPort, SimulatedChannel
from yunta.integrations.registry import PortRegistry

__all__ = ["DisabledPort", "PortRegistry", "SimulatedChannel"]
