"""C16 — país `lab`, UTC, hora adyacente y moneda XTS (INTEGRACION_BACKEND §15.1)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.country_packs import CL, LAB, get_pack


def test_cl_no_esta_codificado_en_el_core():
    pack = get_pack("cl")
    assert pack.locale == "es-CL"
    assert pack.currency == "CLP"
    assert pack.timezone == "America/Santiago"
    assert pack.currency_decimals == 0
    assert pack.format_money(2_500_000) == "2.500.000 CLP"


def test_lab_usa_otra_zona_idioma_y_moneda():
    assert LAB.locale == "en-US"
    assert LAB.currency == "XTS"
    assert LAB.timezone == "Pacific/Auckland"
    assert LAB.format_money(123_450) == "1,234.50 XTS"


def test_lab_convierte_utc_a_auckland_con_dst():
    verano = datetime(2026, 1, 15, 0, 0, tzinfo=UTC)
    invierno = datetime(2026, 7, 15, 0, 0, tzinfo=UTC)

    assert LAB.to_local(verano).utcoffset().total_seconds() == 13 * 3600
    assert LAB.to_local(invierno).utcoffset().total_seconds() == 12 * 3600
    assert LAB.format_time(verano) == "13:00 NZDT"


def test_normaliza_a_utc_y_acepta_hora_local_ingenua():
    verano = datetime(2026, 1, 15, 0, 0, tzinfo=UTC)
    local = LAB.from_local(datetime(2026, 1, 15, 13, 0))
    assert local.utcoffset().total_seconds() == 13 * 3600
    assert LAB.normalize(local) == verano


def test_cl_convierte_a_santiago():
    moment = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
    assert CL.to_local(moment).hour == 9
    assert CL.format_date(moment) == "15-01-2026"


def test_pack_desconocido_falla_con_error_tipado():
    with pytest.raises(YuntaError) as exc:
        get_pack("xx")
    assert exc.value.code is ErrorCode.UNKNOWN_COUNTRY_PACK
    assert exc.value.http_status == 422
    assert "xx" in exc.value.details["disponibles"] or exc.value.details["code"] == "xx"


def test_registro_es_case_insensitive():
    assert get_pack("LAB") is LAB
    assert get_pack("CL") is CL
