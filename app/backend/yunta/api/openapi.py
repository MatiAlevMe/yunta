"""OpenAPI del Core: IDs de operación únicos, auth documentada y rutas futuras separadas (C19)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from yunta.contracts.extensions import CONTRACT_VERSION

DEMO_SECURITY_SCHEME = "DemoAccess"
COOKIE_SECURITY_SCHEME = "CookieSession"
FUTURE_TAG = "future"

FUTURE_FUNCTIONS = (
    "optimizer.propose",
    "profile.interview",
    "trust.evidence",
    "proof.bilateral",
    "evaluation.submit",
    "export.csv",
    "what_if.scenario",
    "simulation.impact",
)


def build_openapi(app: FastAPI) -> dict[str, Any]:
    if app.openapi_schema is not None:
        return app.openapi_schema

    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=(
            "Core del MVP de coordinación de cupos. Las operaciones disponibles se enumeran bajo "
            f"`/api` (contrato {CONTRACT_VERSION}). Las mutaciones requieren el rol correspondiente."
        ),
        routes=app.routes,
    )
    components = schema.setdefault("components", {})
    components.setdefault("securitySchemes", {})[DEMO_SECURITY_SCHEME] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-Demo-Access",
        "description": "Código de acceso de demo (D16). Fallback oculto; no es autenticación de producción.",
    }
    components["securitySchemes"][COOKIE_SECURITY_SCHEME] = {
        "type": "apiKey",
        "in": "cookie",
        "name": "yunta_session",
        "description": "Sesión demo con cookie HttpOnly creada por /api/auth/login (ADR 0006).",
    }
    for path, operation in schema.get("paths", {}).items():
        if path.endswith("/salud") or path.endswith("/ready") or path.endswith("/webhooks/whatsapp"):
            continue
        if path.endswith("/auth/login"):
            continue
        for method in operation.values():
            if isinstance(method, dict) and "operationId" in method:
                method.setdefault(
                    "security",
                    [{COOKIE_SECURITY_SCHEME: []}, {DEMO_SECURITY_SCHEME: []}],
                )
    schema.setdefault("x-future-routes", {"tag": FUTURE_TAG, "functions": list(FUTURE_FUNCTIONS)})
    app.openapi_schema = schema
    return schema


def operation_ids(schema: dict[str, Any]) -> list[str]:
    identifiers: list[str] = []
    for path in schema.get("paths", {}).values():
        for method in path.values():
            if isinstance(method, dict) and "operationId" in method:
                identifiers.append(method["operationId"])
    return identifiers
