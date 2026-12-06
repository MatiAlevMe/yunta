"""Catálogo único de preguntas de evaluación bilateral F10 por hechos (es/ht).

Fuente de verdad para el agente de interpretación, el Pasaporte y los clientes. Las preguntas se
formulan sobre hechos verificables de la jornada; nunca producen puntajes globales ni listas negras.
"""

from __future__ import annotations

from typing import Any

EVALUATION_ANSWER_VALUES: tuple[str, ...] = ("SI", "NO", "NO_APLICA", "NO_SE", "PREFIERO_NO_RESPONDER")

# Respuestas que cuentan en el denominador de agregados (NA/NS/silencio no cuentan, spec F10 E04).
COUNTED_ANSWERS: frozenset[str] = frozenset({"SI", "NO"})

# Pregunta del contratista cuya respuesta SI es el único antecedente de reconvocatoria positiva.
REINVITE_QUESTION_KEY = "volveria_a_convocar"

_QUESTIONS: dict[str, tuple[dict[str, str], ...]] = {
    "WORKER_TO_CONTRACTOR": (
        {"key": "cumplio_pago", "es": "¿Te pagaron lo acordado?", "ht": "Èske yo peye w sa yo te dakò?"},
        {"key": "cumplio_horario", "es": "¿Se respetaron los horarios?", "ht": "Èske yo respekte orè yo?"},
        {"key": "transporte_cumplido", "es": "¿Se cumplió el transporte prometido?", "ht": "Èske yo respekte transpò a?"},
        {"key": "condiciones_informadas", "es": "¿El trabajo fue como te contaron?", "ht": "Èske travay la te tankou yo te di?"},
        {"key": "servicios_basicos", "es": "¿Había baños y agua?", "ht": "Èske te gen twalèt ak dlo?"},
        {"key": "buen_trato", "es": "¿Recibiste buen trato?", "ht": "Èske yo trete w byen?"},
    ),
    "CONTRACTOR_TO_WORKER": (
        {"key": "actividad_realizada", "es": "¿Realizó la actividad acordada?", "ht": "Èske li fè aktivite yo te dakò a?"},
        {"key": "competencia_observada", "es": "¿Se observó la competencia declarada?", "ht": "Èske yo wè konpetans li te deklare a?"},
        {"key": REINVITE_QUESTION_KEY, "es": "¿Volverías a convocarlo?", "ht": "Èske w ta rele li ankò?"},
    ),
}


def questions_for(direction: str) -> tuple[dict[str, str], ...]:
    if direction not in _QUESTIONS:
        raise ValueError(f"Dirección de evaluación inválida: {direction}")
    return _QUESTIONS[direction]


def question_keys(direction: str) -> tuple[str, ...]:
    return tuple(item["key"] for item in questions_for(direction))


def catalog() -> dict[str, Any]:
    return {
        "answers": list(EVALUATION_ANSWER_VALUES),
        "counted_answers": sorted(COUNTED_ANSWERS),
        "directions": {direction: [dict(q) for q in items] for direction, items in _QUESTIONS.items()},
    }
