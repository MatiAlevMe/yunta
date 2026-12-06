"""Registro de country packs. El código es el único selector; no usa nacionalidad."""

from __future__ import annotations

from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.country_packs.base import CountryPack
from yunta.country_packs.cl import CL
from yunta.country_packs.lab import LAB

PACKS: dict[str, CountryPack] = {pack.code: pack for pack in (CL, LAB)}
DEFAULT_PACK = CL.code


def get_pack(code: str | None = None) -> CountryPack:
    resolved = (code or DEFAULT_PACK).strip().lower()
    try:
        return PACKS[resolved]
    except KeyError as exc:
        raise YuntaError(
            ErrorCode.UNKNOWN_COUNTRY_PACK,
            "Country pack no registrado",
            {"code": resolved, "disponibles": sorted(PACKS)},
        ) from exc
