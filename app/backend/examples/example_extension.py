"""Ejemplo ejecutable de extensión (C24).

No escribe tablas centrales ni reserva cupos: solo implementa el puerto del optimizador
sobre un snapshot. Se usa en la suite de conformidad.
"""

from __future__ import annotations

from typing import Any

from yunta.contracts.extensions import CONTRACT_VERSION, ExtensionManifest
from yunta.contracts.ports import Capability


class ExampleOptimizer:
    capability = Capability.OPTIMIZER

    def available(self) -> bool:
        return True

    def propose(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        return {
            "solver_status": "FEASIBLE",
            "proposals": [],
            "unfilled": [],
            "snapshot_hash": snapshot.get("hash"),
            "solver_version": "example-1.0",
        }


MANIFEST = ExtensionManifest(
    extension_id="example.optimizer",
    version="1.0.0",
    capability=Capability.OPTIMIZER,
    contract_version=CONTRACT_VERSION,
    description="Ejemplo de optimizador externo que no muta estado",
    enabled=False,
)
