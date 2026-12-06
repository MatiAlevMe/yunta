"""Adaptador de WhatsApp Cloud API (D6/D12/D17/D19) y canal simulado rotulado."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import logging
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

import httpx

from yunta.db import connect, write_tx
from yunta.integrations.contracts import (
    CapabilityReport,
    CapabilityStatus,
    ChannelPort,
    DeliveryState,
    InboundEnvelope,
    InboundEventKind,
    OutboundMessage,
    SendResult,
)

if TYPE_CHECKING:
    from yunta.config import Settings

logger = logging.getLogger("yunta.integrations.whatsapp")

CHANNEL_INBOX_SCHEMA = """
CREATE TABLE IF NOT EXISTS channel_inbox_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    subject_ref TEXT NOT NULL,
    event_kind TEXT NOT NULL,
    received_at TEXT NOT NULL,
    epoch TEXT NOT NULL,
    UNIQUE(provider, provider_event_id)
);
"""

_ALLOWED_MEDIA_HOST_SUFFIXES = (
    "graph.facebook.com",
    ".fbsbx.com",
    ".whatsapp.net",
    ".facebook.com",
)

_STATUS_MAP: dict[str, DeliveryState] = {
    "sent": DeliveryState.SENT,
    "delivered": DeliveryState.DELIVERED,
    "read": DeliveryState.READ,
    "failed": DeliveryState.FAILED,
}


class MediaDownloadError(Exception):
    """Error controlado al descargar archivos multimedia desde Meta."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message


def normalize_phone(raw_phone: str) -> str:
    return re.sub(r"\D+", "", (raw_phone or "").strip())


def mask_subject_ref(raw_phone: str) -> str:
    """Genera un identificador opaco determinista sin exponer el teléfono real en DB/logs."""
    normalized = normalize_phone(raw_phone)
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
    return f"wa_{digest}"


def verify_webhook_signature(
    raw_body: bytes,
    signature_header: str | None,
    app_secret: str,
) -> bool:
    """Valida X-Hub-Signature-256 (HMAC-SHA256 sobre bytes crudos) en tiempo constante (D12)."""
    if not app_secret or not signature_header:
        return False
    prefix = "sha256="
    if not signature_header.startswith(prefix):
        return False
    provided_sig = signature_header[len(prefix):].strip().lower()
    if not provided_sig:
        return False
    expected_sig = hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_sig, provided_sig)


def verify_webhook_challenge(
    *,
    mode: str | None,
    verify_token: str | None,
    challenge: str | None,
    expected_token: str,
) -> str | None:
    """Valida el handshake GET de verificación de webhook de Meta."""
    if not expected_token or mode != "subscribe" or not verify_token or not challenge:
        return None
    if hmac.compare_digest(verify_token, expected_token):
        return challenge
    return None


def validate_meta_media_url(url: str) -> str:
    """Valida HTTPS y allowlist de dominios Meta para prevenir SSRF."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise MediaDownloadError("unsafe_media_url", "URL de media debe usar HTTPS con host válido.")
    host = parsed.hostname.lower().rstrip(".")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise MediaDownloadError("unsafe_media_url", "No se permiten direcciones IP literales en media.")

    if host in {"localhost", "localhost.localdomain"}:
        raise MediaDownloadError("unsafe_media_url", "Host local rechazado en descarga de media.")

    allowed = any(
        host == suffix or (suffix.startswith(".") and host.endswith(suffix))
        for suffix in _ALLOWED_MEDIA_HOST_SUFFIXES
    )
    if not allowed:
        raise MediaDownloadError("unsafe_media_url", "Host de media fuera de la allowlist de Meta.")
    return url


def _parse_unix_timestamp(raw_ts: Any) -> datetime | None:
    if raw_ts is None:
        return None
    try:
        return datetime.fromtimestamp(int(str(raw_ts)), tz=UTC)
    except (ValueError, TypeError, OSError):
        return None


class ChannelInboxStore:
    """Deduplicación persistente de eventos externos (invariante I6: UNIQUE(provider, provider_event_id))."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path

    def ensure_schema(self) -> None:
        conn = connect(self._database_path)
        try:
            conn.executescript(CHANNEL_INBOX_SCHEMA)
        finally:
            conn.close()

    def record_if_new(self, envelope: InboundEnvelope) -> bool:
        """Retorna True si el evento es nuevo y se persistió; False si es un replay duplicado."""
        self.ensure_schema()
        conn = connect(self._database_path)
        try:
            with write_tx(conn):
                try:
                    conn.execute(
                        """
                        INSERT INTO channel_inbox_events (
                            provider, provider_event_id, subject_ref, event_kind, received_at, epoch
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            envelope.provider,
                            envelope.provider_event_id,
                            envelope.channel_subject_ref,
                            envelope.event_kind.value,
                            envelope.received_at.isoformat(),
                            envelope.epoch,
                        ),
                    )
                except sqlite3.IntegrityError:
                    return False
            return True
        finally:
            conn.close()


class SimulatedChannelAdapter:
    """Adaptador de canal simulado explícitamente rotulado (D17, provenance=synthetic)."""

    def __init__(self) -> None:
        self.sent_messages: list[OutboundMessage] = []

    async def send(self, message: OutboundMessage) -> SendResult:
        self.sent_messages.append(message)
        return SendResult(
            provider_message_id=f"sim_{len(self.sent_messages):04d}",
            status="SUBMITTED",
            retryable=False,
            error_code=None,
            checked_at=datetime.now(UTC),
            provenance="synthetic",
        )

    def capability_report(self) -> CapabilityReport:
        return CapabilityReport(
            name="channel",
            status=CapabilityStatus.MOCK,
            mode="simulated",
            reason_code="channel_simulated_mode",
            checked_at=datetime.now(UTC),
            details={"provider": "simulated", "provenance": "synthetic"},
        )


class WhatsAppCloudAdapter:
    """Adaptador oficial para WhatsApp Cloud API de Meta (D6, D12, D19)."""

    def __init__(
        self,
        *,
        access_token: str,
        phone_number_id: str,
        app_secret: str,
        verify_token: str,
        graph_version: str = "v21.0",
        allowed_numbers: tuple[str, ...] = (),
        timeout_seconds: float = 15.0,
        max_media_bytes: int = 10 * 1024 * 1024,
        async_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._access_token = access_token.strip()
        self._phone_number_id = phone_number_id.strip()
        self._app_secret = app_secret.strip()
        self._verify_token = verify_token.strip()
        self._graph_version = (graph_version or "v21.0").strip()
        self._allowed_numbers = {normalize_phone(n) for n in allowed_numbers if normalize_phone(n)}
        self._timeout_seconds = timeout_seconds
        self._max_media_bytes = max_media_bytes
        self._async_transport = async_transport

    @property
    def is_configured(self) -> bool:
        return bool(
            self._access_token
            and self._phone_number_id
            and self._app_secret
            and self._verify_token
        )

    def _is_sender_allowed(self, raw_phone: str) -> bool:
        normalized = normalize_phone(raw_phone)
        if not normalized or not self._allowed_numbers:
            return False
        return normalized in self._allowed_numbers

    def parse_webhook(
        self,
        payload: dict[str, Any],
        *,
        received_at: datetime,
        epoch: str = "demo",
    ) -> list[InboundEnvelope]:
        """Normaliza un payload de webhook de Meta filtrando phone_number_id y allowlist."""
        envelopes: list[InboundEnvelope] = []
        entries = payload.get("entry")
        if not isinstance(entries, list):
            return envelopes

        for entry in entries:
            changes = entry.get("changes") if isinstance(entry, dict) else None
            if not isinstance(changes, list):
                continue
            for change in changes:
                value = change.get("value") if isinstance(change, dict) else None
                if not isinstance(value, dict):
                    continue
                metadata = value.get("metadata") or {}
                incoming_phone_id = str(metadata.get("phone_number_id") or "").strip()
                if self._phone_number_id and incoming_phone_id != self._phone_number_id:
                    logger.warning("Payload ignorado: phone_number_id no coincide.")
                    continue

                messages = value.get("messages") or []
                if isinstance(messages, list):
                    for msg in messages:
                        env = self._parse_message(msg, received_at=received_at, epoch=epoch)
                        if env is not None:
                            envelopes.append(env)

                statuses = value.get("statuses") or []
                if isinstance(statuses, list):
                    for st in statuses:
                        env = self._parse_status(st, received_at=received_at, epoch=epoch)
                        if env is not None:
                            envelopes.append(env)

        return envelopes

    def _parse_message(
        self,
        msg: Any,
        *,
        received_at: datetime,
        epoch: str,
    ) -> InboundEnvelope | None:
        if not isinstance(msg, dict):
            return None
        msg_id = str(msg.get("id") or "").strip()
        raw_from = str(msg.get("from") or "").strip()
        if not msg_id or not raw_from:
            return None
        if not self._is_sender_allowed(raw_from):
            logger.info("Mensaje descartado: remitente fuera de allowlist.")
            return None

        msg_type = str(msg.get("type") or "").strip().lower()
        subject_ref = mask_subject_ref(raw_from)
        occurred_at = _parse_unix_timestamp(msg.get("timestamp"))
        context_id = None
        if isinstance(msg.get("context"), dict):
            context_id = str(msg["context"].get("id") or "").strip() or None

        if msg_type == "text":
            body = str((msg.get("text") or {}).get("body") or "").strip()
            return InboundEnvelope(
                provider="whatsapp",
                provider_event_id=msg_id,
                channel_subject_ref=subject_ref,
                reply_target=normalize_phone(raw_from),
                event_kind=InboundEventKind.TEXT,
                received_at=received_at,
                provider_occurred_at=occurred_at,
                text=body,
                reply_context=context_id,
                correlation_id=msg_id,
                epoch=epoch,
            )

        if msg_type == "audio":
            audio_obj = msg.get("audio") or {}
            media_id = str(audio_obj.get("id") or "").strip()
            mime_type = str(audio_obj.get("mime_type") or "audio/ogg").strip()
            if not media_id:
                return None
            return InboundEnvelope(
                provider="whatsapp",
                provider_event_id=msg_id,
                channel_subject_ref=subject_ref,
                reply_target=normalize_phone(raw_from),
                event_kind=InboundEventKind.AUDIO,
                received_at=received_at,
                provider_occurred_at=occurred_at,
                media_ref=media_id,
                media_mime=mime_type,
                reply_context=context_id,
                correlation_id=msg_id,
                epoch=epoch,
            )

        if msg_type == "interactive":
            interactive = msg.get("interactive") or {}
            button_reply = interactive.get("button_reply") or {}
            btn_text = str(button_reply.get("id") or button_reply.get("title") or "").strip()
            if not btn_text:
                return None
            return InboundEnvelope(
                provider="whatsapp",
                provider_event_id=msg_id,
                channel_subject_ref=subject_ref,
                reply_target=normalize_phone(raw_from),
                event_kind=InboundEventKind.BUTTON,
                received_at=received_at,
                provider_occurred_at=occurred_at,
                text=btn_text,
                reply_context=context_id,
                correlation_id=msg_id,
                epoch=epoch,
            )

        return None

    def _parse_status(
        self,
        st: Any,
        *,
        received_at: datetime,
        epoch: str,
    ) -> InboundEnvelope | None:
        if not isinstance(st, dict):
            return None
        msg_id = str(st.get("id") or "").strip()
        raw_status = str(st.get("status") or "").strip().lower()
        recipient = str(st.get("recipient_id") or "").strip()
        if not msg_id or raw_status not in _STATUS_MAP:
            return None
        return InboundEnvelope(
            provider="whatsapp",
            provider_event_id=f"status:{msg_id}:{raw_status}",
            channel_subject_ref=mask_subject_ref(recipient) if recipient else "wa_status",
            event_kind=InboundEventKind.DELIVERY_STATUS,
            received_at=received_at,
            provider_occurred_at=_parse_unix_timestamp(st.get("timestamp")),
            delivery_status=_STATUS_MAP[raw_status],
            correlation_id=msg_id,
            epoch=epoch,
        )

    async def fetch_media(self, media_id: str) -> tuple[bytes, str]:
        """Descarga audio desde Meta en memoria con validación SSRF y tope estricto de bytes."""
        if not self._access_token:
            raise MediaDownloadError("missing_access_token", "WHATSAPP_ACCESS_TOKEN no configurado.")
        clean_id = re.sub(r"[^A-Za-z0-9_-]", "", (media_id or "").strip())
        if not clean_id:
            raise MediaDownloadError("invalid_media_id", "Identificador de media inválido.")

        meta_url = f"https://graph.facebook.com/{self._graph_version}/{clean_id}"
        headers = {"Authorization": f"Bearer {self._access_token}"}

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout_seconds,
                transport=self._async_transport,
                follow_redirects=False,
            ) as client:
                meta_resp = await client.get(meta_url, headers=headers)
                if meta_resp.status_code >= 400:
                    raise MediaDownloadError("meta_lookup_failed", f"Meta media HTTP {meta_resp.status_code}")
                meta_json = meta_resp.json()
                download_url = validate_meta_media_url(str(meta_json.get("url") or ""))
                mime_type = str(meta_json.get("mime_type") or "audio/ogg").strip()

                async with client.stream("GET", download_url, headers=headers) as stream_resp:
                    if stream_resp.status_code >= 400:
                        raise MediaDownloadError(
                            "media_download_failed",
                            f"Descarga media HTTP {stream_resp.status_code}",
                        )
                    content_length = stream_resp.headers.get("content-length")
                    if content_length and content_length.isdigit():
                        if int(content_length) > self._max_media_bytes:
                            raise MediaDownloadError("file_too_large", "Audio excede límite permitido.")
                    chunks = bytearray()
                    async for chunk in stream_resp.aiter_bytes():
                        chunks.extend(chunk)
                        if len(chunks) > self._max_media_bytes:
                            raise MediaDownloadError("file_too_large", "Audio excede límite permitido.")
                    if not chunks:
                        raise MediaDownloadError("empty_audio", "Audio descargado vacío.")
                    return bytes(chunks), mime_type
        except MediaDownloadError:
            raise
        except httpx.TimeoutException as exc:
            raise MediaDownloadError("timeout", "Timeout descargando audio desde Meta.") from exc
        except httpx.HTTPError as exc:
            raise MediaDownloadError("network_error", f"Error de red descargando media: {type(exc).__name__}") from exc

    async def send(self, message: OutboundMessage) -> SendResult:
        """Envía mensaje TEXT, BUTTONS o AUDIO vía WhatsApp Cloud API (nunca retorna ACCEPTED)."""
        now = datetime.now(UTC)
        if not self._access_token or not self._phone_number_id:
            return SendResult(
                status="FAILED",
                retryable=False,
                error_code="whatsapp_not_configured",
                checked_at=now,
                provenance="live",
            )

        url = f"https://graph.facebook.com/{self._graph_version}/{self._phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }
        to_number = normalize_phone(message.recipient_ref)
        if not to_number:
            return SendResult(
                status="FAILED",
                retryable=False,
                error_code="invalid_recipient",
                checked_at=now,
                provenance="live",
            )

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout_seconds,
                transport=self._async_transport,
            ) as client:
                if message.kind == "AUDIO":
                    if not message.audio_bytes:
                        return SendResult(
                            status="FAILED",
                            retryable=False,
                            error_code="empty_audio",
                            checked_at=now,
                            provenance="live",
                        )
                    media_id = await self._upload_audio(
                        client,
                        message.audio_bytes,
                        message.audio_mime or "audio/ogg",
                    )
                    payload: dict[str, Any] = {
                        "messaging_product": "whatsapp",
                        "to": to_number,
                        "type": "audio",
                        "audio": {"id": media_id},
                    }
                elif message.kind == "BUTTONS" and message.buttons:
                    payload = {
                        "messaging_product": "whatsapp",
                        "to": to_number,
                        "type": "interactive",
                        "interactive": {
                            "type": "button",
                            "body": {"text": (message.text or "")[:1024]},
                            "action": {
                                "buttons": [
                                    {"type": "reply", "reply": {"id": bid[:256], "title": title[:20]}}
                                    for bid, title in message.buttons[:3]
                                ]
                            },
                        },
                    }
                else:
                    payload = {
                        "messaging_product": "whatsapp",
                        "to": to_number,
                        "type": "text",
                        "text": {"preview_url": False, "body": message.text or ""},
                    }

                resp = await client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException:
            return SendResult(
                status="UNKNOWN",
                retryable=True,
                error_code="timeout",
                checked_at=now,
                provenance="live",
            )
        except httpx.HTTPError as exc:
            return SendResult(
                status="FAILED",
                retryable=True,
                error_code=type(exc).__name__,
                checked_at=now,
                provenance="live",
            )

        if resp.status_code >= 400:
            return SendResult(
                status="FAILED",
                retryable=resp.status_code >= 500 or resp.status_code == 429,
                error_code=f"http_{resp.status_code}",
                checked_at=now,
                provenance="live",
            )

        provider_msg_id: str | None = None
        try:
            body = resp.json()
            messages = body.get("messages") if isinstance(body, dict) else None
            if isinstance(messages, list) and messages and isinstance(messages[0], dict):
                provider_msg_id = str(messages[0].get("id") or "") or None
        except ValueError:
            provider_msg_id = None

        return SendResult(
            provider_message_id=provider_msg_id,
            status="SUBMITTED",
            retryable=False,
            error_code=None,
            checked_at=now,
            provenance="live",
        )

    async def _upload_audio(
        self,
        client: httpx.AsyncClient,
        audio_bytes: bytes,
        mime_type: str,
    ) -> str:
        upload_url = f"https://graph.facebook.com/{self._graph_version}/{self._phone_number_id}/media"
        resp = await client.post(
            upload_url,
            headers={"Authorization": f"Bearer {self._access_token}"},
            data={"messaging_product": "whatsapp", "type": mime_type},
            files={"file": ("yunta_audio.ogg", audio_bytes, mime_type)},
        )
        if resp.status_code >= 400:
            raise httpx.HTTPStatusError("Error subiendo audio a Meta", request=resp.request, response=resp)
        media_id = str((resp.json() or {}).get("id") or "").strip()
        if not media_id:
            raise httpx.HTTPError("Meta no devolvió media id.")
        return media_id

    def capability_report(self) -> CapabilityReport:
        now = datetime.now(UTC)
        details: dict[str, str | bool | int | None] = {
            "provider": "whatsapp_cloud_api",
            "graph_version": self._graph_version,
            "configured": self.is_configured,
            "allowed_numbers_count": len(self._allowed_numbers),
        }
        if not self.is_configured:
            return CapabilityReport(
                name="channel",
                status=CapabilityStatus.DEGRADED,
                mode="whatsapp",
                reason_code="whatsapp_credentials_incomplete",
                checked_at=now,
                details=details,
            )
        return CapabilityReport(
            name="channel",
            status=CapabilityStatus.LIVE_UNVERIFIED,
            mode="whatsapp",
            reason_code="configured_awaiting_live_smoke",
            checked_at=now,
            details=details,
        )


def build_channel_adapter(
    settings: Settings,
    *,
    async_transport: httpx.AsyncBaseTransport | None = None,
) -> ChannelPort:
    """Construye el adaptador de canal según CHANNEL_MODE (simulated | whatsapp | twilio_whatsapp)."""
    if settings.channel_mode == "whatsapp":
        return WhatsAppCloudAdapter(
            access_token=settings.whatsapp_access_token,
            phone_number_id=settings.whatsapp_phone_number_id,
            app_secret=settings.whatsapp_app_secret,
            verify_token=settings.whatsapp_verify_token,
            graph_version=settings.whatsapp_graph_version,
            allowed_numbers=settings.whatsapp_allowed_numbers,
            async_transport=async_transport,
        )
    if settings.channel_mode == "twilio_whatsapp":
        from yunta.integrations.twilio_whatsapp import TwilioWhatsAppAdapter

        return TwilioWhatsAppAdapter(
            account_sid=settings.twilio_account_sid,
            auth_token=settings.twilio_auth_token,
            whatsapp_from=settings.twilio_whatsapp_from,
            allowed_numbers=settings.whatsapp_allowed_numbers,
            async_transport=async_transport,
        )
    return SimulatedChannelAdapter()
