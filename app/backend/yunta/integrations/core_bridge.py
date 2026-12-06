"""Puente operacional entre WhatsApp/Voz (D23, es/ht) y Backend Core READY (assignments, recovery, outbox).

Invariantes respetadas:
- Ninguna llamada HTTP ocurre dentro de ``write_tx``.
- El mapeo teléfono <-> worker vive en runtime (``WHATSAPP_WORKER_MAP``) o ``worker_channels`` con hash opaco.
- Cancelación del trabajador exige 2 pasos (D4): ``CANCELAR A`` -> ``SI CANCELO A``.
- Audio nunca ejecuta comandos directamente (D23): solo tras eco escrito confirmado (``"1"``).
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from yunta.contracts.clock import Clock, iso
from yunta.contracts.enums import DeliveryState
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.contracts.ports import Capability, SendResult as CoreSendResult
from yunta.db import connect, write_tx
from yunta.domain import policy
from yunta.integrations.command_parser import CommandKind, ParsedCommand
from yunta.integrations.contracts import (
    ChannelPort,
    OutboundMessage,
    SynthesizeInput,
    VoicePort,
)
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    cancel_confirm_buttons,
    normalize_language_code,
    offer_action_buttons,
    render_canonical_offer,
    render_system_message,
)
from yunta.integrations.twilio_whatsapp import TwilioWhatsAppAdapter
from yunta.integrations.whatsapp import (
    SimulatedChannelAdapter,
    WhatsAppCloudAdapter,
    mask_subject_ref,
    normalize_phone,
)
from yunta.jobs.outbox import offer_suppression_reason, suppress_outbox


def _is_live_channel_adapter(adapter: Any) -> bool:
    return isinstance(adapter, (WhatsAppCloudAdapter, TwilioWhatsAppAdapter))
from yunta.services import assignments as cupos
from yunta.services import recovery as recovery_svc

logger = logging.getLogger("yunta.integrations.core_bridge")

_RETRY_DELAY = timedelta(minutes=1)


class ChannelIdentityResolver:
    """Resuelve teléfono <-> worker_id sin persistir teléfonos reales en claro en SQLite ni Git."""

    def __init__(self, worker_map: tuple[tuple[str, str], ...] = ()) -> None:
        self._phone_to_worker: dict[str, str] = {}
        self._worker_to_phone: dict[str, str] = {}
        for worker_id, raw_phone in worker_map:
            clean_worker = (worker_id or "").strip()
            clean_phone = normalize_phone(raw_phone)
            if clean_worker and clean_phone:
                self._phone_to_worker[clean_phone] = clean_worker
                self._worker_to_phone[clean_worker] = clean_phone

    def resolve_worker(
        self,
        conn: sqlite3.Connection,
        *,
        subject_ref: str,
        raw_phone: str | None = None,
    ) -> tuple[str, str] | None:
        """Retorna ``(tenant_id, worker_id)`` desde ``worker_channels`` o mapa de runtime."""
        row = conn.execute(
            "SELECT tenant_id, worker_id FROM worker_channels "
            "WHERE provider = 'whatsapp' AND external_subject_ref = ? AND active = 1 LIMIT 1",
            (subject_ref,),
        ).fetchone()
        if row is not None:
            return str(row["tenant_id"]), str(row["worker_id"])

        clean_phone = normalize_phone(raw_phone or "")
        worker_id = self._phone_to_worker.get(clean_phone)
        if not worker_id:
            return None

        wrow = conn.execute(
            "SELECT tenant_id, id FROM workers WHERE id = ? AND active = 1 LIMIT 1",
            (worker_id,),
        ).fetchone()
        if wrow is None:
            return None
        return str(wrow["tenant_id"]), str(wrow["id"])

    def resolve_phone_for_worker(self, worker_id: str) -> str | None:
        return self._worker_to_phone.get((worker_id or "").strip())


class CoreCommandExecutionResult(BaseModel):
    """Resultado de ejecutar un comando explícito contra el Backend Core."""

    model_config = ConfigDict(extra="forbid")

    handled_by_core: bool
    reply_text: str = ""
    reply_buttons: tuple[tuple[str, str], ...] = ()
    assignment_id: str | None = None
    assignment_state: str | None = None
    receipt_id: str | None = None
    vacancy_id: str | None = None
    should_dispatch_outbox: bool = False


def _pick_available_transport(conn: sqlite3.Connection, faena_id: str) -> str | None:
    """Elige la primera opción de transporte de la faena con cupo de asiento y recurso disponible."""
    options = conn.execute(
        "SELECT id, seats, resource_id FROM transport_options "
        "WHERE faena_id = ? ORDER BY departure_at, id",
        (faena_id,),
    ).fetchall()
    for opt in options:
        opt_id = str(opt["id"])
        occupied_opt = int(
            conn.execute(
                "SELECT COUNT(*) FROM assignments "
                "WHERE transport_option_id = ? AND state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
                (opt_id,),
            ).fetchone()[0]
        )
        if occupied_opt >= int(opt["seats"]):
            continue
        resource_id = opt["resource_id"]
        if resource_id is not None:
            res_row = conn.execute(
                "SELECT capacity FROM transport_resources WHERE id = ?",
                (str(resource_id),),
            ).fetchone()
            if res_row is not None:
                occupied_res = int(
                    conn.execute(
                        "SELECT COUNT(*) FROM assignments a "
                        "JOIN transport_options t ON t.id = a.transport_option_id "
                        "WHERE t.resource_id = ? AND a.state IN ('CONFIRMADA', 'ASISTIO', 'NO_ASISTIO')",
                        (str(resource_id),),
                    ).fetchone()[0]
                )
                if occupied_res >= int(res_row["capacity"]):
                    continue
        return opt_id
    return None


class CoreChannelBridge:
    """Conecta comandos validados de texto o eco escrito confirmado con ``AssignmentService``."""

    def __init__(self, resolver: ChannelIdentityResolver) -> None:
        self._resolver = resolver

    def execute_command(
        self,
        database_path: Path,
        *,
        clock: Clock,
        subject_ref: str,
        raw_phone: str | None,
        parsed: ParsedCommand,
        provider_event_id: str,
        language: str = "es",
        explicit_identity: tuple[str, str] | None = None,
    ) -> CoreCommandExecutionResult:
        lang = normalize_language_code(language) or "es"
        conn = connect(database_path)
        try:
            if explicit_identity is not None:
                exp_tenant, exp_worker = explicit_identity
                wrow = conn.execute(
                    "SELECT tenant_id, id FROM workers WHERE tenant_id = ? AND id = ? AND active = 1 LIMIT 1",
                    (exp_tenant, exp_worker),
                ).fetchone()
                identity = (str(wrow["tenant_id"]), str(wrow["id"])) if wrow is not None else None
            else:
                identity = self._resolver.resolve_worker(
                    conn,
                    subject_ref=subject_ref,
                    raw_phone=raw_phone,
                )
            if identity is None:
                return CoreCommandExecutionResult(handled_by_core=False)

            tenant_id, worker_id = identity
            resolved_faena_id = parsed.faena_code
            if parsed.faena_code:
                frow = conn.execute(
                    "SELECT id FROM faenas WHERE tenant_id = ? AND LOWER(id) = LOWER(?) LIMIT 1",
                    (tenant_id, parsed.faena_code),
                ).fetchone()
                if frow is not None:
                    resolved_faena_id = str(frow["id"])

            if parsed.kind == CommandKind.ACCEPT and resolved_faena_id:
                return self._handle_accept(
                    conn,
                    clock,
                    tenant_id=tenant_id,
                    worker_id=worker_id,
                    faena_id=resolved_faena_id,
                    provider_event_id=provider_event_id,
                    lang=lang,
                )

            if parsed.kind == CommandKind.DECLINE and resolved_faena_id:
                return self._handle_decline(
                    conn,
                    clock,
                    tenant_id=tenant_id,
                    worker_id=worker_id,
                    faena_id=resolved_faena_id,
                    lang=lang,
                )

            if parsed.kind == CommandKind.CANCEL_REQUEST and resolved_faena_id:
                return self._handle_cancel_request(
                    conn,
                    tenant_id=tenant_id,
                    worker_id=worker_id,
                    faena_id=resolved_faena_id,
                    lang=lang,
                )

            if parsed.kind == CommandKind.CANCEL_CONFIRM and resolved_faena_id:
                return self._handle_cancel_confirm(
                    conn,
                    clock,
                    tenant_id=tenant_id,
                    worker_id=worker_id,
                    faena_id=resolved_faena_id,
                    lang=lang,
                )

            if parsed.kind == CommandKind.STATUS:
                return self._handle_status(
                    conn,
                    tenant_id=tenant_id,
                    worker_id=worker_id,
                    faena_id=resolved_faena_id,
                    lang=lang,
                )

            return CoreCommandExecutionResult(handled_by_core=False)
        finally:
            conn.close()

    def _handle_accept(
        self,
        conn: sqlite3.Connection,
        clock: Clock,
        *,
        tenant_id: str,
        worker_id: str,
        faena_id: str,
        provider_event_id: str,
        lang: str,
    ) -> CoreCommandExecutionResult:
        row = conn.execute(
            "SELECT a.id, a.state, f.terms_version, f.location_label "
            "FROM assignments a JOIN faenas f ON f.id = a.faena_id "
            "WHERE a.tenant_id = ? AND a.worker_id = ? AND a.faena_id = ? "
            "AND a.state IN ('OFERTA_ENVIADA', 'EN_ESPERA', 'CONFIRMADA') "
            "ORDER BY a.created_at DESC LIMIT 1",
            (tenant_id, worker_id, faena_id),
        ).fetchone()
        if row is None:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("no_open_offer", language=lang, faena_id=faena_id),
            )

        transport_id = _pick_available_transport(conn, faena_id)
        try:
            result = cupos.accept(
                conn,
                clock,
                assignment_id=str(row["id"]),
                worker_id=worker_id,
                tenant_id=tenant_id,
                terms_version=int(row["terms_version"]),
                opt_in_waitlist=True,
                transport_option_id=transport_id,
                explicit_acceptance=True,
                idempotency_key=f"wa:{provider_event_id}",
            )
        except YuntaError as exc:
            if exc.code is ErrorCode.CAPACITY_EXCEEDED and transport_id is not None:
                try:
                    result = cupos.accept(
                        conn,
                        clock,
                        assignment_id=str(row["id"]),
                        worker_id=worker_id,
                        tenant_id=tenant_id,
                        terms_version=int(row["terms_version"]),
                        opt_in_waitlist=True,
                        transport_option_id=None,
                        explicit_acceptance=True,
                        idempotency_key=f"wa:{provider_event_id}:notr",
                    )
                except YuntaError as inner_exc:
                    return self._map_accept_error(inner_exc, str(row["id"]), faena_id, lang)
            else:
                return self._map_accept_error(exc, str(row["id"]), faena_id, lang)

        state = str(result["state"])
        receipt_id = result["receipt"]["id"] if result.get("receipt") else None
        if state == "CONFIRMADA":
            reply = render_system_message(
                "slot_confirmed",
                language=lang,
                faena_id=faena_id,
                receipt_id=receipt_id or "-",
                location=str(row["location_label"]),
            )
        elif state == "EN_ESPERA":
            reply = render_system_message("slot_waitlisted", language=lang, faena_id=faena_id)
        else:
            reply = render_system_message("no_open_offer", language=lang, faena_id=faena_id)

        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=reply,
            assignment_id=str(result["id"]),
            assignment_state=state,
            receipt_id=receipt_id,
        )

    def _map_accept_error(
        self, exc: YuntaError, assignment_id: str, faena_id: str, lang: str
    ) -> CoreCommandExecutionResult:
        if exc.code is ErrorCode.DOUBLE_COMMITMENT:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("slot_double_commitment", language=lang, faena_id=faena_id),
                assignment_id=assignment_id,
                assignment_state="BLOQUEADA",
            )
        if exc.code is ErrorCode.OFFER_EXPIRED:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("slot_expired", language=lang, faena_id=faena_id),
                assignment_id=assignment_id,
                assignment_state="EXPIRADA",
            )
        if exc.code is ErrorCode.TERMS_CHANGED:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("slot_terms_changed", language=lang, faena_id=faena_id),
                assignment_id=assignment_id,
            )
        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=render_system_message("no_open_offer", language=lang, faena_id=faena_id),
            assignment_id=assignment_id,
        )

    def _handle_decline(
        self,
        conn: sqlite3.Connection,
        clock: Clock,
        *,
        tenant_id: str,
        worker_id: str,
        faena_id: str,
        lang: str,
    ) -> CoreCommandExecutionResult:
        row = conn.execute(
            "SELECT id FROM assignments "
            "WHERE tenant_id = ? AND worker_id = ? AND faena_id = ? "
            "AND state IN ('OFERTA_ENVIADA', 'EN_ESPERA') "
            "ORDER BY created_at DESC LIMIT 1",
            (tenant_id, worker_id, faena_id),
        ).fetchone()
        if row is None:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("no_open_offer", language=lang, faena_id=faena_id),
            )
        result = cupos.decline(
            conn,
            clock,
            assignment_id=str(row["id"]),
            worker_id=worker_id,
            tenant_id=tenant_id,
            reason="WORKER_DECLINED_CHANNEL",
        )
        recovered = recovery_svc.recover(conn, clock, tenant_id=tenant_id, faena_id=faena_id)
        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=render_system_message("slot_declined", language=lang, faena_id=faena_id),
            assignment_id=str(result["id"]),
            assignment_state=str(result["state"]),
            should_dispatch_outbox=bool(recovered),
        )

    def _handle_cancel_request(
        self,
        conn: sqlite3.Connection,
        *,
        tenant_id: str,
        worker_id: str,
        faena_id: str,
        lang: str,
    ) -> CoreCommandExecutionResult:
        """D4 paso 1: no libera el cupo todavía; exige confirmación explícita SI CANCELO / WI ANILE."""
        row = conn.execute(
            "SELECT id FROM assignments "
            "WHERE tenant_id = ? AND worker_id = ? AND faena_id = ? AND state = 'CONFIRMADA' "
            "ORDER BY created_at DESC LIMIT 1",
            (tenant_id, worker_id, faena_id),
        ).fetchone()
        if row is None:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("no_confirmed_slot", language=lang, faena_id=faena_id),
            )
        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=render_system_message("cancel_ask_confirm", language=lang, faena_id=faena_id),
            reply_buttons=cancel_confirm_buttons(faena_id, language=lang),
            assignment_id=str(row["id"]),
            assignment_state="CONFIRMADA",
        )

    def _handle_cancel_confirm(
        self,
        conn: sqlite3.Connection,
        clock: Clock,
        *,
        tenant_id: str,
        worker_id: str,
        faena_id: str,
        lang: str,
    ) -> CoreCommandExecutionResult:
        """D4 paso 2: cancela, abre vacante y dispara recuperación FIFO automática."""
        row = conn.execute(
            "SELECT id FROM assignments "
            "WHERE tenant_id = ? AND worker_id = ? AND faena_id = ? AND state = 'CONFIRMADA' "
            "ORDER BY created_at DESC LIMIT 1",
            (tenant_id, worker_id, faena_id),
        ).fetchone()
        if row is None:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("no_confirmed_slot", language=lang, faena_id=faena_id),
            )
        result = cupos.cancel(
            conn,
            clock,
            assignment_id=str(row["id"]),
            worker_id=worker_id,
            tenant_id=tenant_id,
            reason="WORKER_CANCELLED_CHANNEL",
        )
        vacancy_id = result.get("vacancy_id")
        recovered: list[dict] = []
        if vacancy_id is not None:
            recovered = recovery_svc.recover(conn, clock, tenant_id=tenant_id, faena_id=faena_id)
        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=render_system_message("slot_cancelled", language=lang, faena_id=faena_id),
            assignment_id=str(result["id"]),
            assignment_state=str(result["state"]),
            vacancy_id=str(vacancy_id) if vacancy_id else None,
            should_dispatch_outbox=bool(recovered),
        )

    def _handle_status(
        self,
        conn: sqlite3.Connection,
        *,
        tenant_id: str,
        worker_id: str,
        faena_id: str | None,
        lang: str,
    ) -> CoreCommandExecutionResult:
        query = (
            "SELECT faena_id, state FROM assignments "
            "WHERE tenant_id = ? AND worker_id = ? "
        )
        params: list[object] = [tenant_id, worker_id]
        if faena_id:
            query += "AND faena_id = ? "
            params.append(faena_id)
        query += "ORDER BY updated_at DESC LIMIT 5"
        rows = conn.execute(query, params).fetchall()
        if not rows:
            return CoreCommandExecutionResult(
                handled_by_core=True,
                reply_text=render_system_message("status_empty", language=lang),
            )

        lines: list[str] = []
        for r in rows:
            st = str(r["state"])
            fid = str(r["faena_id"])
            if st == "EN_ESPERA":
                label = "EN_ESPERA (NO VIAJES)" if lang != "ht" else "NAN LIS DATANT (PA VWAYAJE)"
            else:
                label = st
            prefix = "Travay" if lang == "ht" else "Faena"
            lines.append(f"{prefix} {fid}: {label}")

        return CoreCommandExecutionResult(
            handled_by_core=True,
            reply_text=" | ".join(lines),
        )


def _format_outbox_text(
    conn: sqlite3.Connection,
    *,
    template_code: str,
    payload: dict[str, Any],
    language: str,
) -> str:
    lang = normalize_language_code(language) or "es"
    faena_id = str(payload.get("faena_id") or "")
    if not faena_id and payload.get("assignment_id"):
        arow = conn.execute(
            "SELECT faena_id FROM assignments WHERE id = ?",
            (str(payload["assignment_id"]),),
        ).fetchone()
        if arow is not None:
            faena_id = str(arow["faena_id"])
    faena = conn.execute("SELECT * FROM faenas WHERE id = ?", (faena_id,)).fetchone() if faena_id else None

    if template_code in {"assignment.offered", "recovery.offered"} and faena is not None:
        start_dt = policy.parse(faena["start_at"])
        end_dt = policy.parse(faena["end_at"])
        cutoff_dt = start_dt - policy.CUTOFF_BEFORE_START
        pay_text = f"{faena['declared_pay_minor']} {faena['currency']}"
        return render_canonical_offer(
            language=lang,
            faena_code=str(faena["id"]),
            date_label=start_dt.strftime("%d/%m"),
            time_window=f"{start_dt.strftime('%H:%M')}–{end_dt.strftime('%H:%M')}",
            pay_text=pay_text,
            location_label=str(faena["location_label"]),
            cutoff_label=cutoff_dt.strftime("%H:%M"),
        )

    if template_code in {"assignment.waitlisted", "assignment.no_capacity"}:
        return render_system_message("slot_waitlisted", language=lang, faena_id=faena_id or "?")

    if template_code == "assignment.confirmed":
        return render_system_message(
            "slot_confirmed",
            language=lang,
            faena_id=faena_id or "?",
            receipt_id=str(payload.get("receipt_id") or "-"),
            location=str(faena["location_label"]) if faena is not None else "-",
        )

    return f"Yunta ({template_code}) · {faena_id}".strip()


class CoreOutboxDispatcher:
    """Despacha filas pendientes de ``outbox`` por WhatsApp/simulado fuera de transacciones SQLite."""

    def __init__(
        self,
        *,
        channel_adapter: ChannelPort,
        voice_adapter: VoicePort,
        lang_store: LanguagePreferenceStore,
        resolver: ChannelIdentityResolver,
        simulated_fallback: SimulatedChannelAdapter | None = None,
    ) -> None:
        self._channel = channel_adapter
        self._voice = voice_adapter
        self._lang_store = lang_store
        self._resolver = resolver
        self._simulated_fallback = simulated_fallback or SimulatedChannelAdapter()

    async def dispatch_pending(
        self,
        database_path: Path,
        *,
        clock: Clock,
        include_tts_audio: bool = False,
        interactive_buttons: bool = False,
        only_templates: set[str] | None = None,
        limit: int = 50,
    ) -> dict[str, int]:
        now = clock.now()
        # 1. Leer filas pendientes y construir mensajes en una conexión corta (sin HTTP dentro).
        conn = connect(database_path)
        try:
            rows = conn.execute(
                "SELECT * FROM outbox WHERE state = 'PENDING' "
                "OR (state = 'FAILED' AND (next_retry_at IS NULL OR next_retry_at <= ?)) "
                "ORDER BY created_at, id LIMIT ?",
                (iso(now), limit),
            ).fetchall()
            prepared: list[dict[str, Any]] = []
            for row in rows:
                template_code = str(row["template_code"])
                if only_templates is not None and template_code not in only_templates:
                    continue
                suppression = offer_suppression_reason(conn, row, now=now)
                if suppression is not None:
                    suppress_outbox(conn, clock, row, reason=suppression)
                    continue
                payload = json.loads(row["payload_minimal"] or "{}")
                worker_id = str(row["recipient_ref"])
                phone = self._resolver.resolve_phone_for_worker(worker_id)
                wrow = conn.execute("SELECT language FROM workers WHERE id = ?", (worker_id,)).fetchone()
                worker_default_lang = normalize_language_code(wrow["language"] if wrow else None) or "es"
                subject_ref = mask_subject_ref(phone) if phone else worker_id
                target_lang = self._lang_store.get_preference(subject_ref, default=worker_default_lang)
                faena_id = str(payload.get("faena_id") or "")
                if not faena_id and payload.get("assignment_id"):
                    arow = conn.execute(
                        "SELECT faena_id FROM assignments WHERE id = ?",
                        (str(payload["assignment_id"]),),
                    ).fetchone()
                    if arow is not None:
                        faena_id = str(arow["faena_id"])
                text = _format_outbox_text(
                    conn,
                    template_code=template_code,
                    payload=payload,
                    language=target_lang,
                )
                prepared.append(
                    {
                        "outbox_id": str(row["id"]),
                        "dedupe_key": str(row["dedupe_key"]),
                        "template_code": template_code,
                        "faena_id": faena_id,
                        "worker_id": worker_id,
                        "phone": phone,
                        "language": target_lang,
                        "text": text,
                    }
                )
        finally:
            conn.close()

        counts = {"sent": 0, "failed": 0, "unknown": 0, "audio_sent": 0}
        # 2. Despachar HTTP fuera de toda transacción SQLite.
        for item in prepared:
            if item["template_code"] in {"assignment.offered", "recovery.offered"}:
                conn_check = connect(database_path)
                try:
                    outbox_row = conn_check.execute(
                        "SELECT * FROM outbox WHERE id = ?", (item["outbox_id"],)
                    ).fetchone()
                    suppression = (
                        offer_suppression_reason(conn_check, outbox_row, now=clock.now())
                        if outbox_row is not None
                        else "ASSIGNMENT_NOT_FOUND"
                    )
                    if suppression is not None and outbox_row is not None:
                        suppress_outbox(conn_check, clock, outbox_row, reason=suppression)
                finally:
                    conn_check.close()
                if suppression is not None:
                    continue
            use_live = bool(item["phone"]) and _is_live_channel_adapter(self._channel)
            target_adapter: ChannelPort = self._channel if use_live else self._simulated_fallback
            recipient = item["phone"] if use_live else item["worker_id"]
            use_buttons = (
                isinstance(self._channel, WhatsAppCloudAdapter)
                and interactive_buttons
                and item["template_code"] in {"assignment.offered", "recovery.offered"}
                and bool(item["faena_id"])
            )
            outbound = OutboundMessage(
                outbox_id=item["outbox_id"],
                dedupe_key=item["dedupe_key"],
                recipient_ref=recipient,
                kind="BUTTONS" if use_buttons else "TEXT",
                text=item["text"],
                buttons=offer_action_buttons(item["faena_id"], language=item["language"]) if use_buttons else (),
                locale=item["language"],
                correlation_id=item["outbox_id"],
                epoch="demo",
            )
            send_res = await target_adapter.send(outbound)

            if (
                send_res.status == "SUBMITTED"
                and include_tts_audio
                and isinstance(self._channel, WhatsAppCloudAdapter)
                and item["template_code"] in {"assignment.offered", "recovery.offered"}
            ):
                tts = await self._voice.synthesize(
                    SynthesizeInput(text=item["text"], locale=item["language"], output_format="ogg")
                )
                if tts.status == "OK" and tts.audio_bytes:
                    audio_msg = OutboundMessage(
                        outbox_id=f"aud_{uuid.uuid4().hex[:10]}",
                        dedupe_key=f"{item['dedupe_key']}:audio",
                        recipient_ref=recipient,
                        kind="AUDIO",
                        audio_bytes=tts.audio_bytes,
                        audio_mime=tts.content_type or "audio/ogg",
                        locale=item["language"],
                        correlation_id=item["outbox_id"],
                        epoch="demo",
                    )
                    audio_res = await target_adapter.send(audio_msg)
                    if audio_res.status == "SUBMITTED":
                        counts["audio_sent"] += 1

            # 3. Persistir estado honesto de outbox en transacción corta.
            if send_res.status == "SUBMITTED":
                new_state = "SENT"
                next_retry = None
                counts["sent"] += 1
            elif send_res.status == "FAILED":
                new_state = "FAILED"
                next_retry = iso(now + _RETRY_DELAY) if send_res.retryable else None
                counts["failed"] += 1
            else:
                new_state = "UNKNOWN"
                next_retry = None
                counts["unknown"] += 1

            conn_upd = connect(database_path)
            try:
                with write_tx(conn_upd):
                    conn_upd.execute(
                        "UPDATE outbox SET state = ?, attempts = attempts + 1, "
                        "provider_message_id = ?, next_retry_at = ? WHERE id = ?",
                        (new_state, send_res.provider_message_id, next_retry, item["outbox_id"]),
                    )
            finally:
                conn_upd.close()

        return counts


async def schedule_outbox_dispatch(
    app_state: Any,
    clock: Clock,
    *,
    only_templates: set[str] | None = None,
) -> None:
    """Despacha outbox en segundo plano cuando WHATSAPP_AUTO_DISPATCH y WhatsApp Cloud están activos."""
    settings = getattr(app_state, "settings", None)
    channel_adapter = getattr(app_state, "channel_adapter", None)
    voice_adapter = getattr(app_state, "voice_adapter", None)
    lang_store = getattr(app_state, "lang_store", None)
    resolver = getattr(app_state, "identity_resolver", None)
    if (
        settings is None
        or not getattr(settings, "whatsapp_auto_dispatch", False)
        or not _is_live_channel_adapter(channel_adapter)
        or not channel_adapter.is_configured
        or voice_adapter is None
        or lang_store is None
        or resolver is None
    ):
        return

    dispatcher = CoreOutboxDispatcher(
        channel_adapter=channel_adapter,
        voice_adapter=voice_adapter,
        lang_store=lang_store,
        resolver=resolver,
    )
    try:
        await dispatcher.dispatch_pending(
            settings.database_path,
            clock=clock,
            include_tts_audio=bool(settings.voice_enabled and settings.voice_tts_reply_enabled),
            interactive_buttons=bool(getattr(settings, "whatsapp_interactive_buttons", False)),
            only_templates=only_templates,
        )
    except Exception as exc:  # pragma: no cover - defensa de background task sin filtrar secretos
        logger.warning("Fallo en auto-despacho de outbox (%s)", type(exc).__name__)


class CoreVoicePortBridge:
    """Puente conforme al protocolo ``yunta.contracts.ports.VoicePort`` para ``PortRegistry``."""

    capability = Capability.VOICE

    def __init__(self, *, enabled: bool) -> None:
        self._enabled = enabled

    def available(self) -> bool:
        return self._enabled

    def transcribe(self, audio: bytes) -> str:  # pragma: no cover - la vía operativa es async
        raise YuntaError(
            ErrorCode.PROVIDER_UNAVAILABLE,
            "Usa la vía asíncrona ElevenLabsVoiceAdapter para transcripción D23",
        )


class CoreChannelPortBridge:
    """Puente conforme al protocolo ``yunta.contracts.ports.ChannelPort`` para ``PortRegistry``."""

    capability = Capability.CHANNEL

    def __init__(self, *, configured: bool) -> None:
        self._configured = configured

    def available(self) -> bool:
        return self._configured

    def send(
        self, recipient_ref: str, template_code: str, payload: dict[str, Any]
    ) -> CoreSendResult:  # pragma: no cover - la vía operativa es CoreOutboxDispatcher async
        return CoreSendResult(DeliveryState.UNKNOWN, error="USE_ASYNC_OUTBOX_DISPATCHER")
