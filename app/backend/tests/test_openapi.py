"""C19/C24 — OpenAPI real, rutas futuras separadas y conformidad de extensiones."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from yunta import main
from yunta.api.openapi import FUTURE_FUNCTIONS, operation_ids
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.extensions import (
    CONTRACT_VERSION,
    ExtensionManifest,
    assert_port_conforms,
    register_extension,
    validate_manifest,
)
from yunta.contracts.ports import Capability
from yunta.integrations.registry import PortRegistry
from examples.example_extension import MANIFEST, ExampleOptimizer


def manifest_for(capability: Capability, extension_id: str = "example.probe") -> ExtensionManifest:
    return ExtensionManifest(
        extension_id=extension_id,
        version="1.0.0",
        capability=capability,
        contract_version=CONTRACT_VERSION,
        description="prueba de conformidad",
    )


def test_c19_openapi_es_json_valido_y_operation_ids_unicos():
    with TestClient(main.app) as client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.")
    identifiers = operation_ids(schema)
    assert len(identifiers) == len(set(identifiers))
    assert {"accept_assignment", "get_dashboard", "get_capabilities"} <= set(identifiers)
    assert {"issue_proof_challenge", "validate_proof_challenge", "revoke_proof_challenge"} <= set(identifiers)
    assert "transport_options" in schema["components"]["schemas"]["FaenaCreate"]["properties"]
    assert "OperationalDashboard" in schema["components"]["schemas"]


def test_c19_auth_documentada_y_rutas_futuras_separadas():
    with TestClient(main.app) as client:
        schema = client.get("/openapi.json").json()
    schemes = schema["components"]["securitySchemes"]
    assert schemes["DemoAccess"]["in"] == "header"
    assert schemes["DemoAccess"]["name"] == "X-Demo-Access"
    assert schemes["CookieSession"]["in"] == "cookie"
    assert schemes["CookieSession"]["name"] == "yunta_session"
    operation = schema["paths"]["/api/dashboard"]["get"]
    assert operation["security"] == [{"CookieSession": []}, {"DemoAccess": []}]
    assert schema["paths"]["/api/auth/login"]["post"].get("security") is None
    assert schema["x-future-routes"]["functions"] == list(FUTURE_FUNCTIONS)
    assert "/api/optimizer/propose" not in schema["paths"]


def test_c19_salud_no_expone_secretos():
    with TestClient(main.app) as client:
        body = client.get("/api/salud").json()
    text = str(body).lower()
    for forbidden in ("token", "password", "secret", "api_key", "authorization"):
        assert forbidden not in text


def test_c24_ejemplo_externo_se_registra_sin_tocar_tablas():
    registry = PortRegistry()
    manifest = register_extension(registry, MANIFEST, ExampleOptimizer())
    assert manifest.extension_id == "example.optimizer"
    assert registry.available(Capability.OPTIMIZER) is True
    result = registry.call(Capability.OPTIMIZER, "propose", {"hash": "h"}, expected=dict)
    assert result["solver_status"] == "FEASIBLE"
    assert result["snapshot_hash"] == "h"
    assert registry.available(Capability.CHANNEL) is False


class WrongCapability:
    capability = Capability.SOURCE

    def available(self) -> bool:
        return True

    def fetch(self, reference):
        return {"reference": reference}


def test_c24_rechaza_capacidad_incorrecta():
    with pytest.raises(YuntaError) as exc:
        register_extension(PortRegistry(), manifest_for(Capability.OPTIMIZER), WrongCapability())
    assert exc.value.code is ErrorCode.VALIDATION_ERROR


class MissingMethod:
    capability = Capability.SOURCE

    def available(self) -> bool:
        return True


def test_c24_rechaza_adaptador_sin_metodo():
    with pytest.raises(YuntaError) as exc:
        assert_port_conforms(MissingMethod(), Capability.SOURCE)
    assert exc.value.details["faltan"] == ["fetch"]


class NonBoolAvailable:
    capability = Capability.SOURCE

    def available(self):
        return "sí"

    def fetch(self, reference):
        return {}


def test_c24_rechaza_available_no_booleano():
    with pytest.raises(YuntaError):
        assert_port_conforms(NonBoolAvailable(), Capability.SOURCE)


def test_c24_version_de_contrato_incompatible():
    with pytest.raises(ValidationError):
        ExtensionManifest(
            extension_id="example.optimizer",
            version="1.0.0",
            capability=Capability.OPTIMIZER,
            contract_version="0.9",
            description="viejo",
        )

    manifest = manifest_for(Capability.OPTIMIZER).model_copy(update={"contract_version": "0.9"})
    with pytest.raises(YuntaError) as exc:
        validate_manifest(manifest)
    assert exc.value.code is ErrorCode.VALIDATION_ERROR
