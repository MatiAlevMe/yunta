"""Adaptador oficial para Twilio WhatsApp Sandbox (alternativa sin verificación de empresa).

Reutiliza ``ChannelPort``, ``InboundEnvelope``, ``OutboundMessage`` y ``mask_subject_ref`` sin
agregar dependencias externas ni persistir teléfonos reales en SQLite.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import logging
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin, urlparse, urlsplit, urlunsplit

import httpx

from yunta.integrations.contracts import (
    CapabilityReport,
    CapabilityStatus,
    DeliveryState,
    InboundEnvelope,
    InboundEventKind,
    OutboundMessage,
    SendResult,
)
from yunta.integrations.whatsapp import MediaDownloadError, mask_subject_ref, normalize_phone

logger = logging.getLogger("yunta.integrations.twilio")

_STATUS_MAP: dict[str, DeliveryState] = {
    "queued": DeliveryState.SUBMITTED,
    "accepted": DeliveryState.SUBMITTED,
    "sending": DeliveryState.SUBMITTED,
    "sent": DeliveryState.SENT,
    "delivered": DeliveryState.DELIVERED,
    "read": DeliveryState.READ,
    "failed": DeliveryState.FAILED,
    "undelivered": DeliveryState.FAILED,
}

_REDIRECT_STATUSES = {301, 302, 303, 307, 308}


def format_twilio_whatsapp_address(raw: str) -> str:
    """Normaliza un número o dirección ``whatsapp:+...`` al formato esperado por Twilio."""
    cleaned = (raw or "").strip()
    if cleaned.lower().startswith("whatsapp:"):
        cleaned = cleaned[len("whatsapp:") :]
    digits = normalize_phone(cleaned)
    return f"whatsapp:+{digits}" if digits else ""


def validate_twilio_media_url(url: str, *, require_twilio_host: bool = True) -> str:
    """Valida HTTPS y previene SSRF en URLs multimedia y redirecciones de Twilio."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise MediaDownloadError("unsafe_media_url", "URL de media debe usar HTTPS con host válido.")
    host = parsed.hostname.lower().rstrip(".")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None:
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise MediaDownloadError("unsafe_media_url", "No se permiten direcciones IP privadas o reservadas.")
        raise MediaDownloadError("unsafe_media_url", "No se permiten IPs literales como origen de media.")
    if require_twilio_host and not (host == "twilio.com" or host.endswith(".twilio.com")):
        raise MediaDownloadError("unsafe_media_url", "Host de media fuera de la allowlist de Twilio.")
    return parsed.geturl()


def _url_port_variants(url: str) -> list[str]:
    """Genera variantes con/sin puerto estándar (:443/:80) según RequestValidator oficial de Twilio."""
    variants: list[str] = [url]
    parsed = urlsplit(url)
    host = parsed.hostname
    if not host or parsed.scheme not in {"http", "https"}:
        return variants
    netloc_base = f"[{host}]" if ":" in host else host
    default_port = 443 if parsed.scheme == "https" else 80
    if parsed.port is None:
        with_port = urlunsplit((parsed.scheme, f"{netloc_base}:{default_port}", parsed.path, parsed.query, parsed.fragment))
        variants.append(with_port)
    elif parsed.port == default_port:
        without_port = urlunsplit((parsed.scheme, netloc_base, parsed.path, parsed.query, parsed.fragment))
        variants.append(without_port)
    return list(dict.fromkeys(variants))


def compute_twilio_signature(
    url: str,
    params: dict[str, str] | list[tuple[str, str]],
    auth_token: str,
) -> str:
    """Calcula la firma oficial HMAC-SHA1 en Base64 de Twilio para webhooks form-urlencoded o multi-valor."""
    if isinstance(params, dict):
        tail = "".join(f"{key}{params[key]}" for key in sorted(params))
    else:
        grouped: dict[str, list[str]] = {}
        for key, value in params:
            grouped.setdefault(key, []).append(value)
        tail = "".join(
            f"{key}{value}"
            for key in sorted(grouped)
            for value in sorted(grouped[key])
        )
    payload = url + tail
    digest = hmac.new(
        auth_token.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha1,
    ).digest()
    return base64.b64encode(digest).decode("ascii")


def verify_twilio_signature(
    url: str,
    params: dict[str, str] | list[tuple[str, str]],
    signature_header: str | None,
    auth_token: str,
) -> bool:
    """Valida ``X-Twilio-Signature`` en tiempo constante (incluyendo variantes de puerto estándar)."""
    if not auth_token or not signature_header or not url:
        return False
    clean_sig = signature_header.strip()
    return any(
        hmac.compare_digest(compute_twilio_signature(candidate, params, auth_token), clean_sig)
        for candidate in _url_port_variants(url)
    )


class TwilioWhatsAppAdapter:
    """Adaptador para Twilio Sandbox WhatsApp compatible con ``ChannelPort``."""

    def __init__(
        self,
        *,
        account_sid: str,
        auth_token: str,
        whatsapp_from: str = "whatsapp:+14155238886",
        allowed_numbers: tuple[str, ...] = (),
        timeout_seconds: float = 15.0,
        max_media_bytes: int = 10 * 1024 * 1024,
        async_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._account_sid = account_sid.strip()
        self._auth_token = auth_token.strip()
        self._from_address = format_twilio_whatsapp_address(whatsapp_from) or "whatsapp:+14155238886"
        self._allowed_numbers = {normalize_phone(n) for n in allowed_numbers if normalize_phone(n)}
        self._timeout_seconds = timeout_seconds
        self._max_media_bytes = max_media_bytes
        self._async_transport = async_transport

    @property
    def is_configured(self) -> bool:
        return bool(self._account_sid and self._auth_token and self._from_address)

    def _is_sender_allowed(self, raw_phone: str) -> bool:
        normalized = normalize_phone(raw_phone)
        if not normalized or not self._allowed_numbers:
            return False
        return normalized in self._allowed_numbers

    def parse_webhook(
        self,
        form_params: dict[str, str],
        *,
        received_at: datetime,
        epoch: str = "demo",
    ) -> list[InboundEnvelope]:
        """Normaliza un webhook form-urlencoded de Twilio a ``InboundEnvelope``."""
        if not isinstance(form_params, dict):
            return []

        msg_sid = str(form_params.get("MessageSid") or form_params.get("SmsSid") or "").strip()
        raw_status = str(form_params.get("MessageStatus") or form_params.get("SmsStatus") or "").strip().lower()
        body = str(form_params.get("Body") or "").strip()
        button_payload = str(form_params.get("ButtonPayload") or "").strip()
        num_media_raw = str(form_params.get("NumMedia") or "0").strip()
        try:
            num_media = int(num_media_raw)
        except ValueError:
            num_media = 0

        # Callback de estado (sent / delivered / read / failed) sin contenido entrante.
        if msg_sid and raw_status in _STATUS_MAP and not body and not button_payload and num_media == 0:
            raw_to = str(form_params.get("To") or "").strip()
            return [
                InboundEnvelope(
                    provider="twilio_whatsapp",
                    provider_event_id=f"status:{msg_sid}:{raw_status}",
                    channel_subject_ref=mask_subject_ref(raw_to) if raw_to else "wa_status",
                    event_kind=InboundEventKind.DELIVERY_STATUS,
                    received_at=received_at,
                    provider_occurred_at=received_at,
                    delivery_status=_STATUS_MAP[raw_status],
                    correlation_id=msg_sid,
                    epoch=epoch,
                )
            ]

        raw_from = str(form_params.get("From") or "").strip()
        if not msg_sid or not raw_from:
            return []
        if not self._is_sender_allowed(raw_from):
            logger.info("Mensaje Twilio descartado: remitente fuera de allowlist.")
            return []

        subject_ref = mask_subject_ref(raw_from)
        reply_target = normalize_phone(raw_from)

        if num_media >= 1:
            media_url = str(form_params.get("MediaUrl0") or "").strip()
            media_mime = str(form_params.get("MediaContentType0") or "audio/ogg").strip()
            if media_url and media_mime.lower().startswith("audio/"):
                return [
                    InboundEnvelope(
                        provider="twilio_whatsapp",
                        provider_event_id=msg_sid,
                        channel_subject_ref=subject_ref,
                        reply_target=reply_target,
                        event_kind=InboundEventKind.AUDIO,
                        received_at=received_at,
                        provider_occurred_at=received_at,
                        media_ref=media_url,
                        media_mime=media_mime,
                        correlation_id=msg_sid,
                        epoch=epoch,
                    )
                ]

        if button_payload:
            return [
                InboundEnvelope(
                    provider="twilio_whatsapp",
                    provider_event_id=msg_sid,
                    channel_subject_ref=subject_ref,
                    reply_target=reply_target,
                    event_kind=InboundEventKind.BUTTON,
                    received_at=received_at,
                    provider_occurred_at=received_at,
                    text=button_payload,
                    correlation_id=msg_sid,
                    epoch=epoch,
                )
            ]

        if body:
            return [
                InboundEnvelope(
                    provider="twilio_whatsapp",
                    provider_event_id=msg_sid,
                    channel_subject_ref=subject_ref,
                    reply_target=reply_target,
                    event_kind=InboundEventKind.TEXT,
                    received_at=received_at,
                    provider_occurred_at=received_at,
                    text=body,
                    correlation_id=msg_sid,
                    epoch=epoch,
                )
            ]

        return []

    async def fetch_media(self, media_url: str) -> tuple[bytes, str]:
        """Descarga audio desde Twilio en memoria, siguiendo redirects sin filtrar Basic Auth."""
        if not self._account_sid or not self._auth_token:
            raise MediaDownloadError("missing_twilio_credentials", "Credenciales Twilio no configuradas.")

        safe_url = validate_twilio_media_url(media_url, require_twilio_host=True)
        client_kwargs: dict[str, Any] = {
            "timeout": self._timeout_seconds,
            "follow_redirects": False,
        }
        if self._async_transport is not None:
            client_kwargs["transport"] = self._async_transport

        try:
            async with httpx.AsyncClient(**client_kwargs) as client:
                resp = await client.get(safe_url, auth=(self._account_sid, self._auth_token))
                if resp.status_code in _REDIRECT_STATUSES:
                    location = resp.headers.get("Location") or ""
                    resolved_redirect = urljoin(safe_url, location)
                    redirect_url = validate_twilio_media_url(resolved_redirect, require_twilio_host=False)
                    # Regla de seguridad: no reenviar Basic Auth de Twilio a URLs externas firmadas.
                    resp = await client.get(redirect_url)
        except MediaDownloadError:
            raise
        except httpx.HTTPError as exc:
            raise MediaDownloadError("media_download_failed", f"Error descargando media Twilio ({type(exc).__name__}).") from exc

        if resp.status_code >= 400:
            raise MediaDownloadError("media_download_failed", f"Twilio devolvió HTTP {resp.status_code}.")

        content = resp.content
        if len(content) > self._max_media_bytes:
            raise MediaDownloadError("media_too_large", "Archivo de audio excede el límite máximo.")
        mime_type = resp.headers.get("content-type") or "audio/ogg"
        return content, mime_type

    async def send(self, message: OutboundMessage) -> SendResult:
        """Envía mensaje saliente mediante Twilio REST Messages API."""
        now = datetime.now(UTC)
        if not self.is_configured:
            return SendResult(
                status="FAILED",
                retryable=False,
                error_code="twilio_not_configured",
                checked_at=now,
                provenance="live",
            )

        if message.kind == "AUDIO":
            # Invariante D23: no exponemos URL pública de audio ni guardamos en disco.
            return SendResult(
                status="FAILED",
                retryable=False,
                error_code="twilio_audio_outbound_disabled_d23",
                checked_at=now,
                provenance="live",
            )

        to_digits = normalize_phone(message.recipient_ref)
        if not to_digits or not self._is_sender_allowed(to_digits):
            return SendResult(
                status="FAILED",
                retryable=False,
                error_code="recipient_not_allowed",
                checked_at=now,
                provenance="live",
            )

        url = f"https://api.twilio.com/2010-04-01/Accounts/{self._account_sid}/Messages.json"
        form_data = {
            "From": self._from_address,
            "To": format_twilio_whatsapp_address(to_digits),
            "Body": message.text or "",
        }
        client_kwargs: dict[str, Any] = {"timeout": self._timeout_seconds}
        if self._async_transport is not None:
            client_kwargs["transport"] = self._async_transport

        try:
            async with httpx.AsyncClient(**client_kwargs) as client:
                resp = await client.post(
                    url,
                    auth=(self._account_sid, self._auth_token),
                    data=form_data,
                )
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
            twilio_code: str | None = None
            try:
                err_body = resp.json()
                if isinstance(err_body, dict) and err_body.get("code") is not None:
                    twilio_code = str(err_body.get("code"))
            except ValueError:
                twilio_code = None
            error_code = (
                f"http_{resp.status_code}:{twilio_code}"
                if twilio_code
                else f"http_{resp.status_code}"
            )
            logger.warning("Twilio REST API rechazó envío (%s)", error_code)
            return SendResult(
                status="FAILED",
                retryable=resp.status_code >= 500 or resp.status_code == 429,
                error_code=error_code,
                checked_at=now,
                provenance="live",
            )

        sid: str | None = None
        try:
            body = resp.json()
            if isinstance(body, dict):
                sid = str(body.get("sid") or "") or None
        except ValueError:
            sid = None

        return SendResult(
            provider_message_id=sid,
            status="SUBMITTED",
            retryable=False,
            error_code=None,
            checked_at=now,
            provenance="live",
        )

    def capability_report(self) -> CapabilityReport:
        now = datetime.now(UTC)
        details: dict[str, str | bool | int | None] = {
            "provider": "twilio_whatsapp_sandbox",
            "configured": self.is_configured,
            "allowed_numbers_count": len(self._allowed_numbers),
        }
        if not self.is_configured:
            return CapabilityReport(
                name="channel",
                status=CapabilityStatus.DEGRADED,
                mode="twilio_whatsapp",
                reason_code="twilio_credentials_incomplete",
                checked_at=now,
                details=details,
            )
        return CapabilityReport(
            name="channel",
            status=CapabilityStatus.LIVE_UNVERIFIED,
            mode="twilio_whatsapp",
            reason_code="configured_awaiting_live_smoke",
            checked_at=now,
            details=details,
        )
