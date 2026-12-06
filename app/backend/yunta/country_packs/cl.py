"""Pack de Chile: español de Chile, CLP sin decimales y hora de Santiago."""

from yunta.country_packs.base import CountryPack

CL = CountryPack(
    code="cl",
    locale="es-CL",
    currency="CLP",
    timezone="America/Santiago",
    currency_decimals=0,
    decimal_separator=",",
    thousands_separator=".",
    date_pattern="%d-%m-%Y",
    time_pattern="%H:%M",
)
