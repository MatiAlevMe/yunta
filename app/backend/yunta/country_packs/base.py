"""Country packs: idioma, moneda, zona y formato (ADR 0003 D21).

Un pack no selecciona personas ni infiere atributos. Solo aporta reglas de presentación
y normalización. ``cl`` es el demo real; ``lab`` existe para probar que nada está
codificado a Chile.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from yunta.contracts.clock import Clock, SystemClock, to_utc


@dataclass(frozen=True)
class CountryPack:
    code: str
    locale: str
    currency: str
    timezone: str
    currency_decimals: int
    decimal_separator: str
    thousands_separator: str
    date_pattern: str
    time_pattern: str

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    def now(self, clock: Clock | None = None) -> datetime:
        return (clock or SystemClock()).now().astimezone(self.zone)

    def to_local(self, moment: datetime) -> datetime:
        return to_utc(moment).astimezone(self.zone)

    def from_local(self, moment: datetime) -> datetime:
        """Interpreta una hora local del pack. Una hora ingenua se asume en su zona."""
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=self.zone)
        return moment.astimezone(self.zone)

    def normalize(self, moment: datetime) -> datetime:
        return to_utc(moment)

    def format_money(self, minor_units: int) -> str:
        if not isinstance(minor_units, int):
            raise TypeError("El dinero se expresa en enteros de unidad mínima")
        amount = Decimal(minor_units) / (Decimal(10) ** self.currency_decimals)
        text = f"{amount:,.{self.currency_decimals}f}"
        text = text.replace(",", "\x00").replace(".", self.decimal_separator)
        text = text.replace("\x00", self.thousands_separator)
        return f"{text} {self.currency}"

    def format_date(self, moment: datetime) -> str:
        return self.to_local(moment).strftime(self.date_pattern)

    def format_time(self, moment: datetime) -> str:
        return self.to_local(moment).strftime(self.time_pattern)
