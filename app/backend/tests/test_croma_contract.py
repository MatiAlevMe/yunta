"""Contrato real de Croma: sobre ``data``, fuentes laborales y degradación segura.

Los casos usan transportes HTTP simulados a partir de la documentación oficial
(https://docs.usecroma.com) para verificar el mapeo. La prueba live es separada
y solo corre con ``CROMA_LIVE_TESTS=1`` y una clave real.
"""

from __future__ import annotations

import httpx
import pytest

from yunta.config import Settings
from yunta.contracts.errors import YuntaError
from yunta.engines.croma_adapter import CromaSourceAdapter


def _settings(tmp_path, *, enabled: bool = True, key: str = "test-key-synthetic") -> Settings:
    return Settings(
        database_path=tmp_path / "demo.sqlite",
        demo_mode=True,
        verify_egress=False,
        egress_url="https://graph.facebook.com/",
        egress_timeout_s=5.0,
        croma_enabled=enabled,
        croma_api_key=key,
        croma_base_url="https://api.croma.run",
    )


def _adapter(tmp_path, handler, **kwargs) -> CromaSourceAdapter:
    return CromaSourceAdapter(
        _settings(tmp_path),
        transport=httpx.MockTransport(handler),
        retry_backoff_seconds=0,
        **kwargs,
    )


def test_articles_search_real_envelope_and_traceability(tmp_path):
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["idempotency"] = request.headers.get("Idempotency-Key")
        seen["body"] = request.content.decode()
        return httpx.Response(
            200,
            headers={
                "X-Request-Id": "req-real-1",
                "X-Cache": "MISS",
                "X-RateLimit-Limit": "1500",
                "X-RateLimit-Remaining": "1499",
            },
            json={
                "data": {
                    "as_of": "2026-12-01T05:12:44Z",
                    "total": 1,
                    "total_is_exact": True,
                    "page": 1,
                    "per_page": 5,
                    "total_pages": 1,
                    "count": 1,
                    "results": [
                        {
                            "norm_id": "207436",
                            "norm_name": "Código del Trabajo",
                            "norm_type": "Código",
                            "part_id": "12345",
                            "position": 88,
                            "level": 1,
                            "kind": "Artículo",
                            "name": "88",
                            "heading": "Capítulo IV JORNADA DE TRABAJO",
                            "text": "La jornada ordinaria de trabajo es la que no exceda de cuarenta horas semanales.",
                            "transitory": False,
                            "repealed": False,
                            "version_date": "2024-04-26",
                        }
                    ],
                }
            },
        )

    adapter = _adapter(tmp_path, handler)
    res = adapter.query_normative("jornada de trabajo", per_page=5)

    assert seen["path"] == "/cl/leychile/articles-search/v1"
    assert seen["idempotency"]
    assert res["status"] == "OK"
    assert res["provider_request_id"] == "req-real-1"
    assert res["cache"] == "MISS"
    assert res["rate_limit"]["remaining"] == "1499"
    assert res["page"]["total"] == 1
    assert res["as_of"] == "2026-12-01T05:12:44+00:00"
    assert res["limitations"] == ["normative_context_only_not_identity_verification"]

    ref = res["references"][0]
    assert ref["title"] == "Código del Trabajo"
    assert ref["reference"] == "Código del Trabajo, Artículo 88"
    assert ref["source"]["reference"] == "LeyChile:207436:12345"
    assert ref["source"]["scope"].startswith("Ley Chile; norm_id=207436")
    assert ref["source"]["data_as_of"] == "2024-04-26T00:00:00+00:00"


def test_norms_search_preserves_official_url(tmp_path):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": {
                    "as_of": "2026-12-01T00:00:00Z",
                    "results": [
                        {
                            "norm_id": "1176603",
                            "name": "Ley 21450",
                            "type": "Ley",
                            "title": "Sobre protección de datos personales",
                            "summary": "Regula la protección y tratamiento de datos personales.",
                            "current_version_date": "2024-12-01",
                            "repealed": False,
                            "official_url": "https://www.bcn.cl/leychile/navegar?idNorma=1176603",
                            "document_url": "https://api.croma.run/files/ley-21450.pdf",
                            "version_kind": "Última Versión",
                        }
                    ],
                }
            },
        )

    res = _adapter(tmp_path, handler).query("leychile_norms", "protección de datos")

    assert res["status"] == "OK"
    ref = res["references"][0]
    assert ref["reference"] == "https://www.bcn.cl/leychile/navegar?idNorma=1176603"
    assert ref["source"]["reference"] == "https://www.bcn.cl/leychile/navegar?idNorma=1176603"
    assert ref["source"]["data_as_of"] == "2024-12-01T00:00:00+00:00"


def test_dt_and_suseso_sources_map_citations(tmp_path):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == "/cl/dt-cl/pronouncements-search/v1":
            return httpx.Response(
                200,
                json={
                    "data": {
                        "as_of": "2026-12-01T00:00:00Z",
                        "results": [
                            {
                                "id": "129643",
                                "type": "dictamen",
                                "title": "ORD.N°388/32",
                                "number": "388/32",
                                "issued_at": "2024-05-20",
                                "summary": "El registro de asistencia debe reflejar la jornada efectiva.",
                                "document_url": "https://api.croma.run/files/dt-129643.pdf",
                                "source_document_url": "https://www.dt.gob.cl/portal/1628/w3-article-129643.html",
                            }
                        ],
                    }
                },
            )
        return httpx.Response(
            200,
            json={
                "data": {
                    "as_of": "2026-12-01T00:00:00Z",
                    "results": [
                        {
                            "id": "758965",
                            "number": "O-01-S-00582-2025",
                            "title": "Dictamen O-01-S-00582-2025",
                            "issued_date": "2025-06-01",
                            "summary": "Cobertura del seguro laboral de la Ley 16.744.",
                            "official_url": "https://www.suseso.cl/758965",
                            "document_url": "https://api.croma.run/files/suseso-758965.pdf",
                        }
                    ],
                }
            },
        )

    adapter = _adapter(tmp_path, handler)
    dt = adapter.query_labor_doctrine("registro de asistencia")
    suseso = adapter.query_social_security_doctrine("ley 16.744 accidente")

    assert calls == [
        "/cl/dt-cl/pronouncements-search/v1",
        "/cl/suseso/dictamenes-search/v1",
    ]
    assert dt["status"] == "OK"
    assert dt["references"][0]["source"]["reference"] == "https://api.croma.run/files/dt-129643.pdf"
    assert "Dirección del Trabajo" in dt["references"][0]["source"]["scope"]
    assert suseso["status"] == "OK"
    assert suseso["references"][0]["source"]["reference"] == "https://www.suseso.cl/758965"


def test_pjud_labor_source_maps_case_law(tmp_path):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": {
                    "as_of": "2026-12-01T00:00:00Z",
                    "results": [
                        {
                            "id": "8283326",
                            "case_number": "123-2025",
                            "ruling_date": "2025-11-01",
                            "court": "Juzgado de Letras del Trabajo de Rancagua",
                            "case_title": "Pérez con Agrícola Demo",
                            "matters": ["JORNADA DE TRABAJO"],
                            "outcome": "ACOGE DEMANDA",
                            "citation": "Pérez con Agrícola Demo, rol 123-2025",
                            "document_url": "https://api.croma.run/files/pjud-8283326.pdf",
                        }
                    ],
                }
            },
        )

    res = _adapter(tmp_path, handler).query_labor_jurisprudence("jornada agrícola")

    assert res["status"] == "OK"
    ref = res["references"][0]
    assert ref["title"] == "Pérez con Agrícola Demo"
    assert ref["reference"] == "Pérez con Agrícola Demo, rol 123-2025"
    assert "Poder Judicial" in ref["source"]["scope"]


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [(401, "UNAVAILABLE"), (403, "UNAVAILABLE"), (402, "UNAVAILABLE"), (429, "RATE_LIMITED"), (500, "UNAVAILABLE")],
)
def test_http_errors_degrade_without_inventing_evidence(tmp_path, status_code, expected):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"error": {"type": "x", "code": "y", "message": "z"}})

    res = _adapter(tmp_path, handler, max_attempts=1).query_normative("descanso")

    assert res["status"] == expected
    assert res["references"] == []
    assert res["http_status"] == status_code
    assert "normative_context_only_not_identity_verification" in res["limitations"]


def test_retry_is_bounded_and_reported(tmp_path):
    attempts: list[int] = []

    def handler(_: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(502, json={"error": {"type": "upstream_error", "code": "bcn_upstream"}})

    res = _adapter(tmp_path, handler, max_attempts=2).query_normative("jornada")

    assert len(attempts) == 2
    assert res["attempts"] == 2
    assert res["status"] == "UNAVAILABLE"
    assert "provider_http_502" in res["limitations"]


def test_invalid_json_and_empty_results_are_explicit(tmp_path):
    invalid = _adapter(tmp_path, lambda _: httpx.Response(200, text="<html>no json</html>"))
    assert invalid.query_normative("jornada")["status"] == "SCHEMA_ERROR"
    assert invalid.query_normative("jornada")["limitations"][0] == "invalid_json"

    empty = _adapter(
        tmp_path,
        lambda _: httpx.Response(200, json={"data": {"as_of": "2026-12-01T00:00:00Z", "results": []}}),
    )
    res = empty.query_normative("consulta sin coincidencias")
    assert res["status"] == "NO_RESULTS"
    assert res["references"] == []
    assert "no_normative_matches" in res["limitations"]


def test_repealed_and_missing_as_of_are_flagged(tmp_path):
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "norm_id": "1",
                        "norm_name": "Norma derogada",
                        "part_id": "9",
                        "kind": "Artículo",
                        "name": "1",
                        "text": "Texto histórico.",
                        "repealed": True,
                    }
                ]
            },
        )

    res = _adapter(tmp_path, handler).query_normative("norma histórica")

    assert res["status"] == "OK"
    assert "contains_repealed_reference" in res["limitations"]
    assert "provider_as_of_missing_used_retrieval_time" in res["limitations"]


def test_pii_and_unsupported_inputs_are_rejected_before_network(tmp_path):
    calls: list[int] = []

    def handler(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200, json={"data": {"results": []}})

    adapter = _adapter(tmp_path, handler)
    with pytest.raises(YuntaError) as pii:
        adapter.query_normative("revisar rut 12.345.678-9")
    assert pii.value.details["reason_code"] == "PII_BLOCKED"
    with pytest.raises(YuntaError) as source:
        adapter.query("registro-civil", "persona")
    assert source.value.details["reason_code"] == "UNSUPPORTED_CROMA_SOURCE"
    with pytest.raises(YuntaError) as jurisdiction:
        adapter.query_normative("jornada", jurisdiction="ar")
    assert jurisdiction.value.details["reason_code"] == "UNSUPPORTED_JURISDICTION"
    assert calls == []


def test_disabled_provider_is_fail_closed(tmp_path):
    adapter = CromaSourceAdapter(
        _settings(tmp_path, enabled=False, key=""),
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"data": {"results": []}})),
    )
    assert adapter.available() is False
    with pytest.raises(YuntaError) as exc:
        adapter.query_normative("jornada")
    assert exc.value.code.value == "PROVIDER_UNAVAILABLE"


def test_capability_report_separates_configured_from_live_tested(tmp_path):
    adapter = _adapter(
        tmp_path,
        lambda _: httpx.Response(
            200,
            json={
                "data": {
                    "as_of": "2026-12-01T00:00:00Z",
                    "results": [
                        {
                            "norm_id": "207436",
                            "norm_name": "Código del Trabajo",
                            "part_id": "1",
                            "kind": "Artículo",
                            "name": "1",
                            "text": "Texto.",
                        }
                    ],
                }
            },
        ),
    )
    report = adapter.capability_report(verify_provider=True)
    assert report["configured"] is True
    assert report["probe_executed"] is True
    assert report["live_tested"] is True
    assert report["probe_status"] == "OK"
    assert "leychile_articles" in report["sources"]
    assert "dt_pronouncements" in report["sources"]
