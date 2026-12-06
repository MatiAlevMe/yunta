"""Pack de laboratorio: en-US, XTS y Auckland.

XTS no tiene unidad menor oficial en ISO 4217; se fija 2 decimales solo para ejercitar
el formateo y demostrar que el Core no asume CLP. No usar en producción.
"""

from yunta.country_packs.base import CountryPack

LAB = CountryPack(
    code="lab",
    locale="en-US",
    currency="XTS",
    timezone="Pacific/Auckland",
    currency_decimals=2,
    decimal_separator=".",
    thousands_separator=",",
    date_pattern="%Y-%m-%d",
    time_pattern="%H:%M %Z",
)
