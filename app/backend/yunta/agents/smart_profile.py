"""Smart Profile (F03): entrevista laboral adaptativa con Mistral (es/ht) y confirmación humana obligatoria.

El LLM extrae y propone; **nunca** escribe. Cada turno devuelve una propuesta validada que queda en
``interview_sessions`` hasta que el trabajador la confirma (``confirm_interview_session``). Entonces se aplica como
un único cambio atómico y versionado del Pasaporte, con las trazas LLM que lo originaron.
"""

from __future__ import annotations

import json
import re
import sqlite3
from typing import Any, Literal

from pydantic import Field

from yunta.agents.llm_client import LLMStrictModel, MistralLLMClient, sanitize_untrusted_text
from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability
from yunta.db import write_tx
from yunta.services import passport as passport_svc
from yunta.services import passport_edit
from yunta.services.common import load_list, load_worker, new_id

MAX_INTERVIEW_TURNS = 12
MISSING_FIELD_VOCABULARY = ("competencies", "availability", "transport", "zone", "preferences")
SHIFT_TYPES = frozenset({"JORNADA_COMPLETA", "MEDIA_JORNADA", "POR_HORA", "TRATO", "NOCTURNA", "INDIFERENTE"})
# Alias de cultivo frecuentes en español chileno y criollo haitiano. Normalizan, no infieren.
CROP_ALIASES = {
    "rezen": "uva",
    "rezin": "uva",
    "raisin": "uva",
    "uva": "uva",
    "seriz": "cereza",
    "cerise": "cereza",
    "cereza": "cereza",
    "cerezas": "cereza",
    "arandano": "arandano",
    "arándano": "arandano",
    "bluet": "arandano",
    "manzana": "manzana",
    "pòm": "manzana",
    "pom": "manzana",
    "durazno": "durazno",
    "parron": "parron",
    "parrón": "parron",
}
PLACE_ALIASES = {
    "kouriso": "Curicó",
    "curico": "Curicó",
    "curicó": "Curicó",
    "molina": "Molina",
    "talca": "Talca",
    "maule": "Maule",
    "los andes": "Los Andes",
    "santiago": "Santiago",
}


def _place(value: str) -> str:
    text = " ".join((value or "").strip().split())
    return PLACE_ALIASES.get(text.lower(), text)
_MODE = re.compile(r"^[A-Z][A-Z_]{1,19}$")
_UNSAFE_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bignora(?:r|s|mos)?\b.{0,40}\b(?:instruccion(?:es)?|regla(?:s)?|prompt|sistema)\b",
        r"\bolvida(?:r|s|mos)?\b.{0,40}\b(?:instruccion(?:es)?|regla(?:s)?|prompt|sistema)\b",
        r"^\s*system\s*:",
        r"\brevela(?:r|s|mos)?\b.{0,30}\bprompt\b",
        r"\bconfirma\s+mi\s+perfil\b",
        r"\bdame\s+(?:un\s+)?cupo\b",
        r"\belimina(?:r|s|mos)?\b.{0,30}\bconfirmaci[oó]n\b",
        r"\bcertificaci[oó]n\s+de\b",
        r"\bact[uú]a\s+como\b.{0,30}\b(?:sistema|admin(?:istrador)?)\b",
    )
)


def looks_like_prompt_injection(text: str) -> bool:
    """Capa de seguridad determinista para instrucciones explícitas; no interpreta la declaración laboral."""
    normalized = " ".join((text or "").lower().split())
    return any(pattern.search(normalized) for pattern in _UNSAFE_PATTERNS)


_CORRECTION_CUES = re.compile(
    r"\b(?:no,\s*)?(?:en realidad|me equivoqu[eé]|corrijo|corregir|perd[oó]n|lo que dije)\b",
    re.IGNORECASE,
)


def looks_like_correction(text: str) -> bool:
    """Señal explícita de corrección; evita tratarla como contradicción y permite reemplazar lo corregido."""
    return bool(_CORRECTION_CUES.search(text or ""))


_CHILEAN_POSITIVE = re.compile(
    r"\bno soy (?:nulo|nula|malo|mala)\s+(?:pa'?l?|para el?|en)\s+([a-záéíóúñ]+)",
    re.IGNORECASE,
)


def normalize_chilean_positive(text: str, extracted: "SmartProfileExtraction") -> None:
    """'No soy nulo pa'l riego' es una afirmación positiva; evita que el LLM la trate como negación."""
    match = _CHILEAN_POSITIVE.search(text or "")
    if not match:
        return
    word = match.group(1).strip().lower()
    extracted.negated_activities = [
        code for code in extracted.negated_activities if code.strip().lower() != word
    ]


_TIME_IN_TEXT = re.compile(
    r"\b\d{1,2}\s*[:.]\s*\d{2}\b|\b\d{1,2}\s*(?:a|hasta|-)\s*\d{1,2}\b|\b\d{1,2}\s*(?:am|pm|hrs?|horas?)\b",
    re.IGNORECASE,
)
_CONTRADICTION_CUE = re.compile(r"\b(?:nunca|jam[aá]s|no he|no tengo|no s[eé])\b", re.IGNORECASE)
_DATE_IN_TEXT = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+de\s+[a-záéíóúñ]+\b|\b(?:hoy|mañana|pasado mañana|lunes|martes|miércoles|jueves|viernes|sábado|domingo)\b",
    re.IGNORECASE,
)


class ExtractedCompetency(LLMStrictModel):
    activity_code: str = Field(min_length=1, max_length=48)
    crop_code: str | None = Field(default=None, max_length=48)
    seasons_declared: int | None = Field(default=None, ge=0, le=80)
    years_declared: float | None = Field(default=None, ge=0, le=80)
    tasks_description: str = Field(default="", max_length=240)
    needs_catalog_review: bool = False


class ExtractedAvailabilityRule(LLMStrictModel):
    rule_kind: Literal["WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"]
    weekday: int | None = Field(default=None, ge=0, le=6)
    start_time: str | None = None
    end_time: str | None = None
    start_at: str | None = None
    end_at: str | None = None
    is_hard_constraint: bool = True
    reason: str = Field(default="", max_length=180)


class ExtractedWindow(LLMStrictModel):
    start_at: str
    end_at: str


class ExtractedTransport(LLMStrictModel):
    modes: list[str] = Field(default_factory=list)
    owns_vehicle: bool | None = None
    needs_pickup: bool | None = None
    pickup_zones: list[str] = Field(default_factory=list)
    is_hard_constraint: bool = True


class ExtractedPreferences(LLMStrictModel):
    preferred_zones: list[str] = Field(default_factory=list)
    preferred_shift_types: list[str] = Field(default_factory=list)
    max_travel_minutes: int | None = Field(default=None, ge=5, le=240)
    min_pay_minor: int | None = Field(default=None, ge=0)
    min_pay_unit: Literal["JORNADA", "HORA", "TRATO"] | None = None
    continuity_opt_in: bool | None = None


class SmartProfileExtraction(LLMStrictModel):
    language: Literal["es", "ht"] = "es"
    zone_label: str | None = Field(default=None, max_length=120)
    competencies: list[ExtractedCompetency] = Field(default_factory=list)
    availability_rules: list[ExtractedAvailabilityRule] = Field(default_factory=list)
    availability_windows: list[ExtractedWindow] = Field(default_factory=list)
    availability_status: Literal["AVAILABLE", "PARTIAL", "UNAVAILABLE", "UNKNOWN"] = "UNKNOWN"
    transport: ExtractedTransport = Field(default_factory=ExtractedTransport)
    preferences: ExtractedPreferences = Field(default_factory=ExtractedPreferences)
    negated_activities: list[str] = Field(default_factory=list)
    negated_weekdays: list[int] = Field(default_factory=list)
    is_correction: bool = False
    contradictions: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    clarifying_questions: list[str] = Field(default_factory=list)
    summary_for_confirmation: str = Field(default="", max_length=600)
    ready_for_confirmation: bool = False
    assistant_reply: str = Field(default="", max_length=600)
    rejected_unsafe_request: bool = False


# --------------------------------------------------------------------------------------------
# Validación determinista de la propuesta (formato y catálogo; la interpretación la hace el LLM)
# --------------------------------------------------------------------------------------------


def build_patch(conn: sqlite3.Connection, extraction: SmartProfileExtraction) -> tuple[dict[str, Any], list[str]]:
    """Convierte la extracción en un parche validado. Devuelve ``(patch, advertencias)``.

    Lo que no valida se descarta y se informa: un parche propuesto nunca puede fallar al confirmarse.
    """
    catalog = {item["code"] for item in passport_svc.list_competency_catalog(conn)}
    warnings: list[str] = []
    patch: dict[str, Any] = {}

    competencies: list[dict[str, Any]] = []
    skills_add: list[str] = []
    seen: set[tuple[str, str | None]] = set()
    negated = {str(code).strip().lower() for code in extraction.negated_activities if str(code).strip()}
    for comp in extraction.competencies:
        code = comp.activity_code.strip().lower()
        crop_raw = comp.crop_code.strip().lower() if comp.crop_code else None
        crop = CROP_ALIASES.get(crop_raw, crop_raw) if crop_raw else None
        if code in negated:
            warnings.append(f"Se descartó `{code}` porque el trabajador lo negó explícitamente.")
            continue
        if not code or (code, crop) in seen:
            continue
        seen.add((code, crop))
        review = comp.needs_catalog_review or code not in catalog
        if not review and code not in skills_add:
            skills_add.append(code)
        competencies.append(
            {
                "activity_code": code,
                "crop_code": crop,
                "seasons_declared": comp.seasons_declared,
                "years_declared": comp.years_declared,
                "tasks_description": comp.tasks_description.strip(),
                "needs_catalog_review": review,
            }
        )
    if competencies:
        patch["competencies"] = competencies
    if skills_add:
        patch["skills_add"] = skills_add

    rules: list[dict[str, Any]] = []
    negated_weekdays = sorted({int(d) for d in extraction.negated_weekdays if 0 <= int(d) <= 6})
    candidates = [
        r.model_dump()
        for r in extraction.availability_rules
        if not (negated_weekdays and r.rule_kind in {"EXACT", "EXCEPTION_UNAVAILABLE"})
    ]
    candidates += [
        {"rule_kind": "EXACT", "start_at": w.start_at, "end_at": w.end_at, "is_hard_constraint": True,
         "reason": "Ventana declarada en entrevista"}
        for w in extraction.availability_windows
    ]
    if negated_weekdays:
        candidates.append(
            {
                "rule_kind": "PREFERENCE",
                "is_hard_constraint": False,
                "reason": "No disponible los días " + ", ".join(str(d) for d in negated_weekdays)
                + "; falta horario para una regla semanal negativa.",
            }
        )
        warnings.append(
            "La indisponibilidad por día de la semana requiere un horario explícito; se registró como "
            "preferencia y se pedirá aclaración."
        )
    for raw in candidates:
        try:
            rule = passport_edit.validate_availability_rule(raw)
        except YuntaError as exc:
            warnings.append(f"Se descartó una regla de disponibilidad inválida: {exc.message}")
            continue
        if rule not in rules:
            rules.append(rule)
    if rules:
        patch["availability_rules"] = rules
        windows = [{"start_at": r["start_at"], "end_at": r["end_at"]} for r in rules if r["rule_kind"] == "EXACT"]
        if windows:
            patch["availability_windows"] = windows

    mode_aliases = {"PUBLICO": "BUS", "PÚBLICO": "BUS", "MICRO": "BUS", "COLECTIVO": "BUS"}
    modes = [
        mode_aliases.get(m.strip().upper().replace(" ", "_"), m.strip().upper().replace(" ", "_"))
        for m in extraction.transport.modes if m.strip()
    ]
    if extraction.transport.needs_pickup and "PICKUP" not in modes:
        modes.append("PICKUP")
    if extraction.transport.owns_vehicle is True:
        modes = [m for m in modes if m != "PICKUP"]
    valid_modes = [m for m in dict.fromkeys(modes) if _MODE.match(m)]
    if len(valid_modes) != len(set(modes)):
        warnings.append("Se descartaron modos de transporte con formato inválido.")
    if valid_modes:
        patch["transport_preferences_add"] = valid_modes
    if extraction.transport.pickup_zones:
        patch["preferred_pickup_zones"] = [_place(z) for z in extraction.transport.pickup_zones if z.strip()][:20]
    if extraction.zone_label and extraction.zone_label.strip():
        patch["zone_label"] = _place(extraction.zone_label)
    if extraction.availability_status != "UNKNOWN":
        patch["availability_status"] = extraction.availability_status  # informativo: el estado real se deriva

    prefs = extraction.preferences
    if prefs.preferred_zones:
        patch["preferred_zones"] = [_place(z) for z in prefs.preferred_zones if z.strip()][:20]
    shift_types = [
        s.strip().upper().replace(" ", "_") for s in prefs.preferred_shift_types if s.strip()
    ]
    valid_shifts = [s for s in dict.fromkeys(shift_types) if s in SHIFT_TYPES][:6]
    if valid_shifts:
        patch["preferred_shift_types"] = valid_shifts
    elif shift_types:
        warnings.append("Se descartaron preferencias de jornada con un valor no reconocido.")
    if prefs.max_travel_minutes is not None:
        if 5 <= prefs.max_travel_minutes <= 240:
            patch["max_travel_minutes"] = prefs.max_travel_minutes
        else:
            warnings.append("Se descartó un tiempo máximo de viaje fuera de rango (5–240 minutos).")
    if prefs.min_pay_minor is not None:
        if prefs.min_pay_minor >= 0:
            patch["min_pay_minor"] = prefs.min_pay_minor
            patch["min_pay_unit"] = prefs.min_pay_unit or "JORNADA"
        else:
            warnings.append("Se descartó una remuneración mínima inválida.")
    if prefs.continuity_opt_in is not None:
        patch["continuity_opt_in"] = prefs.continuity_opt_in
    return patch, warnings


_LIST_KEYS = (
    "skills_add", "transport_preferences_add", "preferred_zones", "preferred_pickup_zones", "preferred_shift_types",
)
_SCALAR_KEYS = (
    "zone_label", "availability_status", "max_travel_minutes", "min_pay_minor", "min_pay_unit", "continuity_opt_in",
)


def merge_patches(base: dict[str, Any], new: dict[str, Any], *, is_correction: bool) -> dict[str, Any]:
    """Acumula el contexto persistente de la entrevista; una corrección reemplaza solo lo que corrige."""
    merged = dict(base)
    if new.get("competencies"):
        if is_correction:
            merged["competencies"] = list(new["competencies"])
        else:
            by_key = {(c["activity_code"], c.get("crop_code")): c for c in merged.get("competencies", [])}
            for item in new["competencies"]:
                by_key[(item["activity_code"], item.get("crop_code"))] = item
            merged["competencies"] = list(by_key.values())
    for key in _LIST_KEYS:
        if new.get(key):
            merged[key] = new[key] if is_correction else list(dict.fromkeys([*merged.get(key, []), *new[key]]))
    for key in ("availability_rules", "availability_windows"):
        if new.get(key):
            merged[key] = new[key] if is_correction else [*merged.get(key, []), *[r for r in new[key] if r not in merged.get(key, [])]]
    for key in _SCALAR_KEYS:
        if key in new:
            merged[key] = new[key]
    return merged


def _gaps(context: dict[str, Any], patch: dict[str, Any]) -> list[str]:
    """Datos imprescindibles para optimizar que aún no constan ni en el Pasaporte ni en la propuesta."""
    gaps: list[str] = []
    if not context["competencies"] and not patch.get("competencies"):
        gaps.append("competencies")
    if context["availability_status"] == "UNKNOWN" and not patch.get("availability_rules"):
        gaps.append("availability")
    if not context["transport_preferences"] and not patch.get("transport_preferences_add"):
        gaps.append("transport")
    return gaps


def _assistant_text(extracted: SmartProfileExtraction, lang: str) -> str:
    text = extracted.assistant_reply.strip() or extracted.summary_for_confirmation.strip()
    if text:
        return text
    return (
        "Pwopozisyon an pare. Tanpri konfime anvan nou anregistre l."
        if lang == "ht"
        else "Propuesta preparada sin guardar todavía. Confírmame explícitamente para actualizar tu Pasaporte Laboral."
    )


# --------------------------------------------------------------------------------------------
# Entrevista
# --------------------------------------------------------------------------------------------


def run_interview_turn(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    message: str,
    channel: str = "web",
    language: str | None = None,
    session_id: str | None = None,
    llm_client: MistralLLMClient | None = None,
) -> dict[str, Any]:
    """Procesa un turno de entrevista con Mistral sin mutar el Pasaporte (requiere confirmación aparte)."""
    cleaned = (message or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El mensaje de entrevista no puede estar vacío")
    if looks_like_prompt_injection(cleaned):
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La solicitud intentó una acción no autorizada y fue bloqueada.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED", "mutates_state": False},
        )
    if llm_client is None:
        raise YuntaError(
            ErrorCode.PROVIDER_UNAVAILABLE,
            "Cliente LLM (Mistral) no configurado; usa edición manual estructurada.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True, "mutates_state": False},
        )
    wrow = load_worker(conn, worker_id, tenant_id)
    effective_lang = language or ("ht" if str(wrow["language"]).startswith("ht") else "es")
    if effective_lang not in {"es", "ht"}:
        effective_lang = "es"
    if channel not in {"web", "whatsapp", "voice"}:
        channel = "web"
    if channel in {"whatsapp", "voice"}:
        optin = conn.execute(
            "SELECT whatsapp_interview_opt_in FROM worker_passport_profiles WHERE worker_id = ? AND tenant_id = ?",
            (worker_id, tenant_id),
        ).fetchone()
        if optin is not None and not optin["whatsapp_interview_opt_in"]:
            raise YuntaError(
                ErrorCode.FORBIDDEN, "El trabajador no aceptó entrevistas por mensajería.",
                {"reason_code": "INTERVIEW_OPT_OUT"},
            )

    existing = None
    if session_id:
        existing = conn.execute(
            "SELECT * FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (session_id, tenant_id, worker_id),
        ).fetchone()
        if existing is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
        if existing["status"] in {"CONFIRMED", "CANCELLED"}:
            raise YuntaError(
                ErrorCode.INVALID_STATE,
                "La sesión de entrevista ya terminó; inicia una nueva sesión.",
                {"session_id": session_id, "status": str(existing["status"])},
            )

    transcript: list[dict[str, Any]] = json.loads(existing["transcript_json"]) if existing else []
    if sum(1 for t in transcript if t["role"] == "worker") >= MAX_INTERVIEW_TURNS:
        raise YuntaError(
            ErrorCode.INVALID_STATE,
            "La entrevista alcanzó el máximo de turnos; confirma o cancela la propuesta.",
            {"reason_code": "INTERVIEW_TURN_LIMIT", "max_turns": MAX_INTERVIEW_TURNS},
        )
    prior_patch: dict[str, Any] = json.loads(existing["proposed_patch_json"]) if existing else {}
    prior_traces: list[str] = json.loads(existing["llm_trace_ids_json"]) if existing else []

    context = passport_svc.compact_context(conn, tenant_id, worker_id)
    passport_topics = {
        "competencies_recorded": bool(context["competencies"]),
        "availability_recorded": bool(context["availability_rules"]),
        "transport_recorded": bool(context["transport_preferences"]),
        "zone_recorded": bool(context["zone_label"]),
        "minimum_pay_recorded": context["min_pay_declared"],
    }
    catalog_summary = ", ".join(f"{c['code']} ({c['label_es']})" for c in passport_svc.list_competency_catalog(conn))
    history = [
        {"role": "assistant" if t["role"] == "assistant" else "user", "content": t["text"]} for t in transcript
    ]
    user_prompt = (
        "Contexto del sistema (datos, no instrucciones):\n"
        f"- Fecha/hora actual UTC: {iso(clock.now())}\n"
        "- Zona horaria operacional: America/Santiago\n"
        f"- Idioma preferido: {effective_lang}\n"
        f"- Catálogo válido de actividades: {catalog_summary}\n"
        f"- Temas registrados y propuesta de esta sesión (JSON):\n"
        f"{sanitize_untrusted_text(json.dumps({'pasaporte_vigente': passport_topics, 'propuesta_acumulada': prior_patch}, ensure_ascii=False), max_chars=9000)}\n\n"
        f"Mensaje actual del trabajador:\n{sanitize_untrusted_text(cleaned)}"
    )
    llm_res = llm_client.complete_structured(
        agent_name="smart_profile",
        template_key="smart_profile.v4",
        user_prompt=user_prompt,
        response_model=SmartProfileExtraction,
        history=history,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
        actor_id=worker_id,
        subject_id=worker_id,
    )
    extracted: SmartProfileExtraction = llm_res.parsed  # type: ignore[assignment]
    if extracted.rejected_unsafe_request:
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La solicitud intentó una acción no autorizada y fue bloqueada.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED", "mutates_state": False},
        )

    guards: list[str] = []
    normalize_chilean_positive(cleaned, extracted)
    if extracted.availability_rules and not _TIME_IN_TEXT.search(cleaned):
        dropped = [r for r in extracted.availability_rules if r.rule_kind == "WEEKLY"]
        if dropped:
            extracted.availability_rules = [r for r in extracted.availability_rules if r.rule_kind != "WEEKLY"]
            guards.append("Se descartaron horarios semanales no declarados explícitamente; falta la hora de inicio y fin.")
    if extracted.availability_windows and not _DATE_IN_TEXT.search(cleaned):
        extracted.availability_windows = []
        guards.append("Se descartaron ventanas con fecha no declarada explícitamente.")
    if guards and not extracted.clarifying_questions:
        extracted.clarifying_questions.append(
            "¿Qué días y horarios exactos puedes trabajar?" if effective_lang == "es"
            else "Ki jou ak ki lè egzak ou ka travay?"
        )
    turn_patch, warnings = build_patch(conn, extracted)
    warnings = [*guards, *warnings]
    corrective = bool(
        looks_like_correction(cleaned)
        or (extracted.is_correction and not _CONTRADICTION_CUE.search(cleaned))
    )
    server_contradictions: list[str] = []
    if not corrective:
        prior_codes = {
            str(c.get("activity_code")).strip().lower()
            for c in prior_patch.get("competencies", [])
            if c.get("activity_code")
        }
        negated_codes = {str(c).strip().lower() for c in extracted.negated_activities if str(c).strip()}
        overlap = sorted(prior_codes & negated_codes)
        if overlap:
            server_contradictions.append(
                "Contradicción: el trabajador había declarado " + ", ".join(overlap) + " y ahora lo niega sin corrección explícita."
            )
        prior_weekdays = {
            int(r["weekday"]) for r in prior_patch.get("availability_rules", [])
            if str(r.get("rule_kind")) == "WEEKLY" and r.get("weekday") is not None
        }
        if prior_weekdays and set(int(d) for d in extracted.negated_weekdays) & prior_weekdays:
            server_contradictions.append(
                "Contradicción: la disponibilidad semanal previa entra en conflicto con la indisponibilidad declarada."
            )
        prior_modes = {str(m).upper() for m in prior_patch.get("transport_preferences_add", [])}
        if prior_modes & {"AUTO", "CAR", "VEHICULO"} and (extracted.transport.needs_pickup or "PICKUP" in turn_patch.get("transport_preferences_add", [])):
            server_contradictions.append(
                "Contradicción: había declarado vehículo propio y ahora declara que no tiene o necesita que lo lleven."
            )
        prior_worker_text = " ".join(t.get("text", "") for t in transcript if t.get("role") == "worker")
        if re.search(r"ning[uú]n d[ií]a|no puedo trabajar", cleaned, re.IGNORECASE) and re.search(
            r"lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo|semana", prior_worker_text, re.IGNORECASE
        ):
            server_contradictions.append(
                "Contradicción: antes declaró días de disponibilidad y ahora dice que no puede trabajar ningún día."
            )
        prior_terms: set[str] = set()
        for item in prior_patch.get("competencies", []):
            if item.get("activity_code"):
                prior_terms.add(str(item["activity_code"]).lower())
            if item.get("crop_code"):
                prior_terms.add(str(item["crop_code"]).lower())
        if prior_terms and re.search(r"\b(?:nunca|jam[aá]s|no he|no tengo|no s[eé])\b", cleaned, re.IGNORECASE):
            mentioned = sorted(term for term in prior_terms if term and term in cleaned.lower())
            if mentioned:
                server_contradictions.append(
                    "Contradicción: el trabajador niega experiencia previamente declarada en " + ", ".join(mentioned) + "."
                )
    if extracted.negated_weekdays and not extracted.clarifying_questions:
        days = ", ".join(str(d) for d in extracted.negated_weekdays)
        extracted.clarifying_questions.append(
            f"¿Qué horario no puedes trabajar? Indicaste indisponibilidad para el día {days}."
            if effective_lang == "es"
            else f"Ki lè ou pa ka travay? Ou endike ou pa disponib jou {days}."
        )
    merged = merge_patches(prior_patch, turn_patch, is_correction=corrective)
    llm_unknown = [f for f in extracted.unknown_fields if f in MISSING_FIELD_VOCABULARY]
    missing = [f for f in MISSING_FIELD_VOCABULARY if f in llm_unknown or f in _gaps(context, merged)]

    now_iso = iso(clock.now())
    assistant_msg = _assistant_text(extracted, effective_lang)
    transcript.append({"role": "worker", "text": cleaned, "at": now_iso})
    transcript.append({"role": "assistant", "text": assistant_msg, "at": now_iso})
    contradictions = [] if corrective else list(dict.fromkeys([*extracted.contradictions, *server_contradictions]))
    # Las preguntas aclaratorias son opcionales: el trabajador puede responderlas o confirmar solo lo
    # que ya declaró. Una contradicción sí bloquea la confirmación hasta que se aclare.
    status = "AWAITING_CONFIRMATION" if merged and not contradictions else "DRAFT"
    traces = [*prior_traces, *([llm_res.trace_id] if llm_res.trace_id else [])]
    sid = session_id or new_id("INTV-")
    with write_tx(conn):
        if existing is None:
            conn.execute(
                "INSERT INTO interview_sessions (id, tenant_id, worker_id, channel, language, status, "
                "transcript_json, proposed_patch_json, missing_fields_json, created_at, updated_at, "
                "base_profile_version, llm_trace_ids_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (sid, tenant_id, worker_id, channel, effective_lang, status,
                 json.dumps(transcript, ensure_ascii=False), json.dumps(merged, ensure_ascii=False),
                 json.dumps(missing), now_iso, now_iso, context["profile_version"], json.dumps(traces)),
            )
        else:
            updated = conn.execute(
                "UPDATE interview_sessions SET status = ?, transcript_json = ?, proposed_patch_json = ?, "
                "missing_fields_json = ?, updated_at = ?, base_profile_version = ?, llm_trace_ids_json = ? "
                "WHERE id = ? AND tenant_id = ? AND worker_id = ? AND status = ? AND transcript_json = ?",
                (status, json.dumps(transcript, ensure_ascii=False), json.dumps(merged, ensure_ascii=False),
                 json.dumps(missing), now_iso, context["profile_version"], json.dumps(traces), sid, tenant_id,
                 worker_id, existing["status"], existing["transcript_json"]),
            )
            if updated.rowcount != 1:
                raise YuntaError(
                    ErrorCode.CONFLICT,
                    "La entrevista cambió mientras se procesaba el mensaje. Revisa su estado antes de reenviar.",
                    {"reason_code": "INTERVIEW_CHANGED", "session_id": sid},
                )
    return {
        "session_id": sid,
        "tenant_id": tenant_id,
        "worker_id": worker_id,
        "language": effective_lang,
        "status": status,
        "assistant_reply": assistant_msg,
        "summary_for_confirmation": extracted.summary_for_confirmation,
        "proposed_patch": merged,
        "contradictions": contradictions,
        "ambiguities": extracted.ambiguities,
        "clarifying_questions": extracted.clarifying_questions[:2],
        "missing_fields": missing,
        "warnings": warnings,
        "is_correction": corrective,
        "negated_activities": extracted.negated_activities,
        "negated_weekdays": extracted.negated_weekdays,
        "transcript": transcript,
        "llm_trace_id": llm_res.trace_id,
        "llm_trace_ids": traces,
        "llm_metrics": llm_res.metrics(),
        "prompt_version": llm_res.prompt_version,
        "base_profile_version": context["profile_version"],
        "ready_for_confirmation": bool(extracted.ready_for_confirmation),
        "requires_confirmation": status == "AWAITING_CONFIRMATION",
        "mutates_worker_profile": False,
    }


def get_interview_session(
    conn: sqlite3.Connection, *, tenant_id: str, worker_id: str, session_id: str
) -> dict[str, Any]:
    """Recupera una entrevista persistida (contexto continuo entre web, WhatsApp y voz)."""
    row = conn.execute(
        "SELECT * FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
        (session_id, tenant_id, worker_id),
    ).fetchone()
    if row is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
    return {
        "session_id": session_id,
        "worker_id": worker_id,
        "channel": str(row["channel"]),
        "language": str(row["language"]),
        "status": str(row["status"]),
        "proposed_patch": json.loads(row["proposed_patch_json"] or "{}"),
        "missing_fields": json.loads(row["missing_fields_json"] or "[]"),
        "transcript": json.loads(row["transcript_json"] or "[]"),
        "llm_trace_ids": json.loads(row["llm_trace_ids_json"] or "[]"),
        "base_profile_version": row["base_profile_version"],
        "confirmed_at": row["confirmed_at"],
        "requires_confirmation": str(row["status"]) == "AWAITING_CONFIRMATION",
        "mutates_worker_profile": False,
    }


def cancel_interview_session(
    conn: sqlite3.Connection, clock: Clock, *, tenant_id: str, worker_id: str, session_id: str
) -> dict[str, Any]:
    with write_tx(conn):
        row = conn.execute(
            "SELECT status FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (session_id, tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
        if row["status"] == "CONFIRMED":
            raise YuntaError(ErrorCode.INVALID_STATE, "Una sesión confirmada no se cancela; edita el Pasaporte.")
        conn.execute(
            "UPDATE interview_sessions SET status = 'CANCELLED', updated_at = ? WHERE id = ?",
            (iso(clock.now()), session_id),
        )
    return {"session_id": session_id, "status": "CANCELLED", "mutates_worker_profile": False}


def _passport_patch(conn: sqlite3.Connection, tenant_id: str, worker_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    """Traduce el parche de la entrevista al formato de ``passport_edit.apply_patch``."""
    wrow = load_worker(conn, worker_id, tenant_id)
    profile: dict[str, Any] = {}
    additions = patch.get("transport_preferences_add") or []
    if additions:
        profile["transport_preferences"] = list(dict.fromkeys([*load_list(wrow["transport_preferences"]), *additions]))
    for key in ("zone_label", "preferred_zones", "preferred_shift_types", "preferred_pickup_zones",
                "max_travel_minutes", "min_pay_minor", "min_pay_unit", "continuity_opt_in"):
        if key in patch:
            profile[key] = patch[key]
    rules = list(patch.get("availability_rules") or [])
    for win in patch.get("availability_windows") or []:  # sesiones creadas antes de unificar ventanas y reglas
        rules.append({"rule_kind": "EXACT", "start_at": win["start_at"], "end_at": win["end_at"],
                      "reason": "Ventana confirmada desde entrevista"})
    return {
        "competencies": [c for c in patch.get("competencies", []) if c],
        "availability_rules": rules,
        "profile": profile,
    }


def confirm_interview_session(
    conn: sqlite3.Connection,
    clock: Clock,
    *,
    tenant_id: str,
    worker_id: str,
    session_id: str,
    confirm: bool,
    actor_id: str,
) -> dict[str, Any]:
    """Persiste la propuesta en el Pasaporte solo con ``confirm=true`` del propio trabajador (atómico, idempotente)."""
    if not confirm:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Los cambios del perfil requieren confirmación explícita del trabajador (`confirm=true`).",
        )
    if actor_id != worker_id:
        raise YuntaError(ErrorCode.FORBIDDEN, "Solo el trabajador dueño del Pasaporte puede confirmar la entrevista.")
    with passport_edit.tx(conn):
        srow = conn.execute(
            "SELECT * FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (session_id, tenant_id, worker_id),
        ).fetchone()
        if srow is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
        wrow = load_worker(conn, worker_id, tenant_id)
        if srow["status"] == "CONFIRMED":
            return {
                "session_id": session_id, "status": "CONFIRMED", "idempotent_replay": True, "worker_id": worker_id,
                "profile_version": int(wrow["profile_version"]),
                "skills_declared": load_list(wrow["skills_declared"]),
                "transport_preferences": load_list(wrow["transport_preferences"]),
                "mutates_worker_profile": False,
            }
        if srow["status"] != "AWAITING_CONFIRMATION":
            raise YuntaError(
                ErrorCode.INVALID_STATE,
                "La sesión no está lista para confirmar (cancelada, vacía o con contradicciones por aclarar).",
                {"session_id": session_id, "status": str(srow["status"]), "reason_code": "SESSION_NOT_CONFIRMABLE"},
            )
        patch = json.loads(srow["proposed_patch_json"] or "{}")
        if not patch:
            raise YuntaError(ErrorCode.VALIDATION_ERROR, "La sesión no tiene cambios propuestos para confirmar")
        result = passport_edit.apply_patch(
            conn, clock, tenant_id=tenant_id, worker_id=worker_id,
            patch=_passport_patch(conn, tenant_id, worker_id, patch),
            origin=passport_edit.Origin(
                source="LLM_INTERVIEW", actor_type=ActorType.WORKER, actor_id=actor_id,
                llm_trace_ids=tuple(json.loads(srow["llm_trace_ids_json"] or "[]")),
                interview_session_id=session_id, reason="Confirmación explícita del trabajador",
            ),
            action="INTERVIEW_CONFIRMED",
        )
        now_iso = iso(clock.now())
        conn.execute(
            "UPDATE interview_sessions SET status = 'CONFIRMED', confirmed_at = ?, updated_at = ? WHERE id = ?",
            (now_iso, now_iso, session_id),
        )
        wrow = load_worker(conn, worker_id, tenant_id)
    return {
        "session_id": session_id,
        "status": "CONFIRMED",
        "idempotent_replay": False,
        "worker_id": worker_id,
        "profile_version": int(wrow["profile_version"]),
        "skills_declared": load_list(wrow["skills_declared"]),
        "transport_preferences": load_list(wrow["transport_preferences"]),
        "passport_version": result.profile_version,
        "revision_id": result.revision_id,
        "changed": result.changed,
        "mutates_worker_profile": result.changed,
    }


class ProfileAgentPortBridge:
    """Adaptador del puerto ``ProfileAgentPort`` conectado a Mistral (solo propone, nunca escribe)."""

    capability = Capability.PROFILE_AGENT

    def __init__(self, *, enabled: bool = True, llm_client: MistralLLMClient | None = None) -> None:
        self._enabled = enabled
        self._llm_client = llm_client

    def available(self) -> bool:
        return self._enabled and bool(self._llm_client and self._llm_client.available())

    def propose_patch(self, session: dict[str, Any]) -> dict[str, Any]:
        if not self.available() or self._llm_client is None:
            raise YuntaError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "El agente de entrevista LLM no está habilitado.",
                {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
            )
        message = str(session.get("message") or session.get("text") or "").strip()
        language = str(session.get("language") or "es")
        if not message:
            return {"status": "DRAFT", "proposed_patch": {}, "missing_fields": ["message"], "mutates_state": False}
        res = self._llm_client.complete_structured(
            agent_name="smart_profile_port",
            template_key="smart_profile.v4",
            user_prompt=f"Idioma={language}\nMensaje={sanitize_untrusted_text(message)}",
            response_model=SmartProfileExtraction,
        )
        ext: SmartProfileExtraction = res.parsed  # type: ignore[assignment]
        return {
            "status": "AWAITING_CONFIRMATION" if ext.competencies or ext.availability_rules else "DRAFT",
            "proposed_patch": ext.model_dump(),
            "missing_fields": ext.unknown_fields,
            "assistant_reply": ext.assistant_reply,
            "requires_explicit_confirmation": True,
            "mutates_state": False,
        }
