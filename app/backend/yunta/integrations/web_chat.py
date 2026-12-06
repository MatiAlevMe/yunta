"""Canal de chat en vivo embebido en Yunta conectado al Core, outbox y voz D23 (es/ht).

No agrega dependencias ni modifica migraciones 001–010; usa SQLite (`web_channel_messages`),
``CoreChannelBridge``, ``VoiceCommandOrchestrator`` y ``LanguagePreferenceStore`` respetando
estrictamente el aislamiento por ``tenant_id``/``worker_id`` y sin exponer rutas ``/api/voice/*``.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from yunta.contracts.clock import Clock, iso
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.db import connect, write_tx
from yunta.integrations.command_parser import (
    CommandKind,
    ParsedCommand,
    VoiceCommandOrchestrator,
    VoiceEchoStore,
    parse_deterministic_command,
)
from yunta.integrations.contracts import TranscribeInput, VoicePort
from yunta.integrations.core_bridge import (
    ChannelIdentityResolver,
    CoreChannelBridge,
    _format_outbox_text,
)
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationPort,
    language_display_name,
    normalize_language_code,
    offer_action_buttons,
    render_system_message,
    voice_echo_buttons,
)
from yunta.jobs.outbox import offer_suppression_reason, suppress_outbox

MAX_WEB_AUDIO_BYTES = 10 * 1024 * 1024

WEB_CHAT_SCHEMA = """
CREATE TABLE IF NOT EXISTS web_channel_messages (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    worker_id TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('INBOUND', 'OUTBOUND')),
    sender_role TEXT NOT NULL CHECK (sender_role IN ('WORKER', 'CONTRACTOR', 'SYSTEM')),
    kind TEXT NOT NULL CHECK (kind IN ('TEXT', 'AUDIO_TRANSCRIPT', 'OFFER', 'SYSTEM')),
    text TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'es',
    buttons_json TEXT NOT NULL DEFAULT '[]',
    source_outbox_id TEXT UNIQUE,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_web_chat_worker
    ON web_channel_messages (tenant_id, worker_id, created_at, id);
"""


def web_subject_ref(tenant_id: str, worker_id: str) -> str:
    """Identificador interno estable sin PII para idioma y eco de voz por trabajador."""
    return f"web:{tenant_id}:{worker_id}"


def _serialize_buttons(buttons: tuple[tuple[str, str], ...]) -> list[dict[str, str]]:
    return [{"id": str(btn_id), "title": str(title)} for btn_id, title in buttons if btn_id]


def _deserialize_row(row: sqlite3.Row) -> dict[str, Any]:
    try:
        raw_buttons = json.loads(row["buttons_json"] or "[]")
    except ValueError:
        raw_buttons = []
    buttons = [
        {"id": str(b["id"]), "title": str(b["title"])}
        for b in raw_buttons
        if isinstance(b, dict) and b.get("id")
    ]
    return {
        "id": str(row["id"]),
        "tenant_id": str(row["tenant_id"]),
        "worker_id": str(row["worker_id"]),
        "direction": str(row["direction"]),
        "sender_role": str(row["sender_role"]),
        "kind": str(row["kind"]),
        "text": str(row["text"]),
        "language": str(row["language"]),
        "buttons": buttons,
        "created_at": str(row["created_at"]),
    }


class WebChatStore:
    """Persistencia SQLite de mensajes e hilos del chat operativo embebido."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path
        self._schema_ready = False

    def ensure_schema(self) -> None:
        if self._schema_ready:
            return
        conn = connect(self._database_path)
        try:
            conn.executescript(WEB_CHAT_SCHEMA)
            self._schema_ready = True
        finally:
            conn.close()

    def append_message(
        self,
        tenant_id: str,
        worker_id: str,
        *,
        direction: str,
        sender_role: str,
        kind: str,
        text: str,
        language: str = "es",
        buttons: tuple[tuple[str, str], ...] = (),
        source_outbox_id: str | None = None,
        created_at: datetime | str | None = None,
    ) -> dict[str, Any]:
        self.ensure_schema()
        msg_id = f"wchat_{uuid.uuid4().hex[:14]}"
        ts = (
            created_at
            if isinstance(created_at, str)
            else iso(created_at or datetime.now(UTC))
        )
        lang = normalize_language_code(language) or "es"
        btn_json = json.dumps(_serialize_buttons(buttons), ensure_ascii=False)
        conn = connect(self._database_path)
        try:
            with write_tx(conn):
                if source_outbox_id:
                    conn.execute(
                        "INSERT OR IGNORE INTO web_channel_messages "
                        "(id, tenant_id, worker_id, direction, sender_role, kind, text, language, "
                        "buttons_json, source_outbox_id, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            msg_id,
                            tenant_id,
                            worker_id,
                            direction,
                            sender_role,
                            kind,
                            text,
                            lang,
                            btn_json,
                            source_outbox_id,
                            ts,
                        ),
                    )
                    row = conn.execute(
                        "SELECT * FROM web_channel_messages WHERE source_outbox_id = ?",
                        (source_outbox_id,),
                    ).fetchone()
                else:
                    conn.execute(
                        "INSERT INTO web_channel_messages "
                        "(id, tenant_id, worker_id, direction, sender_role, kind, text, language, "
                        "buttons_json, source_outbox_id, created_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)",
                        (
                            msg_id,
                            tenant_id,
                            worker_id,
                            direction,
                            sender_role,
                            kind,
                            text,
                            lang,
                            btn_json,
                            ts,
                        ),
                    )
                    row = conn.execute(
                        "SELECT * FROM web_channel_messages WHERE id = ?",
                        (msg_id,),
                    ).fetchone()
            assert row is not None
            return _serialize_row_with_fallback(row)
        finally:
            conn.close()

    def list_messages(
        self,
        tenant_id: str,
        worker_id: str,
        *,
        limit: int = 80,
    ) -> list[dict[str, Any]]:
        self.ensure_schema()
        conn = connect(self._database_path)
        try:
            rows = conn.execute(
                "SELECT * FROM web_channel_messages "
                "WHERE tenant_id = ? AND worker_id = ? "
                "ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (tenant_id, worker_id, max(1, min(limit, 200))),
            ).fetchall()
            return [_deserialize_row(row) for row in reversed(rows)]
        finally:
            conn.close()

    def list_threads(
        self,
        tenant_id: str,
        lang_store: LanguagePreferenceStore,
    ) -> list[dict[str, Any]]:
        self.ensure_schema()
        conn = connect(self._database_path)
        try:
            workers = conn.execute(
                "SELECT id, alias, language FROM workers "
                "WHERE tenant_id = ? AND active = 1 ORDER BY id",
                (tenant_id,),
            ).fetchall()
            threads: list[dict[str, Any]] = []
            for w in workers:
                wid = str(w["id"])
                default_lang = normalize_language_code(str(w["language"])) or "es"
                pref_lang = lang_store.get_preference(
                    web_subject_ref(tenant_id, wid),
                    default=default_lang,
                )
                count_row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM web_channel_messages "
                    "WHERE tenant_id = ? AND worker_id = ?",
                    (tenant_id, wid),
                ).fetchone()
                last_row = conn.execute(
                    "SELECT text, created_at, sender_role FROM web_channel_messages "
                    "WHERE tenant_id = ? AND worker_id = ? "
                    "ORDER BY created_at DESC, rowid DESC LIMIT 1",
                    (tenant_id, wid),
                ).fetchone()
                open_row = conn.execute(
                    "SELECT 1 FROM assignments "
                    "WHERE tenant_id = ? AND worker_id = ? AND state = 'OFERTA_ENVIADA' LIMIT 1",
                    (tenant_id, wid),
                ).fetchone()
                threads.append(
                    {
                        "worker_id": wid,
                        "alias": str(w["alias"]),
                        "language": pref_lang,
                        "message_count": int(count_row["cnt"]) if count_row else 0,
                        "last_message_text": str(last_row["text"]) if last_row else None,
                        "last_message_at": str(last_row["created_at"]) if last_row else None,
                        "last_sender_role": str(last_row["sender_role"]) if last_row else None,
                        "has_open_offer": open_row is not None,
                    }
                )
            threads.sort(
                key=lambda item: (item["last_message_at"] or "", item["worker_id"]),
                reverse=True,
            )
            return threads
        finally:
            conn.close()


def _serialize_row_with_fallback(row: sqlite3.Row) -> dict[str, Any]:
    return _deserialize_row(row)


def require_worker_in_tenant(
    database_path: Path,
    tenant_id: str,
    worker_id: str,
) -> tuple[str, str]:
    """Verifica que el trabajador exista y pertenezca al tenant; retorna (worker_id, default_lang)."""
    conn = connect(database_path)
    try:
        row = conn.execute(
            "SELECT id, language FROM workers WHERE tenant_id = ? AND id = ? AND active = 1 LIMIT 1",
            (tenant_id, worker_id),
        ).fetchone()
        if row is None:
            raise YuntaError(ErrorCode.NOT_FOUND, f"Trabajador {worker_id} no encontrado en el tenant")
        default_lang = normalize_language_code(str(row["language"])) or "es"
        return str(row["id"]), default_lang
    finally:
        conn.close()


def sync_outbox_to_web_chat(
    database_path: Path,
    store: WebChatStore,
    lang_store: LanguagePreferenceStore,
    *,
    clock: Clock,
    tenant_id: str,
    worker_id: str | None = None,
) -> int:
    """Espeja ofertas y avisos pendientes del Core (`outbox`) al hilo de chat del trabajador."""
    store.ensure_schema()
    conn = connect(database_path)
    try:
        query = (
            "SELECT o.*, w.language "
            "FROM outbox o "
            "JOIN workers w ON w.tenant_id = o.tenant_id AND w.id = o.recipient_ref "
            "LEFT JOIN web_channel_messages m ON m.source_outbox_id = o.id "
            "WHERE o.tenant_id = ? AND w.active = 1 AND m.id IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM outbox_suppressions s WHERE s.outbox_id = o.id) "
        )
        params: list[object] = [tenant_id]
        if worker_id is not None:
            query += "AND o.recipient_ref = ? "
            params.append(worker_id)
        query += "ORDER BY o.created_at ASC, o.id ASC LIMIT 100"
        rows = conn.execute(query, params).fetchall()
        pending_items: list[dict[str, Any]] = []
        for row in rows:
            reason = offer_suppression_reason(conn, row, now=clock.now())
            if reason is not None:
                suppress_outbox(conn, clock, row, reason=reason)
                continue
            wid = str(row["recipient_ref"])
            default_lang = normalize_language_code(str(row["language"])) or "es"
            lang = lang_store.get_preference(web_subject_ref(tenant_id, wid), default=default_lang)
            try:
                payload = json.loads(row["payload_minimal"] or "{}")
            except ValueError:
                payload = {}
            template_code = str(row["template_code"])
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
                language=lang,
            )
            buttons: tuple[tuple[str, str], ...] = ()
            kind = "SYSTEM"
            if template_code in {"assignment.offered", "recovery.offered"} and faena_id:
                buttons = offer_action_buttons(faena_id, language=lang)
                kind = "OFFER"
            pending_items.append(
                {
                    "worker_id": wid,
                    "source_outbox_id": str(row["id"]),
                    "kind": kind,
                    "text": text,
                    "language": lang,
                    "buttons": buttons,
                    "created_at": str(row["created_at"]),
                }
            )
    finally:
        conn.close()

    inserted = 0
    for item in pending_items:
        store.append_message(
            tenant_id,
            item["worker_id"],
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind=item["kind"],
            text=item["text"],
            language=item["language"],
            buttons=item["buttons"],
            source_outbox_id=item["source_outbox_id"],
            created_at=item["created_at"],
        )
        inserted += 1
    return inserted


def _quick_help_buttons(language: str) -> tuple[tuple[str, str], ...]:
    if language == "ht":
        return (("ESTATI", "Eta mwen"), ("AYUDA", "Èd"))
    return (("ESTADO", "Ver estado"), ("AYUDA", "Ayuda"))


async def _format_contractor_text_for_worker(
    clean_text: str,
    *,
    worker_lang: str,
    translator: TranslationPort | None,
) -> str:
    """Agrega traducción al idioma del trabajador cuando el contratista escribe o dicta en español."""
    if worker_lang != "es" and translator is not None and getattr(translator, "is_configured", False):
        tr = await translator.translate(clean_text, source_lang="es", target_lang=worker_lang)
        if tr.status == "OK" and tr.translated_text and tr.translated_text.strip() != clean_text.strip():
            lang_name = language_display_name(worker_lang, in_language="es")
            return f"{clean_text}\n[{lang_name}: {tr.translated_text}]"
    return clean_text


async def handle_web_chat_text(
    *,
    database_path: Path,
    clock: Clock,
    store: WebChatStore,
    lang_store: LanguagePreferenceStore,
    echo_store: VoiceEchoStore,
    resolver: ChannelIdentityResolver,
    translator: TranslationPort,
    tenant_id: str,
    worker_id: str,
    default_worker_lang: str,
    actor_role: str,
    text: str,
    explicit_language: str | None = None,
) -> bool:
    """Procesa un mensaje escrito en el chat embebido y retorna si mutó el Core."""
    clean_text = (text or "").strip()
    if not clean_text:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "El mensaje no puede estar vacío")
    now = clock.now()
    subject_ref = web_subject_ref(tenant_id, worker_id)

    if explicit_language:
        norm_explicit = normalize_language_code(explicit_language)
        if norm_explicit in {"es", "ht"}:
            lang_store.set_preference(subject_ref, norm_explicit, explicit=True, now=now)

    worker_lang = lang_store.get_preference(subject_ref, default=default_worker_lang)

    if actor_role in {"CONTRACTOR", "SYSTEM"}:
        final_text = await _format_contractor_text_for_worker(
            clean_text,
            worker_lang=worker_lang,
            translator=translator,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="CONTRACTOR",
            kind="TEXT",
            text=final_text,
            language=worker_lang,
            created_at=now,
        )
        return False

    # Mensaje entrante del trabajador
    store.append_message(
        tenant_id,
        worker_id,
        direction="INBOUND",
        sender_role="WORKER",
        kind="TEXT",
        text=clean_text,
        language=worker_lang,
        created_at=now,
    )

    active_pending = echo_store.get_active_for_subject(subject_ref, now=now)
    parsed = parse_deterministic_command(
        clean_text,
        allow_echo_shortcut=active_pending is not None,
    )

    if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
        saved_lang = lang_store.set_preference(
            subject_ref,
            parsed.target_language,
            explicit=True,
            now=now,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message(
                "language_updated",
                language=saved_lang,
                lang_name=language_display_name(saved_lang, in_language=saved_lang),
            ),
            language=saved_lang,
            buttons=_quick_help_buttons(saved_lang),
            created_at=clock.now(),
        )
        return False

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CONFIRM:
        resolved = echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CONFIRMED",
            now=now,
        )
        if resolved is None or resolved.status != "CONFIRMED":
            store.append_message(
                tenant_id,
                worker_id,
                direction="OUTBOUND",
                sender_role="SYSTEM",
                kind="SYSTEM",
                text=render_system_message("echo_expired", language=worker_lang),
                language=worker_lang,
                created_at=clock.now(),
            )
            return False
        confirmed_cmd = ParsedCommand(
            kind=resolved.intent_kind,
            faena_code=resolved.faena_code,
            normalized_text=resolved.summary_text,
            reason_code="voice_echo_confirmed",
        )
        return _execute_core_chat_command(
            database_path=database_path,
            clock=clock,
            store=store,
            lang_store=lang_store,
            resolver=resolver,
            tenant_id=tenant_id,
            worker_id=worker_id,
            subject_ref=subject_ref,
            parsed=confirmed_cmd,
            event_id=f"web:{uuid.uuid4().hex[:12]}",
            worker_lang=worker_lang,
        )

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CANCEL:
        echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CANCELLED",
            now=now,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message("echo_cancelled", language=worker_lang),
            language=worker_lang,
            created_at=clock.now(),
        )
        return False

    if parsed.kind == CommandKind.HELP:
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message("help", language=worker_lang),
            language=worker_lang,
            buttons=_quick_help_buttons(worker_lang),
            created_at=clock.now(),
        )
        return False

    if parsed.kind in {
        CommandKind.ACCEPT,
        CommandKind.DECLINE,
        CommandKind.CANCEL_REQUEST,
        CommandKind.CANCEL_CONFIRM,
        CommandKind.STATUS,
    }:
        return _execute_core_chat_command(
            database_path=database_path,
            clock=clock,
            store=store,
            lang_store=lang_store,
            resolver=resolver,
            tenant_id=tenant_id,
            worker_id=worker_id,
            subject_ref=subject_ref,
            parsed=parsed,
            event_id=f"web:{uuid.uuid4().hex[:12]}",
            worker_lang=worker_lang,
        )

    if parsed.kind == CommandKind.AMBIGUOUS:
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message("clarification", language=worker_lang),
            language=worker_lang,
            buttons=_quick_help_buttons(worker_lang),
            created_at=clock.now(),
        )
        return False

    # Conversación libre trabajador -> contratista: queda visible en el hilo sin ruido.
    return False


def _execute_core_chat_command(
    *,
    database_path: Path,
    clock: Clock,
    store: WebChatStore,
    lang_store: LanguagePreferenceStore,
    resolver: ChannelIdentityResolver,
    tenant_id: str,
    worker_id: str,
    subject_ref: str,
    parsed: ParsedCommand,
    event_id: str,
    worker_lang: str,
) -> bool:
    bridge = CoreChannelBridge(resolver)
    outcome = bridge.execute_command(
        database_path,
        clock=clock,
        subject_ref=subject_ref,
        raw_phone=None,
        parsed=parsed,
        provider_event_id=event_id,
        language=worker_lang,
        explicit_identity=(tenant_id, worker_id),
    )
    if not outcome.handled_by_core:
        return False

    store.append_message(
        tenant_id,
        worker_id,
        direction="OUTBOUND",
        sender_role="SYSTEM",
        kind="SYSTEM",
        text=outcome.reply_text,
        language=worker_lang,
        buttons=outcome.reply_buttons,
        created_at=clock.now(),
    )
    if outcome.should_dispatch_outbox:
        sync_outbox_to_web_chat(
            database_path,
            store,
            lang_store,
            clock=clock,
            tenant_id=tenant_id,
            worker_id=None,
        )
    return parsed.kind != CommandKind.STATUS


async def handle_web_chat_audio(
    *,
    clock: Clock,
    settings: Any,
    voice_adapter: VoicePort,
    store: WebChatStore,
    lang_store: LanguagePreferenceStore,
    echo_store: VoiceEchoStore,
    tenant_id: str,
    worker_id: str,
    default_worker_lang: str,
    audio_bytes: bytes,
    mime_type: str,
    actor_role: str = "WORKER",
    translator: TranslationPort | None = None,
) -> dict[str, Any]:
    """Transcribe audio en memoria (D23): para contratista envía texto al hilo; para trabajador crea eco."""
    if not audio_bytes:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Audio vacío")
    if len(audio_bytes) > MAX_WEB_AUDIO_BYTES:
        raise YuntaError(ErrorCode.VALIDATION_ERROR, "Archivo de audio excede el máximo de 10 MB")

    now = clock.now()
    subject_ref = web_subject_ref(tenant_id, worker_id)
    sender_lang = lang_store.get_preference(subject_ref, default=default_worker_lang)

    if not getattr(settings, "voice_enabled", False):
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message("voice_disabled", language=sender_lang),
            language=sender_lang,
            created_at=now,
        )
        return {"transcript": None, "detected_language": None}

    stt = await voice_adapter.transcribe(
        TranscribeInput(
            audio_bytes=audio_bytes,
            mime_type=mime_type or "audio/webm",
            locale=None,
        )
    )
    if stt.status != "OK" or not stt.transcript:
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message("stt_failed", language=sender_lang),
            language=sender_lang,
            created_at=clock.now(),
        )
        return {"transcript": None, "detected_language": stt.language_code}

    if actor_role in {"CONTRACTOR", "SYSTEM"}:
        transcript_text = await _format_contractor_text_for_worker(
            stt.transcript,
            worker_lang=sender_lang,
            translator=translator,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="CONTRACTOR",
            kind="AUDIO_TRANSCRIPT",
            text=f"[Voz] {transcript_text}",
            language=sender_lang,
            created_at=now,
        )
        return {"transcript": stt.transcript, "detected_language": stt.language_code}

    sender_lang = lang_store.record_detected_language(
        subject_ref,
        stt.language_code,
        default=sender_lang,
        now=now,
    )
    store.append_message(
        tenant_id,
        worker_id,
        direction="INBOUND",
        sender_role="WORKER",
        kind="AUDIO_TRANSCRIPT",
        text=f"[Voz] {stt.transcript}",
        language=sender_lang,
        created_at=now,
    )

    parsed = parse_deterministic_command(stt.transcript, allow_echo_shortcut=False)
    if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
        saved_lang = lang_store.set_preference(
            subject_ref,
            parsed.target_language,
            explicit=True,
            now=now,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=render_system_message(
                "language_updated",
                language=saved_lang,
                lang_name=language_display_name(saved_lang, in_language=saved_lang),
            ),
            language=saved_lang,
            created_at=clock.now(),
        )
        return {"transcript": stt.transcript, "detected_language": sender_lang}

    actionable = {
        CommandKind.ACCEPT,
        CommandKind.DECLINE,
        CommandKind.CANCEL_REQUEST,
        CommandKind.CANCEL_CONFIRM,
        CommandKind.STATUS,
    }
    if parsed.kind in actionable:
        orchestrator = VoiceCommandOrchestrator(
            echo_store,
            echo_ttl_seconds=getattr(settings, "voice_echo_ttl_seconds", 180),
        )
        echo_res = orchestrator.handle_transcript(
            subject_ref=subject_ref,
            transcript=stt.transcript,
            source_event_id=f"webaudio:{uuid.uuid4().hex[:12]}",
            language=sender_lang,
            now=now,
        )
        store.append_message(
            tenant_id,
            worker_id,
            direction="OUTBOUND",
            sender_role="SYSTEM",
            kind="SYSTEM",
            text=echo_res.reply_text,
            language=sender_lang,
            buttons=voice_echo_buttons(sender_lang),
            created_at=clock.now(),
        )
        return {"transcript": stt.transcript, "detected_language": sender_lang}

    return {"transcript": stt.transcript, "detected_language": sender_lang}
