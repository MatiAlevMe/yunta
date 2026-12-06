"""Contrato de extensiones versionado (C24).

Una función externa declara `extension_id`, versión, capacidad y versión de contrato. El
Core solo la registra si la capacidad y el contrato coinciden; la extensión no recibe
escritura directa sobre tablas centrales.
"""

from __future__ import annotations

from pydantic import Field, model_validator

from yunta.contracts.dto import StrictModel
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability, Port

CONTRACT_VERSION = "1.0"

_REQUIRED_METHODS: dict[Capability, tuple[str, ...]] = {
    Capability.OPTIMIZER: ("propose",),
    Capability.PROFILE_AGENT: ("propose_patch",),
    Capability.CHANNEL: ("send",),
    Capability.SOURCE: ("fetch",),
    Capability.VOICE: ("transcribe",),
}


class ExtensionManifest(StrictModel):
    extension_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_.-]{2,63}$")
    version: str = Field(min_length=1)
    capability: Capability
    contract_version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    enabled: bool = False

    @model_validator(mode="after")
    def _versioned(self) -> ExtensionManifest:
        if self.contract_version != CONTRACT_VERSION:
            raise ValueError(f"contract_version debe ser {CONTRACT_VERSION}")
        return self


def validate_manifest(manifest: ExtensionManifest) -> ExtensionManifest:
    if manifest.contract_version != CONTRACT_VERSION:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Versión de contrato de extensión incompatible",
            {"esperada": CONTRACT_VERSION, "recibida": manifest.contract_version},
        )
    return manifest


def assert_port_conforms(port: Port, capability: Capability) -> bool:
    if getattr(port, "capability", None) != capability:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "La capacidad declarada por el manifiesto no coincide con el adaptador",
            {"esperada": capability.value},
        )
    if not callable(getattr(port, "available", None)):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El adaptador no implementa available()")
    if not isinstance(port.available(), bool):
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "available() debe devolver bool")
    missing = [name for name in _REQUIRED_METHODS[capability] if not callable(getattr(port, name, None))]
    if missing:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "El adaptador no implementa el contrato de su capacidad",
            {"faltan": missing, "capability": capability.value},
        )
    return True


def register_extension(registry, manifest: ExtensionManifest, port: Port) -> ExtensionManifest:
    validate_manifest(manifest)
    assert_port_conforms(port, manifest.capability)
    registry.register(manifest.capability, port)
    return manifest
