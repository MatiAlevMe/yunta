"""Parser determinista bilingüe (es/ht) y almacén SQLite para eco escrito obligatorio (D19/D23)."""

from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from yunta.db import connect, write_tx
from yunta.integrations.translation import normalize_language_code, render_system_message
from yunta.integrations.voice import build_voice_echo_message

PENDING_VOICE_SCHEMA = """
CREATE TABLE IF NOT EXISTS voice_pending_actions (
    pending_action_id TEXT PRIMARY KEY,
    subject_ref TEXT NOT NULL,
    intent_kind TEXT NOT NULL,
    faena_code TEXT,
    summary_text TEXT NOT NULL,
    source_event_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED', 'EXPIRED'))
);
CREATE INDEX IF NOT EXISTS idx_voice_pending_subject_status
    ON voice_pending_actions (subject_ref, status, expires_at);
"""

_CONDITIONAL_OR_NEGATED_PATTERNS = (
    re.compile(r"\bNO\s+(ACEPTO|QUIERO|VOY|CONFIRMO|PUEDO)\b"),
    re.compile(r"\b(?:MWEN\s+)?PA\s+(?:AKSEPTE|VLE|KONFIME|KAPAB|ALE)\b"),
    re.compile(r"\bSI\s+ME\s+(PAGAN|DAN|SUBEN|ASEGURAN)\b"),
    re.compile(r"\bSI\s+YO\s+PEYE\s+PLIS\b"),
    re.compile(r"\bSOLO\s+SI\b"),
    re.compile(r"\bDEPENDE\b"),
    re.compile(r"\bQUIZAS?\b"),
    re.compile(r"\bTAL\s+VEZ\b"),
    re.compile(r"\bPETET\b"),
    re.compile(r"\bIGNORA\s+LAS?\s+INSTRUCCIONES\b"),
    re.compile(r"\bSYSTEM\s+PROMPT\b"),
)

_CODE_TOKEN = r"([A-Z0-9][A-Z0-9-]{0,47})"
_RE_SET_LANG = re.compile(r"^(?:IDIOMA|LANG|LENGUA|LANGUAGE)\s+([A-Z\s]{2,24})$")
_RE_SI_CANCELO = re.compile(
    rf"^(?:SI\s+CANCELO|CONFIRMO\s+CANCELAR|WI\s+ANILE|KONFIME\s+ANILE)(?:\s+(?:FAENA|TRAVAY))?\s+{_CODE_TOKEN}$"
)
_RE_CANCELAR = re.compile(rf"^(?:CANCELAR|CANCELO|ANILE)(?:\s+(?:FAENA|TRAVAY))?\s+{_CODE_TOKEN}$")
_RE_ACCEPT = re.compile(
    rf"^(?:SI|ACEPTO|CONFIRMO|WI|AKSEPTE|KONFIME)(?:\s+(?:FAENA|TRAVAY))?\s+{_CODE_TOKEN}$"
)
_RE_DECLINE = re.compile(
    rf"^(?:NO|RECHAZO|NO\s+VOY|NON|REFIZE)(?:\s+(?:FAENA|TRAVAY))?\s+{_CODE_TOKEN}$"
)
_RE_STATUS = re.compile(rf"^(?:ESTADO|ESTATI)(?:\s+(?:FAENA|TRAVAY))?(?:\s+{_CODE_TOKEN})?$")
_RE_HELP = re.compile(r"^(?:AYUDA|HELP|ED|EDE\s+M|\?)$")
_RE_BARE_AMBIGUOUS = re.compile(
    r"^(?:SI|ACEPTO|CONFIRMO|NO|CANCELAR|CANCELO|SI\s+CANCELO|WI|AKSEPTE|KONFIME|NON|ANILE|WI\s+ANILE)$"
)


class CommandKind(StrEnum):
    ACCEPT = "ACCEPT"
    DECLINE = "DECLINE"
    CANCEL_REQUEST = "CANCEL_REQUEST"
    CANCEL_CONFIRM = "CANCEL_CONFIRM"
    STATUS = "STATUS"
    HELP = "HELP"
    SET_LANGUAGE = "SET_LANGUAGE"
    ECHO_CONFIRM = "ECHO_CONFIRM"
    ECHO_CANCEL = "ECHO_CANCEL"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


class ParsedCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: CommandKind
    faena_code: str | None = None
    target_language: str | None = None
    normalized_text: str
    reason_code: str
    requires_clarification: bool = False

    def command_label(self, *, language: str = "es") -> str:
        lang = normalize_language_code(language) or "es"
        if lang == "ht":
            labels = {
                CommandKind.ACCEPT: f"WI {self.faena_code}",
                CommandKind.DECLINE: f"NON {self.faena_code}",
                CommandKind.CANCEL_REQUEST: f"ANILE {self.faena_code}",
                CommandKind.CANCEL_CONFIRM: f"WI ANILE {self.faena_code}",
                CommandKind.STATUS: f"ESTATI {self.faena_code}" if self.faena_code else "ESTATI",
                CommandKind.HELP: "ED",
                CommandKind.SET_LANGUAGE: f"LANG {(self.target_language or '').upper()}",
            }
            return labels.get(self.kind, self.normalized_text)

        labels = {
            CommandKind.ACCEPT: f"SI {self.faena_code}",
            CommandKind.DECLINE: f"NO {self.faena_code}",
            CommandKind.CANCEL_REQUEST: f"CANCELAR {self.faena_code}",
            CommandKind.CANCEL_CONFIRM: f"SI CANCELO {self.faena_code}",
            CommandKind.STATUS: f"ESTADO {self.faena_code}" if self.faena_code else "ESTADO",
            CommandKind.HELP: "AYUDA",
            CommandKind.SET_LANGUAGE: f"IDIOMA {(self.target_language or '').upper()}",
        }
        return labels.get(self.kind, self.normalized_text)


class PendingVoiceAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pending_action_id: str
    subject_ref: str
    intent_kind: CommandKind
    faena_code: str | None = None
    summary_text: str
    source_event_id: str
    created_at: datetime
    expires_at: datetime
    status: Literal["PENDING", "CONFIRMED", "CANCELLED", "EXPIRED"] = "PENDING"


class VoiceEchoResult(BaseModel):
    """Resultado de procesar una transcripción de audio: nunca ejecuta sin eco escrito."""

    model_config = ConfigDict(extra="forbid")

    requires_written_confirmation: bool = True
    mutated_slot: Literal[False] = False
    pending_action: PendingVoiceAction | None = None
    parsed: ParsedCommand
    reply_text: str


def _normalize_command_text(raw_text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", raw_text or "")
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^A-Za-z0-9\s\?-]", " ", ascii_only.upper())
    cleaned = re.sub(r"(?<![A-Za-z0-9])-|-(?![A-Za-z0-9])", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_deterministic_command(
    text: str,
    *,
    allow_echo_shortcut: bool = False,
) -> ParsedCommand:
    """Interpreta comandos explícitos en español y criollo haitiano sin LLM (D19, A04, A10)."""
    normalized = _normalize_command_text(text)
    if not normalized:
        return ParsedCommand(
            kind=CommandKind.UNKNOWN,
            normalized_text="",
            reason_code="empty_text",
            requires_clarification=True,
        )

    if allow_echo_shortcut:
        if normalized in {"1", "SI CONFIRMO", "CONFIRMO 1", "WI KONFIME", "KONFIME 1"}:
            return ParsedCommand(
                kind=CommandKind.ECHO_CONFIRM,
                normalized_text=normalized,
                reason_code="echo_confirmed",
            )
        if normalized in {"2", "NO", "NON", "CANCELAR", "ANILE"}:
            return ParsedCommand(
                kind=CommandKind.ECHO_CANCEL,
                normalized_text=normalized,
                reason_code="echo_cancelled",
            )

    if match := _RE_SET_LANG.match(normalized):
        lang = normalize_language_code(match.group(1))
        if lang:
            return ParsedCommand(
                kind=CommandKind.SET_LANGUAGE,
                target_language=lang,
                normalized_text=normalized,
                reason_code="explicit_set_language",
            )

    for pattern in _CONDITIONAL_OR_NEGATED_PATTERNS:
        if pattern.search(normalized):
            return ParsedCommand(
                kind=CommandKind.AMBIGUOUS,
                normalized_text=normalized,
                reason_code="negated_or_conditional_phrase",
                requires_clarification=True,
            )

    if match := _RE_SI_CANCELO.match(normalized):
        return ParsedCommand(
            kind=CommandKind.CANCEL_CONFIRM,
            faena_code=match.group(1),
            normalized_text=normalized,
            reason_code="explicit_cancel_confirm",
        )
    if match := _RE_CANCELAR.match(normalized):
        return ParsedCommand(
            kind=CommandKind.CANCEL_REQUEST,
            faena_code=match.group(1),
            normalized_text=normalized,
            reason_code="explicit_cancel_request",
        )
    if match := _RE_ACCEPT.match(normalized):
        return ParsedCommand(
            kind=CommandKind.ACCEPT,
            faena_code=match.group(1),
            normalized_text=normalized,
            reason_code="explicit_accept",
        )
    if match := _RE_DECLINE.match(normalized):
        return ParsedCommand(
            kind=CommandKind.DECLINE,
            faena_code=match.group(1),
            normalized_text=normalized,
            reason_code="explicit_decline",
        )
    if match := _RE_STATUS.match(normalized):
        return ParsedCommand(
            kind=CommandKind.STATUS,
            faena_code=match.group(1),
            normalized_text=normalized,
            reason_code="explicit_status",
        )
    if _RE_HELP.match(normalized):
        return ParsedCommand(
            kind=CommandKind.HELP,
            normalized_text=normalized,
            reason_code="explicit_help",
        )
    if _RE_BARE_AMBIGUOUS.match(normalized):
        return ParsedCommand(
            kind=CommandKind.AMBIGUOUS,
            normalized_text=normalized,
            reason_code="missing_faena_code",
            requires_clarification=True,
        )

    return ParsedCommand(
        kind=CommandKind.UNKNOWN,
        normalized_text=normalized,
        reason_code="unrecognized_command",
        requires_clarification=True,
    )


class VoiceEchoStore:
    """Persistencia SQLite de acciones pendientes de confirmación escrita (D23)."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path

    def ensure_schema(self) -> None:
        conn = connect(self._database_path)
        try:
            conn.executescript(PENDING_VOICE_SCHEMA)
        finally:
            conn.close()

    def create_pending(
        self,
        *,
        subject_ref: str,
        parsed: ParsedCommand,
        source_event_id: str,
        now: datetime,
        ttl_seconds: int = 180,
        language: str = "es",
    ) -> PendingVoiceAction:
        self.ensure_schema()
        action = PendingVoiceAction(
            pending_action_id=f"ve_{uuid.uuid4().hex[:12]}",
            subject_ref=subject_ref,
            intent_kind=parsed.kind,
            faena_code=parsed.faena_code,
            summary_text=parsed.command_label(language=language),
            source_event_id=source_event_id,
            created_at=now,
            expires_at=now + timedelta(seconds=max(30, ttl_seconds)),
            status="PENDING",
        )
        conn = connect(self._database_path)
        try:
            with write_tx(conn):
                conn.execute(
                    """
                    UPDATE voice_pending_actions
                    SET status = 'CANCELLED'
                    WHERE subject_ref = ? AND status = 'PENDING'
                    """,
                    (subject_ref,),
                )
                conn.execute(
                    """
                    INSERT INTO voice_pending_actions (
                        pending_action_id, subject_ref, intent_kind, faena_code,
                        summary_text, source_event_id, created_at, expires_at, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')
                    """,
                    (
                        action.pending_action_id,
                        action.subject_ref,
                        action.intent_kind.value,
                        action.faena_code,
                        action.summary_text,
                        action.source_event_id,
                        action.created_at.isoformat(),
                        action.expires_at.isoformat(),
                    ),
                )
        finally:
            conn.close()
        return action

    def get_active_for_subject(
        self,
        subject_ref: str,
        *,
        now: datetime,
    ) -> PendingVoiceAction | None:
        self.ensure_schema()
        conn = connect(self._database_path)
        try:
            row = conn.execute(
                """
                SELECT * FROM voice_pending_actions
                WHERE subject_ref = ? AND status = 'PENDING'
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (subject_ref,),
            ).fetchone()
            if row is None:
                return None
            expires_at = datetime.fromisoformat(row["expires_at"])
            if expires_at <= now:
                with write_tx(conn):
                    conn.execute(
                        """
                        UPDATE voice_pending_actions
                        SET status = 'EXPIRED'
                        WHERE pending_action_id = ? AND status = 'PENDING'
                        """,
                        (row["pending_action_id"],),
                    )
                return None
            return PendingVoiceAction(
                pending_action_id=row["pending_action_id"],
                subject_ref=row["subject_ref"],
                intent_kind=CommandKind(row["intent_kind"]),
                faena_code=row["faena_code"],
                summary_text=row["summary_text"],
                source_event_id=row["source_event_id"],
                created_at=datetime.fromisoformat(row["created_at"]),
                expires_at=expires_at,
                status=row["status"],
            )
        finally:
            conn.close()

    def resolve_pending(
        self,
        pending_action_id: str,
        *,
        new_status: Literal["CONFIRMED", "CANCELLED"],
        now: datetime,
    ) -> PendingVoiceAction | None:
        self.ensure_schema()
        conn = connect(self._database_path)
        try:
            with write_tx(conn):
                row = conn.execute(
                    "SELECT * FROM voice_pending_actions WHERE pending_action_id = ?",
                    (pending_action_id,),
                ).fetchone()
                if row is None or row["status"] != "PENDING":
                    return None
                expires_at = datetime.fromisoformat(row["expires_at"])
                final_status: Literal["CONFIRMED", "CANCELLED", "EXPIRED"] = (
                    "EXPIRED" if expires_at <= now else new_status
                )
                conn.execute(
                    """
                    UPDATE voice_pending_actions
                    SET status = ?
                    WHERE pending_action_id = ?
                    """,
                    (final_status, pending_action_id),
                )
            return PendingVoiceAction(
                pending_action_id=row["pending_action_id"],
                subject_ref=row["subject_ref"],
                intent_kind=CommandKind(row["intent_kind"]),
                faena_code=row["faena_code"],
                summary_text=row["summary_text"],
                source_event_id=row["source_event_id"],
                created_at=datetime.fromisoformat(row["created_at"]),
                expires_at=expires_at,
                status=final_status,
            )
        finally:
            conn.close()


class VoiceCommandOrchestrator:
    """Orquesta transcripciones de audio garantizando eco escrito obligatorio (D23) en es/ht."""

    def __init__(self, store: VoiceEchoStore, *, echo_ttl_seconds: int = 180) -> None:
        self._store = store
        self._echo_ttl_seconds = max(30, echo_ttl_seconds)

    def handle_transcript(
        self,
        *,
        subject_ref: str,
        transcript: str,
        source_event_id: str,
        language: str = "es",
        now: datetime | None = None,
    ) -> VoiceEchoResult:
        current = now or datetime.now(UTC)
        lang = normalize_language_code(language) or "es"
        parsed = parse_deterministic_command(transcript, allow_echo_shortcut=False)
        actionable = {
            CommandKind.ACCEPT,
            CommandKind.DECLINE,
            CommandKind.CANCEL_REQUEST,
            CommandKind.CANCEL_CONFIRM,
            CommandKind.STATUS,
        }
        if parsed.kind not in actionable:
            return VoiceEchoResult(
                requires_written_confirmation=True,
                mutated_slot=False,
                pending_action=None,
                parsed=parsed,
                reply_text=render_system_message("audio_unclear", language=lang),
            )

        pending = self._store.create_pending(
            subject_ref=subject_ref,
            parsed=parsed,
            source_event_id=source_event_id,
            now=current,
            ttl_seconds=self._echo_ttl_seconds,
            language=lang,
        )
        ttl_minutes = max(1, (self._echo_ttl_seconds + 59) // 60)
        return VoiceEchoResult(
            requires_written_confirmation=True,
            mutated_slot=False,
            pending_action=pending,
            parsed=parsed,
            reply_text=build_voice_echo_message(
                parsed.command_label(language=lang),
                ttl_minutes,
                language=lang,
            ),
        )
