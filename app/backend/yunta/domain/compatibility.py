"""Compatibilidad explicable, sin inferir datos (F05 y C13).

La ausencia se trata como desconocida. Una skill desconocida no se supone cumplida ni
rechazada: exige aclaración. No se usan atributos protegidos ni preferencias como filtro
duro.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

# Catálogo mínimo de demo; en F05/F09 se reemplaza por `skill_catalog` aprobado.
KNOWN_SKILLS: frozenset[str] = frozenset(
    {"PODA", "COSECHA", "RIEGO", "TRANSPORTE", "SUPERVISION", "MANTENCION"}
)


class CompatibilityStatus(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    INELIGIBLE = "INELIGIBLE"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"


@dataclass(frozen=True)
class CompatibilityResult:
    status: CompatibilityStatus
    reasons: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    details: dict[str, object] = field(default_factory=dict)

    @property
    def eligible(self) -> bool:
        return self.status is CompatibilityStatus.ELIGIBLE


def evaluate(
    *,
    worker_skills: list[str] | tuple[str, ...],
    required_skills: list[str] | tuple[str, ...],
    worker_profile_version: int,
    expected_profile_version: int | None = None,
    faena_version: int = 1,
    expected_faena_version: int | None = None,
    catalog_version: str = "demo-v1",
) -> CompatibilityResult:
    reasons: list[str] = []

    if expected_profile_version is not None and worker_profile_version != expected_profile_version:
        return CompatibilityResult(
            CompatibilityStatus.NEEDS_CLARIFICATION,
            reasons=("STALE_PROFILE",),
            missing_fields=("profile_version",),
            details={"actual": worker_profile_version, "esperado": expected_profile_version},
        )
    if expected_faena_version is not None and faena_version != expected_faena_version:
        return CompatibilityResult(
            CompatibilityStatus.NEEDS_CLARIFICATION,
            reasons=("STALE_FAENA",),
            missing_fields=("faena_version",),
            details={"actual": faena_version, "esperado": expected_faena_version},
        )

    declared = {str(skill).strip().upper() for skill in worker_skills}
    required = [str(skill).strip().upper() for skill in required_skills]

    unknown = [skill for skill in required if skill not in KNOWN_SKILLS]
    if unknown:
        reasons.append("UNKNOWN_SKILL")
        return CompatibilityResult(
            CompatibilityStatus.NEEDS_CLARIFICATION,
            reasons=tuple(reasons),
            missing_fields=tuple(unknown),
            details={"catalog_version": catalog_version},
        )

    missing = [skill for skill in required if skill not in declared]
    if missing:
        return CompatibilityResult(
            CompatibilityStatus.INELIGIBLE,
            reasons=("MISSING_SKILL",),
            missing_fields=tuple(missing),
        )

    return CompatibilityResult(CompatibilityStatus.ELIGIBLE)
