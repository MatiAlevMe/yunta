"""Smart Profile (F03): entrevista conversacional es/ht con confirmación explícita."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from yunta.agents.smart_filter import extract_skills_from_text, strip_accents
from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import ActorType
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.events import EventType
from yunta.contracts.ports import Capability
from yunta.db import write_tx
from yunta.services.common import emit, load_list, load_worker, new_id

_TRANSPORT_MODES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("BUS", ("bus", "micro", "bis", "bus de acercamiento", "transporte")),
    ("VAN", ("van", "furgon", "furgón", "camioneta")),
    ("PROPIO", ("auto propio", "bici", "bicicleta", "por mi cuenta", "pwòp mwayen", "moto")),
)


def extract_profile_patch(
    message: str,
    *,
    language: str = "es",
    now: datetime | None = None,
) -> tuple[dict[str, Any], list[str], str]:
    """Extrae habilidades, transporte, disponibilidad y preguntas faltantes en es/ht."""
    cleaned = (message or "").strip()
    if not cleaned:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El mensaje de entrevista no puede estar vacío")

    norm = strip_accents(cleaned)
    skills = extract_skills_from_text(cleaned)

    transport: list[str] = []
    for code, keywords in _TRANSPORT_MODES:
        if any(strip_accents(kw) in norm for kw in keywords):
            transport.append(code)

    avail_days = 0
    if any(w in norm for w in ("semana", "lunes a viernes", "todos los dias", "tout semèn", "chak jou")):
        avail_days = 5
    elif any(w in norm for w in ("manana", "demen", "disponible", "libre", "pare")):
        avail_days = 2

    ref_now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    availability_windows: list[dict[str, str]] = []
    if avail_days > 0:
        for offset in range(1, avail_days + 1):
            day_start = (ref_now + timedelta(days=offset)).replace(
                hour=8, minute=0, second=0, microsecond=0
            )
            day_end = day_start.replace(hour=18, minute=0)
            availability_windows.append(
                {"start_at": day_start.isoformat(), "end_at": day_end.isoformat()}
            )

    patch: dict[str, Any] = {}
    if skills:
        patch["skills_add"] = skills
    if transport:
        patch["transport_preferences_add"] = transport
    if availability_windows:
        patch["availability_windows"] = availability_windows

    missing: list[str] = []
    if not skills:
        missing.append("skills")
    if not transport:
        missing.append("transport_preferences")
    if not availability_windows:
        missing.append("availability_windows")

    if language == "ht":
        if missing:
            reply = (
                "Mèsi! Pou konplete pwofil ou, di m kisa ou konn fè (cosecha, poda, riego, packing), "
                "ki transpò ou itilize (bus, van, pwòp mwayen), ak ki jou ou disponib."
            )
        else:
            reply = (
                f"Mwen note: {', '.join(skills)} | Transpò: {', '.join(transport)}. "
                "Konfime pou m ka anregistre chanjman an nan pwofil ou."
            )
    else:
        if missing:
            reply = (
                "Entendido. Para completar la propuesta, indícame qué tareas realizas "
                "(ej. cosecha, poda, riego, packing), si usas bus/van o traslado propio, y tus días disponibles."
            )
        else:
            reply = (
                f"Propuesta lista: habilidades [{', '.join(skills)}], transporte [{', '.join(transport)}] "
                f"y {len(availability_windows)} ventanas de disponibilidad. Confírmame explícitamente para guardarlo."
            )
    return patch, missing, reply


def _merge_patches(base: dict[str, Any], new_patch: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    skills = list(dict.fromkeys([*merged.get("skills_add", []), *new_patch.get("skills_add", [])]))
    if skills:
        merged["skills_add"] = skills
    transport = list(
        dict.fromkeys(
            [
                *merged.get("transport_preferences_add", []),
                *new_patch.get("transport_preferences_add", []),
            ]
        )
    )
    if transport:
        merged["transport_preferences_add"] = transport
    if new_patch.get("availability_windows"):
        merged["availability_windows"] = list(new_patch["availability_windows"])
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
) -> dict[str, Any]:
    """Procesa un turno de entrevista sin mutar aún el perfil del trabajador (requiere confirmación)."""
    wrow = load_worker(conn, worker_id, tenant_id)
    effective_lang = language or str(wrow["language"] or "es")
    if effective_lang not in {"es", "ht"}:
        effective_lang = "es"
    if channel not in {"web", "whatsapp", "voice"}:
        channel = "web"

    now_iso = iso(clock.now())
    patch_turn, _, _ = extract_profile_patch(message, language=effective_lang, now=clock.now())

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

    transcript = json.loads(existing["transcript_json"]) if existing else []
    prior_patch = json.loads(existing["proposed_patch_json"]) if existing else {}
    merged_patch = _merge_patches(prior_patch, patch_turn)

    missing_fields = [
        f
        for f, key in (
            ("skills", "skills_add"),
            ("transport_preferences", "transport_preferences_add"),
            ("availability_windows", "availability_windows"),
        )
        if not merged_patch.get(key)
    ]

    if effective_lang == "ht":
        assistant_msg = (
            f"Mwen pare yon pwopozisyon: {json.dumps(merged_patch, ensure_ascii=False)}. "
            "Peze 'Konfime' pou mete pwofil ou ajou."
            if merged_patch
            else "Tanpri di m kisa ou konn fè ak ki jou ou disponib."
        )
    else:
        assistant_msg = (
            f"Propuesta preparada (sin guardar cambios todavía): "
            f"habilidades={merged_patch.get('skills_add', [])}, "
            f"transporte={merged_patch.get('transport_preferences_add', [])}, "
            f"ventanas={len(merged_patch.get('availability_windows', []))}. "
            "Confirma explícitamente para aplicar al perfil."
            if merged_patch
            else "Indícame tus habilidades, transporte preferido y disponibilidad."
        )

    transcript.append({"role": "worker", "text": message.strip(), "at": now_iso})
    transcript.append({"role": "assistant", "text": assistant_msg, "at": now_iso})
    status = "AWAITING_CONFIRMATION" if merged_patch else "DRAFT"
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
        "proposed_patch": merged_patch,
        "missing_fields": missing_fields,
        "transcript": transcript,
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
    """Aplica cambios del perfil del trabajador únicamente tras confirmación explícita (`confirm=true`)."""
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
    now_iso = iso(clock.now())
    current_skills = load_list(wrow["skills_declared"])
    current_transport = load_list(wrow["transport_preferences"])
    updated_skills = list(dict.fromkeys([*current_skills, *patch.get("skills_add", [])]))
    updated_transport = list(dict.fromkeys([*current_transport, *patch.get("transport_preferences_add", [])]))
    new_version = int(wrow["profile_version"]) + 1

    with write_tx(conn):
        conn.execute(
            "UPDATE workers SET skills_declared = ?, transport_preferences = ?, "
            "profile_version = ?, updated_at = ? WHERE id = ? AND tenant_id = ?",
            (
                json.dumps(updated_skills, ensure_ascii=False),
                json.dumps(updated_transport, ensure_ascii=False),
                new_version,
                now_iso,
                worker_id,
                tenant_id,
            ),
        )
        evt_id = emit(
            conn,
            clock,
            tenant_id=tenant_id,
            event_type=EventType.WORKER_UPDATED,
            aggregate_id=worker_id,
            aggregate_version=new_version,
            actor_type=ActorType.WORKER,
            actor_id=actor_id,
            data={"source": "smart_profile", "session_id": session_id},
        )
        for win in patch.get("availability_windows", []):
            conn.execute(
                "INSERT INTO worker_availability (id, tenant_id, worker_id, start_at, end_at, "
                "state, source_event_id, confirmed_at) VALUES (?, ?, ?, ?, ?, 'AVAILABLE', ?, ?)",
                (
                    new_id("AV-"),
                    tenant_id,
                    worker_id,
                    str(win["start_at"]),
                    str(win["end_at"]),
                    evt_id,
                    now_iso,
                ),
            )
        conn.execute(
            "UPDATE interview_sessions SET status = 'CONFIRMED', confirmed_at = ?, updated_at = ? WHERE id = ?",
            (now_iso, now_iso, session_id),
        )

    return {
        "session_id": session_id,
        "status": "CONFIRMED",
        "idempotent_replay": False,
        "worker_id": worker_id,
        "profile_version": new_version,
        "skills_declared": updated_skills,
        "transport_preferences": updated_transport,
        "availability_windows_added": len(patch.get("availability_windows", [])),
        "mutates_worker_profile": True,
    }


class ProfileAgentPortBridge:
    """Adaptador síncrono del puerto ``ProfileAgentPort`` registrado en el Core."""

    capability = Capability.PROFILE_AGENT

    def __init__(self, *, enabled: bool = True) -> None:
        self._enabled = enabled

    def available(self) -> bool:
        return self._enabled

    def propose_patch(self, session: dict[str, Any]) -> dict[str, Any]:
        message = str(session.get("message") or session.get("text") or "")
        language = str(session.get("language") or "es")
        if not re.search(r"\S", message):
            return {"status": "DRAFT", "proposed_patch": {}, "missing_fields": ["message"], "mutates_state": False}
        patch, missing, reply = extract_profile_patch(message, language=language)
        return {
            "status": "AWAITING_CONFIRMATION" if patch else "DRAFT",
            "proposed_patch": patch,
            "missing_fields": missing,
            "assistant_reply": reply,
            "requires_explicit_confirmation": True,
            "mutates_state": False,
        }
