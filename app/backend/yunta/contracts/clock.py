"""Reloj inyectable (D3, pruebas C01/C07).

El servidor es la autoridad de tiempo. Las pruebas usan ``FrozenClock``; el runtime usa
``SystemClock``. Nunca se usa el reloj del dispositivo para decidir cupos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


@dataclass
class FrozenClock:
    """Reloj determinista basado en una hora UTC y un desplazamiento explícito."""

    _now: datetime
    offset: timedelta = field(default_factory=timedelta)

    def __post_init__(self) -> None:
        if self._now.tzinfo is None:
            raise ValueError("FrozenClock exige una hora con zona horaria")
        self._now = self._now.astimezone(UTC)

    def now(self) -> datetime:
        return (self._now + self.offset).astimezone(UTC)

    def advance(self, delta: timedelta) -> None:
        self.offset += delta

    def set(self, moment: datetime) -> None:
        if moment.tzinfo is None:
            raise ValueError("FrozenClock exige una hora con zona horaria")
        self._now = moment.astimezone(UTC)
        self.offset = timedelta()


def to_utc(value: datetime) -> datetime:
    """Normaliza una hora con zona a UTC; rechaza horas ingenuas."""
    if value.tzinfo is None:
        raise ValueError("La hora debe incluir zona horaria")
    return value.astimezone(UTC)


def iso(value: datetime) -> str:
    """Formato canónico de almacenamiento: ISO 8601 UTC con microsegundos."""
    return to_utc(value).isoformat(timespec="microseconds")
