"""Smart Profile (F03): entrevista laboral LLM (Mistral) es/ht con confirmación explícita."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from yunta.agents.llm_client import MistralLLMClient, sanitize_untrusted_text
from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability
from yunta.db import write_tx
from yunta.domain import policy
from yunta.services import passport as passport_svc
from yunta.services.common import load_list, load_worker, new_id


class ExtractedCompetency(BaseModel):
    activity_code: str = Field(min_length=1, max_length=48)
    crop_code: str | None = Field(default=None, max_length=48)
    seasons_declared: int | None = Field(default=None, ge=0, le=80)
    years_declared: float | None = Field(default=None, ge=0, le=80)
    tasks_description: str = Field(default="", max_length=240)
    needs_catalog_review: bool = False


class ExtractedAvailabilityRule(BaseModel):
    rule_kind: Literal["WEEKLY", "EXACT", "EXCEPTION_UNAVAILABLE", "PREFERENCE"]
    weekday: int | None = Field(default=None, ge=0, le=6)
    start_time: str | None = None
    end_time: str | None = None
    start_at: str | None = None
    end_at: str | None = None
    is_hard_constraint: bool = True
    reason: str = Field(default="", max_length=180)


class ExtractedTransport(BaseModel):
    modes: list[str] = Field(default_factory=list)
    owns_vehicle: bool | None = None
    needs_pickup: bool | None = None
    pickup_zones: list[str] = Field(default_factory=list)
    is_hard_constraint: bool = True


class ExtractedPreferences(BaseModel):
    preferred_zones: list[str] = Field(default_factory=list)
    max_travel_minutes: int | None = Field(default=None, ge=5, le=240)
    min_pay_minor: int | None = Field(default=None, ge=0)
    min_pay_unit: Literal["JORNADA", "HORA", "TRATO"] | None = None
    continuity_opt_in: bool | None = None


class SmartProfileExtraction(BaseModel):
    language: Literal["es", "ht"] = "es"
    zone_label: str | None = None
    competencies: list[ExtractedCompetency] = Field(default_factory=list)
    availability_rules: list[ExtractedAvailabilityRule] = Field(default_factory=list)
    availability_windows: list[dict[str, str]] = Field(default_factory=list)
    availability_status: Literal["AVAILABLE", "PARTIAL", "UNAVAILABLE", "UNKNOWN"] = "UNKNOWN"
    transport: ExtractedTransport = Field(default_factory=ExtractedTransport)
    preferences: ExtractedPreferences = Field(default_factory=ExtractedPreferences)
    is_correction: bool = False
    contradictions: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    clarifying_questions: list[str] = Field(default_factory=list)
    summary_for_confirmation: str = ""
    ready_for_confirmation: bool = False
    assistant_reply: str = ""
    rejected_unsafe_request: bool = False


def _validate_catalog_and_windows(
    conn: sqlite3.Connection,
    extraction: SmartProfileExtraction,
) -> dict[str, Any]:
    catalog_codes = {item["code"] for item in passport_svc.list_competency_catalog(conn)}

    competencies_out: list[dict[str, Any]] = []
    skills_add: list[str] = []
    for comp in extraction.competencies:
        code = comp.activity_code.strip().lower()
        in_catalog = code in catalog_codes
        needs_review = comp.needs_catalog_review or not in_catalog
        if in_catalog and not needs_review and code not in skills_add:
            skills_add.append(code)
        competencies_out.append(
            {
                "activity_code": code,
                "crop_code": comp.crop_code.strip().lower() if comp.crop_code else None,
                "seasons_declared": comp.seasons_declared,
                "years_declared": comp.years_declared,
                "tasks_description": comp.tasks_description.strip(),
                "needs_catalog_review": needs_review,
            }
        )

    valid_windows: list[dict[str, str]] = []
    for win in extraction.availability_windows:
        s_raw, e_raw = win.get("start_at"), win.get("end_at")
        if not s_raw or not e_raw:
            continue
        try:
            sdt = policy.parse(str(s_raw))
            edt = policy.parse(str(e_raw))
            if edt > sdt:
                valid_windows.append({"start_at": sdt.isoformat(), "end_at": edt.isoformat()})
        except Exception:
            continue

    valid_rules: list[dict[str, Any]] = []
    for rule in extraction.availability_rules:
        if rule.rule_kind in {"EXACT", "EXCEPTION_UNAVAILABLE"}:
            if not rule.start_at or not rule.end_at:
                continue
            try:
                sdt = policy.parse(rule.start_at)
                edt = policy.parse(rule.end_at)
                if edt <= sdt:
                    continue
            except Exception:
                continue
        valid_rules.append(rule.model_dump())

    transport_modes = [m.strip().upper() for m in extraction.transport.modes if m.strip()]
    if extraction.transport.needs_pickup and not transport_modes:
        transport_modes = ["BUS"]

    patch: dict[str, Any] = {}
    if extraction.zone_label:
        patch["zone_label"] = extraction.zone_label.strip()
    if competencies_out:
        patch["competencies"] = competencies_out
    if skills_add:
        patch["skills_add"] = skills_add
    if transport_modes:
        patch["transport_preferences_add"] = list(dict.fromkeys(transport_modes))
    if extraction.transport.pickup_zones:
        patch["preferred_pickup_zones"] = extraction.transport.pickup_zones
    if valid_windows:
        patch["availability_windows"] = valid_windows
    if valid_rules:
        patch["availability_rules"] = valid_rules
    if extraction.availability_status != "UNKNOWN":
        patch["availability_status"] = extraction.availability_status

    prefs = extraction.preferences
    if prefs.preferred_zones:
        patch["preferred_zones"] = prefs.preferred_zones
    if prefs.max_travel_minutes is not None:
        patch["max_travel_minutes"] = prefs.max_travel_minutes
    if prefs.min_pay_minor is not None:
        patch["min_pay_minor"] = prefs.min_pay_minor
        patch["min_pay_unit"] = prefs.min_pay_unit or "JORNADA"
    if prefs.continuity_opt_in is not None:
        patch["continuity_opt_in"] = prefs.continuity_opt_in
    return patch


def _merge_patches(base: dict[str, Any], new_patch: dict[str, Any], *, is_correction: bool) -> dict[str, Any]:
    merged = dict(base)
    if is_correction:
        for k, v in new_patch.items():
            merged[k] = v
        return merged

    if new_patch.get("competencies"):
        by_key = {(c["activity_code"], c.get("crop_code")): c for c in merged.get("competencies", [])}
        for item in new_patch["competencies"]:
            by_key[(item["activity_code"], item.get("crop_code"))] = item
        merged["competencies"] = list(by_key.values())

    for list_key in ("skills_add", "transport_preferences_add", "preferred_zones", "preferred_pickup_zones"):
        if new_patch.get(list_key):
            merged[list_key] = list(dict.fromkeys([*merged.get(list_key, []), *new_patch[list_key]]))

    if new_patch.get("availability_windows"):
        merged["availability_windows"] = [*merged.get("availability_windows", []), *new_patch["availability_windows"]]
    if new_patch.get("availability_rules"):
        merged["availability_rules"] = [*merged.get("availability_rules", []), *new_patch["availability_rules"]]
    for scalar_key in ("zone_label", "availability_status", "max_travel_minutes", "min_pay_minor", "min_pay_unit", "continuity_opt_in"):
        if scalar_key in new_patch:
            merged[scalar_key] = new_patch[scalar_key]
    return merged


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
    """Procesa un turno de entrevista vía Mistral LLM sin mutar el perfil (requiere confirmación)."""
    cleaned = (message or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El mensaje de entrevista no puede estar vacío")
    if llm_client is None:
        raise YuntaError(
            ErrorCode.CONFLICT,
            "Cliente LLM (Mistral) no configurado; usa edición manual estructurada.",
            {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
        )

    wrow = load_worker(conn, worker_id, tenant_id)
    effective_lang = language or ("ht" if str(wrow["language"]).startswith("ht") else "es")
    if effective_lang not in {"es", "ht"}:
        effective_lang = "es"
    if channel not in {"web", "whatsapp", "voice"}:
        channel = "web"

    existing = None
    if session_id:
        existing = conn.execute(
            "SELECT * FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
            (session_id, tenant_id, worker_id),
        ).fetchone()
        if existing is None:
            raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
        if existing["status"] == "CONFIRMED":
            raise YuntaError(
                ErrorCode.INVALID_STATE,
                "La sesión de entrevista ya fue confirmada; inicia una nueva sesión.",
                {"session_id": session_id},
            )

    transcript: list[dict[str, Any]] = json.loads(existing["transcript_json"]) if existing else []
    prior_patch: dict[str, Any] = json.loads(existing["proposed_patch_json"]) if existing else {}

    catalog = passport_svc.list_competency_catalog(conn)
    catalog_summary = ", ".join(f"{c['code']} ({c['label_es']})" for c in catalog)
    history_msgs = [
        {"role": "assistant" if t["role"] == "assistant" else "user", "content": t["text"]}
        for t in transcript
    ]
    user_prompt = (
        f"Contexto del sistema:\n"
        f"- Fecha/hora actual UTC: {iso(clock.now())}\n"
        f"- Zona horaria operacional: America/Santiago\n"
        f"- Idioma preferido: {effective_lang}\n"
        f"- Catálogo válido de actividades: {catalog_summary}\n"
        f"- Propuesta acumulada previa (JSON): {json.dumps(prior_patch, ensure_ascii=False)}\n\n"
        f"Mensaje actual del trabajador:\n{sanitize_untrusted_text(cleaned)}"
    )

    llm_res = llm_client.complete_structured(
        agent_name="smart_profile",
        template_key="smart_profile.v2",
        user_prompt=user_prompt,
        response_model=SmartProfileExtraction,
        history=history_msgs,
        conn=conn,
        clock=clock,
        tenant_id=tenant_id,
    )
    extracted: SmartProfileExtraction = llm_res.parsed  # type: ignore[assignment]
    if extracted.rejected_unsafe_request:
        raise YuntaError(
            ErrorCode.FORBIDDEN,
            "La solicitud intentó una acción no autorizada y fue bloqueada.",
            {"reason_code": "PROMPT_INJECTION_BLOCKED"},
        )

    patch_turn = _validate_catalog_and_windows(conn, extracted)
    merged_patch = _merge_patches(prior_patch, patch_turn, is_correction=extracted.is_correction)
    missing_fields = list(
        dict.fromkeys(
            extracted.unknown_fields
            or [
                f
                for f, key in (
                    ("competencies", "competencies"),
                    ("availability", "availability_rules"),
                    ("transport", "transport_preferences_add"),
                )
                if not merged_patch.get(key) and not merged_patch.get("availability_windows")
            ]
        )
    )

    now_iso = iso(clock.now())
    assistant_msg = (
        extracted.assistant_reply.strip()
        or extracted.summary_for_confirmation.strip()
        or (
            "Pwopozisyon an pare. Tanpri konfime anvan nou anregistre l."
            if effective_lang == "ht"
            else "Propuesta preparada sin guardar todavía. Confírmame explícitamente para actualizar tu Pasaporte Laboral."
        )
    )

    transcript.append({"role": "worker", "text": cleaned, "at": now_iso})
    transcript.append({"role": "assistant", "text": assistant_msg, "at": now_iso})

    has_changes = bool(merged_patch)
    if has_changes and (extracted.ready_for_confirmation or not extracted.clarifying_questions):
        status = "AWAITING_CONFIRMATION"
    elif has_changes:
        status = "AWAITING_CONFIRMATION" if not extracted.contradictions else "DRAFT"
    else:
        status = "DRAFT"

    sid = session_id or new_id("INTV-")
    with write_tx(conn):
        if existing is None:
            conn.execute(
                "INSERT INTO interview_sessions (id, tenant_id, worker_id, channel, language, status, "
                "transcript_json, proposed_patch_json, missing_fields_json, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    sid,
                    tenant_id,
                    worker_id,
                    channel,
                    effective_lang,
                    status,
                    json.dumps(transcript, ensure_ascii=False),
                    json.dumps(merged_patch, ensure_ascii=False),
                    json.dumps(missing_fields, ensure_ascii=False),
                    now_iso,
                    now_iso,
                ),
            )
        else:
            conn.execute(
                "UPDATE interview_sessions SET status = ?, transcript_json = ?, proposed_patch_json = ?, "
                "missing_fields_json = ?, updated_at = ? WHERE id = ?",
                (
                    status,
                    json.dumps(transcript, ensure_ascii=False),
                    json.dumps(merged_patch, ensure_ascii=False),
                    json.dumps(missing_fields, ensure_ascii=False),
                    now_iso,
                    sid,
                ),
            )

    return {
        "session_id": sid,
        "tenant_id": tenant_id,
        "worker_id": worker_id,
        "language": effective_lang,
        "status": status,
        "assistant_reply": assistant_msg,
        "summary_for_confirmation": extracted.summary_for_confirmation,
        "proposed_patch": merged_patch,
        "contradictions": extracted.contradictions,
        "ambiguities": extracted.ambiguities,
        "clarifying_questions": extracted.clarifying_questions,
        "missing_fields": missing_fields,
        "transcript": transcript,
        "llm_trace_id": llm_res.trace_id,
        "prompt_version": llm_res.prompt_version,
        "mutates_worker_profile": False,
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
    """Persiste cambios del Pasaporte Laboral únicamente tras confirmación explícita (`confirm=true`)."""
    if not confirm:
        raise YuntaError(
            ErrorCode.VALIDATION_ERROR,
            "Los cambios del perfil requieren confirmación explícita del trabajador (`confirm=true`).",
        )
    srow = conn.execute(
        "SELECT * FROM interview_sessions WHERE id = ? AND tenant_id = ? AND worker_id = ?",
        (session_id, tenant_id, worker_id),
    ).fetchone()
    if srow is None:
        raise YuntaError(ErrorCode.NOT_FOUND, "Sesión de entrevista no encontrada", {"session_id": session_id})
    if srow["status"] == "CONFIRMED":
        wrow = load_worker(conn, worker_id, tenant_id)
        return {
            "session_id": session_id,
            "status": "CONFIRMED",
            "idempotent_replay": True,
            "worker_id": worker_id,
            "profile_version": int(wrow["profile_version"]),
            "skills_declared": load_list(wrow["skills_declared"]),
            "transport_preferences": load_list(wrow["transport_preferences"]),
            "mutates_worker_profile": False,
        }

    patch = json.loads(srow["proposed_patch_json"] or "{}")
    if not patch:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "La sesión no tiene cambios propuestos para confirmar")

    wrow = load_worker(conn, worker_id, tenant_id)
    confirmation_base_version = int(wrow["profile_version"])
    now_iso = iso(clock.now())

    # 1. Competencias estructuradas al Pasaporte Laboral
    for comp in patch.get("competencies", []):
        passport_svc.upsert_worker_competency(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            activity_code=str(comp["activity_code"]),
            crop_code=comp.get("crop_code"),
            seasons_declared=comp.get("seasons_declared"),
            years_declared=comp.get("years_declared"),
            tasks_description=str(comp.get("tasks_description") or ""),
            actor_type=ActorType.WORKER,
            actor_id=actor_id,
        )

    # 2. Reglas de disponibilidad estructuradas
    for rule in patch.get("availability_rules", []):
        passport_svc.add_availability_rule(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            rule_kind=str(rule["rule_kind"]),
            weekday=rule.get("weekday"),
            start_time=rule.get("start_time"),
            end_time=rule.get("end_time"),
            start_at=rule.get("start_at"),
            end_at=rule.get("end_at"),
            is_hard_constraint=bool(rule.get("is_hard_constraint", True)),
            reason=str(rule.get("reason") or ""),
        )

    for win in patch.get("availability_windows", []):
        passport_svc.add_availability_rule(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            rule_kind="EXACT",
            start_at=str(win["start_at"]),
            end_at=str(win["end_at"]),
            is_hard_constraint=True,
            reason="Ventana confirmada desde entrevista Smart Profile",
        )

    # 3. Preferencias y datos básicos (usando versión actual tras competencias/reglas)
    wrow_latest = load_worker(conn, worker_id, tenant_id)
    current_transport = load_list(wrow_latest["transport_preferences"])
    updated_transport = list(dict.fromkeys([*current_transport, *patch.get("transport_preferences_add", [])]))
    profile_changes: dict[str, Any] = {"transport_preferences": updated_transport}
    for field in (
        "zone_label",
        "availability_status",
        "preferred_zones",
        "preferred_pickup_zones",
        "max_travel_minutes",
        "min_pay_minor",
        "min_pay_unit",
        "continuity_opt_in",
    ):
        if field in patch:
            profile_changes[field] = patch[field]

    passport_res = passport_svc.update_passport_profile(
        conn,
        clock,
        tenant_id=tenant_id,
        worker_id=worker_id,
        expected_profile_version=int(wrow_latest["profile_version"]),
        changes=profile_changes,
        actor_type=ActorType.WORKER,
        actor_id=actor_id,
    )

    # Una confirmación de entrevista es una sola mutación lógica del agregado,
    # aunque internamente persista varias filas del pasaporte.
    with write_tx(conn):
        conn.execute(
            "UPDATE workers SET profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (confirmation_base_version + 1, now_iso, worker_id, tenant_id),
        )

    with write_tx(conn):
        conn.execute(
            "UPDATE interview_sessions SET status = 'CONFIRMED', confirmed_at = ?, updated_at = ? WHERE id = ?",
            (now_iso, now_iso, session_id),
        )

    wrow_final = load_worker(conn, worker_id, tenant_id)
    return {
        "session_id": session_id,
        "status": "CONFIRMED",
        "idempotent_replay": False,
        "worker_id": worker_id,
        "profile_version": int(wrow_final["profile_version"]),
        "skills_declared": load_list(wrow_final["skills_declared"]),
        "transport_preferences": load_list(wrow_final["transport_preferences"]),
        "passport_version": confirmation_base_version + 1,
        "mutates_worker_profile": True,
    }


class ProfileAgentPortBridge:
    """Adaptador del puerto ``ProfileAgentPort`` conectado a Mistral LLM."""

    capability = Capability.PROFILE_AGENT

    def __init__(self, *, enabled: bool = True, llm_client: MistralLLMClient | None = None) -> None:
        self._enabled = enabled
        self._llm_client = llm_client

    def available(self) -> bool:
        return self._enabled and bool(self._llm_client and self._llm_client.available())

    def propose_patch(self, session: dict[str, Any]) -> dict[str, Any]:
        if not self.available() or self._llm_client is None:
            raise YuntaError(
                ErrorCode.CONFLICT,
                "El agente de entrevista LLM no está habilitado.",
                {"reason_code": "LLM_UNAVAILABLE", "manual_edit_available": True},
            )
        message = str(session.get("message") or session.get("text") or "").strip()
        language = str(session.get("language") or "es")
        if not message:
            return {"status": "DRAFT", "proposed_patch": {}, "missing_fields": ["message"], "mutates_state": False}
        res = self._llm_client.complete_structured(
            agent_name="smart_profile_port",
            template_key="smart_profile.v2",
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
