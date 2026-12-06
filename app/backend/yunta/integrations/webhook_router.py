"""Router HTTP autorizado de canales y despacho (GET/POST /api/webhooks/whatsapp y POST /api/jobs/dispatch).

Invariante ADR 0003 D23:
- Nunca expone ``/api/voice/*`` ni ``/static/audio``.
- El webhook valida ``X-Hub-Signature-256`` antes de parsear o descargar multimedia.
- Ningún audio confirma ni cancela un cupo directamente: siempre responde con eco escrito.
- Los comandos confirmados (texto o eco escrito ``"1"``) se ejecutan en ``AssignmentService`` del Core.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl
from xml.sax.saxutils import escape as xml_escape

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, Response

from yunta.api.deps import get_clock, require_role
from yunta.agents import smart_profile
from yunta.contracts.clock import Clock
from yunta.contracts.errors import YuntaError
from yunta.db import connect
from yunta.integrations.command_parser import (
    CommandKind,
    ParsedCommand,
    VoiceCommandOrchestrator,
    VoiceEchoStore,
    parse_deterministic_command,
)
from yunta.integrations.contracts import (
    ChannelPort,
    InboundEnvelope,
    InboundEventKind,
    OutboundMessage,
    SendResult,
    TranscribeInput,
    VoicePort,
)
from yunta.integrations.core_bridge import (
    ChannelIdentityResolver,
    CoreChannelBridge,
    CoreOutboxDispatcher,
)
from yunta.integrations.relay import BidirectionalRelayService
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationPort,
    language_display_name,
    normalize_language_code,
    render_system_message,
    voice_echo_buttons,
)
from yunta.integrations.twilio_whatsapp import (
    TwilioWhatsAppAdapter,
    verify_twilio_signature,
)
from yunta.integrations.web_chat_router import build_web_chat_router
from yunta.integrations.whatsapp import (
    ChannelInboxStore,
    MediaDownloadError,
    WhatsAppCloudAdapter,
    mask_subject_ref,
    normalize_phone,
    verify_webhook_challenge,
    verify_webhook_signature,
)
from yunta.jobs.outbox import handle_callback
from yunta.services.assignments import expire_due
from yunta.services.recovery import recover

logger = logging.getLogger("yunta.integrations.webhook")


def build_channels_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["channels"])
    router.include_router(build_web_chat_router())

    @router.post("/jobs/dispatch", operation_id="dispatch_outbox")
    async def dispatch_outbox_jobs(
        request: Request,
        session=Depends(require_role("CONTRACTOR", "SYSTEM")),
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Ejecuta expiración, recuperación FIFO y despacho de outbox fuera de transacciones SQLite."""
        settings = request.app.state.settings
        conn = connect(settings.database_path)
        try:
            expired = expire_due(conn, clock, tenant_id=session.tenant_id)
            rows = conn.execute(
                "SELECT DISTINCT tenant_id, faena_id FROM vacancies "
                "WHERE tenant_id = ? AND state IN ('OPEN', 'OFFERED')",
                (session.tenant_id,),
            ).fetchall()
            recovered: list[dict] = []
            for row in rows:
                recovered.extend(
                    recover(conn, clock, tenant_id=str(row["tenant_id"]), faena_id=str(row["faena_id"]))
                )
        finally:
            conn.close()

        dispatcher = CoreOutboxDispatcher(
            channel_adapter=request.app.state.channel_adapter,
            voice_adapter=request.app.state.voice_adapter,
            lang_store=request.app.state.lang_store,
            resolver=request.app.state.identity_resolver,
        )
        outbox_counts = await dispatcher.dispatch_pending(
            settings.database_path,
            clock=clock,
            include_tts_audio=bool(settings.voice_enabled and settings.voice_tts_reply_enabled),
            interactive_buttons=bool(getattr(settings, "whatsapp_interactive_buttons", False)),
            tenant_id=session.tenant_id,
        )
        return {
            "expired": expired,
            "recovered_count": len(recovered),
            "outbox": outbox_counts,
        }

    @router.get("/webhooks/whatsapp", operation_id="whatsapp_webhook_verify")
    async def whatsapp_webhook_verify(
        request: Request,
        hub_mode: str | None = Query(default=None, alias="hub.mode"),
        hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
        hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
    ) -> PlainTextResponse:
        """Handshake GET de verificación de webhook de Meta."""
        settings = request.app.state.settings
        challenge = verify_webhook_challenge(
            mode=hub_mode,
            verify_token=hub_verify_token,
            challenge=hub_challenge,
            expected_token=settings.whatsapp_verify_token,
        )
        if challenge is None:
            raise HTTPException(status_code=403, detail="Webhook verification failed")
        return PlainTextResponse(content=challenge, status_code=200)

    @router.post("/webhooks/whatsapp", operation_id="whatsapp_webhook_receive")
    async def whatsapp_webhook_receive(
        request: Request,
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Recibe eventos firmados de Meta WhatsApp Cloud API (D12, I6, D23)."""
        settings = request.app.state.settings
        raw_body = await request.body()
        signature = request.headers.get("X-Hub-Signature-256")
        if not verify_webhook_signature(raw_body, signature, settings.whatsapp_app_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        try:
            payload = await request.json()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Expected JSON object")

        channel_adapter: ChannelPort = request.app.state.channel_adapter
        voice_adapter: VoicePort = request.app.state.voice_adapter
        translator: TranslationPort = request.app.state.translator
        inbox_store: ChannelInboxStore = request.app.state.inbox_store
        echo_store: VoiceEchoStore = request.app.state.echo_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store
        resolver: ChannelIdentityResolver = request.app.state.identity_resolver

        parser_adapter = (
            channel_adapter
            if isinstance(channel_adapter, WhatsAppCloudAdapter)
            else WhatsAppCloudAdapter(
                access_token=settings.whatsapp_access_token,
                phone_number_id=settings.whatsapp_phone_number_id,
                app_secret=settings.whatsapp_app_secret,
                verify_token=settings.whatsapp_verify_token,
                graph_version=settings.whatsapp_graph_version,
                allowed_numbers=settings.whatsapp_allowed_numbers,
            )
        )

        llm_client = getattr(request.app.state, "llm_client", None)

        now = clock.now()
        payload_hash = hashlib.sha256(raw_body).hexdigest()
        envelopes = parser_adapter.parse_webhook(payload, received_at=now, epoch="demo")
        processed = 0
        deduplicated = 0

        for env in envelopes:
            if not inbox_store.record_if_new(env):
                deduplicated += 1
                continue
            processed += 1
            await _handle_envelope(
                env,
                settings=settings,
                clock=clock,
                voice_adapter=voice_adapter,
                channel_adapter=channel_adapter,
                translator=translator,
                media_adapter=parser_adapter,
                echo_store=echo_store,
                lang_store=lang_store,
                resolver=resolver,
                payload_hash=payload_hash,
                now=now,
                llm_client=llm_client,
            )

        return {"ok": True, "processed": processed, "deduplicated": deduplicated}

    @router.post("/webhooks/twilio", operation_id="twilio_webhook_receive")
    async def twilio_webhook_receive(
        request: Request,
        clock: Clock = Depends(get_clock),
    ) -> Response:
        """Recibe webhooks POST form-urlencoded firmados de Twilio WhatsApp (es/ht, D23)."""
        return await _handle_twilio_webhook(request, clock, is_get=False)

    @router.get("/webhooks/twilio", operation_id="twilio_webhook_receive_get")
    async def twilio_webhook_receive_get(
        request: Request,
        clock: Clock = Depends(get_clock),
    ) -> Response:
        """Recibe webhooks GET firmados de Twilio WhatsApp cuando Custom usa GET (es/ht, D23)."""
        return await _handle_twilio_webhook(request, clock, is_get=True)

    return router


class _TwilioWebhookReplyAdapter:
    """Envuelve el adaptador de canal en webhooks Twilio para caer a TwiML `<Message>` si REST falla."""

    def __init__(
        self,
        inner: ChannelPort,
        *,
        inbound_senders: set[str],
        twiml_replies: list[str],
    ) -> None:
        self._inner = inner
        self._inbound_senders = inbound_senders
        self._twiml_replies = twiml_replies

    @property
    def inner(self) -> ChannelPort:
        return self._inner

    @property
    def is_configured(self) -> bool:
        return bool(getattr(self._inner, "is_configured", False))

    async def send(self, message: OutboundMessage) -> SendResult:
        res = await self._inner.send(message)
        target = normalize_phone(message.recipient_ref)
        if (
            res.status != "SUBMITTED"
            and target
            and target in self._inbound_senders
            and (message.text or "").strip()
        ):
            self._twiml_replies.append((message.text or "").strip())
            logger.info(
                "Respuesta Twilio redirigida a TwiML fallback (motivo=%s)",
                res.error_code,
            )
            return SendResult(
                provider_message_id="twiml_reply",
                status="SUBMITTED",
                retryable=False,
                error_code=None,
                checked_at=res.checked_at,
                provenance="live",
            )
        return res

    def capability_report(self):
        return self._inner.capability_report()


async def _handle_twilio_webhook(
    request: Request,
    clock: Clock,
    *,
    is_get: bool,
) -> Response:
    settings = request.app.state.settings
    content_type = (request.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
    body_hash_ok = True
    if is_get:
        form_params = dict(request.query_params)
        sig_params: dict[str, str] | list[tuple[str, str]] = {}
        raw_body = (request.url.query or "").encode("utf-8")
    else:
        raw_body = await request.body()
        raw_text = raw_body.decode("utf-8", errors="replace")
        if content_type == "application/json":
            try:
                parsed_json = json.loads(raw_text) if raw_text else {}
            except ValueError:
                parsed_json = {}
            form_params = (
                {str(k): str(v) for k, v in parsed_json.items() if v is not None}
                if isinstance(parsed_json, dict)
                else {}
            )
            body_sha256 = (request.query_params.get("bodySHA256") or "").strip()
            if body_sha256:
                body_hash_ok = hmac.compare_digest(
                    hashlib.sha256(raw_body).hexdigest(),
                    body_sha256,
                )
            sig_params = {}
        else:
            raw_pairs = parse_qsl(raw_text, keep_blank_values=True)
            form_params = dict(raw_pairs)
            sig_params = raw_pairs

    signature = request.headers.get("X-Twilio-Signature")
    candidates: list[str] = []
    configured_url = getattr(settings, "twilio_webhook_url", "")
    if configured_url:
        if (is_get or content_type == "application/json") and request.url.query and "?" not in configured_url:
            candidates.append(f"{configured_url}?{request.url.query}")
        candidates.append(configured_url)
    forwarded_proto = (request.headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip()
    forwarded_host = (
        request.headers.get("X-Forwarded-Host") or request.headers.get("Host") or ""
    ).split(",", 1)[0].strip()
    if forwarded_proto and forwarded_host:
        suffix = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        candidates.append(f"{forwarded_proto}://{forwarded_host}{suffix}")
    candidates.append(str(request.url))

    prev_diag = getattr(request.app.state, "twilio_webhook_diag", None) or {}
    hits = int(prev_diag.get("hits", 0)) + 1
    sig_ok = body_hash_ok and any(
        verify_twilio_signature(url, sig_params, signature, settings.twilio_auth_token)
        for url in candidates
    )

    def _record_diag(status_code: int, envelopes_count: int = 0, twiml_count: int = 0) -> None:
        # Solo metadatos operacionales sin valores crudos, teléfonos, cuerpos ni secretos.
        request.app.state.twilio_webhook_diag = {
            "hits": hits,
            "last_method": "GET" if is_get else "POST",
            "last_content_type": content_type,
            "last_sig_present": bool(signature),
            "last_sig_ok": bool(sig_ok),
            "last_status": status_code,
            "last_envelopes": envelopes_count,
            "last_twiml_count": twiml_count,
            "last_keys": sorted(form_params.keys())[:30],
            "last_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }

    if not sig_ok:
        _record_diag(401)
        logger.warning(
            "Firma Twilio inválida (method=%s, sig_present=%s, token_configured=%s, candidates=%s)",
            "GET" if is_get else "POST",
            bool(signature),
            bool(settings.twilio_auth_token),
            candidates,
        )
        raise HTTPException(status_code=401, detail="Invalid Twilio signature")

    channel_adapter: ChannelPort = request.app.state.channel_adapter
    voice_adapter: VoicePort = request.app.state.voice_adapter
    translator: TranslationPort = request.app.state.translator
    inbox_store: ChannelInboxStore = request.app.state.inbox_store
    echo_store: VoiceEchoStore = request.app.state.echo_store
    lang_store: LanguagePreferenceStore = request.app.state.lang_store
    resolver: ChannelIdentityResolver = request.app.state.identity_resolver
    llm_client = getattr(request.app.state, "llm_client", None)

    twilio_adapter = (
        channel_adapter
        if isinstance(channel_adapter, TwilioWhatsAppAdapter)
        else TwilioWhatsAppAdapter(
            account_sid=settings.twilio_account_sid,
            auth_token=settings.twilio_auth_token,
            whatsapp_from=settings.twilio_whatsapp_from,
            allowed_numbers=settings.whatsapp_allowed_numbers,
        )
    )

    now = clock.now()
    payload_hash = hashlib.sha256(raw_body).hexdigest()
    envelopes = twilio_adapter.parse_webhook(form_params, received_at=now, epoch="demo")
    inbound_senders = {
        normalize_phone(env.reply_target or "")
        for env in envelopes
        if env.reply_target
    }
    twiml_replies: list[str] = []
    reply_adapter: ChannelPort = _TwilioWebhookReplyAdapter(
        channel_adapter,
        inbound_senders=inbound_senders,
        twiml_replies=twiml_replies,
    )

    for env in envelopes:
        if not inbox_store.record_if_new(env):
            continue
        await _handle_envelope(
            env,
            settings=settings,
            clock=clock,
            voice_adapter=voice_adapter,
            channel_adapter=reply_adapter,
            translator=translator,
            media_adapter=twilio_adapter,
            echo_store=echo_store,
            lang_store=lang_store,
            resolver=resolver,
            payload_hash=payload_hash,
            now=now,
            llm_client=llm_client,
        )

    _record_diag(200, envelopes_count=len(envelopes), twiml_count=len(twiml_replies))
    if twiml_replies:
        messages_xml = "".join(f"<Message>{xml_escape(text)}</Message>" for text in twiml_replies)
        xml_payload = f'<?xml version="1.0" encoding="UTF-8"?><Response>{messages_xml}</Response>'
    else:
        xml_payload = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'
    return Response(content=xml_payload, media_type="text/xml", status_code=200)


async def _send_reply(
    channel_adapter: ChannelPort,
    envelope: InboundEnvelope,
    text: str,
    *,
    locale: str = "es",
    buttons: tuple[tuple[str, str], ...] = (),
) -> None:
    if not envelope.reply_target:
        return
    use_buttons = bool(buttons)
    outbound = OutboundMessage(
        outbox_id=f"out_{uuid.uuid4().hex[:12]}",
        dedupe_key=f"reply:{envelope.provider_event_id}",
        recipient_ref=envelope.reply_target,
        kind="BUTTONS" if use_buttons else "TEXT",
        text=text,
        buttons=buttons if use_buttons else (),
        locale=locale,
        correlation_id=envelope.correlation_id,
        epoch=envelope.epoch,
    )
    result = await channel_adapter.send(outbound)
    if result.status != "SUBMITTED":
        logger.warning(
            "Fallo enviando respuesta por canal (status=%s, error_code=%s)",
            result.status,
            result.error_code,
        )


def _resolve_counterpart_target(settings: Any, sender_phone: str | None) -> tuple[str, str] | None:
    contractor_phone = normalize_phone(getattr(settings, "whatsapp_contractor_number", ""))
    clean_sender = normalize_phone(sender_phone or "")
    if not contractor_phone or not clean_sender:
        return None
    if clean_sender != contractor_phone:
        return mask_subject_ref(contractor_phone), contractor_phone
    for candidate in getattr(settings, "whatsapp_allowed_numbers", ()):
        clean_cand = normalize_phone(candidate)
        if clean_cand and clean_cand != contractor_phone:
            return mask_subject_ref(clean_cand), clean_cand
    return None


async def _try_bidirectional_relay(
    envelope: InboundEnvelope,
    *,
    text: str,
    sender_lang: str,
    settings: Any,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    translator: TranslationPort,
    lang_store: LanguagePreferenceStore,
    now: datetime,
) -> bool:
    counterpart = _resolve_counterpart_target(settings, envelope.reply_target)
    if counterpart is None:
        return False
    recipient_ref, recipient_phone = counterpart
    relay = BidirectionalRelayService(
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
        translator=translator,
        lang_store=lang_store,
    )
    res = await relay.relay_message(
        sender_ref=envelope.channel_subject_ref,
        recipient_ref=recipient_ref,
        recipient_reply_target=recipient_phone,
        correlation_id=envelope.correlation_id,
        text=text,
        source_language_hint=sender_lang,
        include_audio_reply=bool(settings.voice_enabled and settings.voice_tts_reply_enabled),
        epoch=envelope.epoch,
        now=now,
    )
    if res.translation_status in {"OK", "UNCHANGED"}:
        target_name = language_display_name(res.target_language, in_language=sender_lang)
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("relay_sent", language=sender_lang, lang_name=target_name),
            locale=sender_lang,
        )
        return True
    await _send_reply(
        channel_adapter,
        envelope,
        render_system_message("translation_unavailable", language=sender_lang),
        locale=sender_lang,
    )
    return True


async def _execute_core_and_reply(
    envelope: InboundEnvelope,
    *,
    parsed: ParsedCommand,
    sender_lang: str,
    settings: Any,
    clock: Clock,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    lang_store: LanguagePreferenceStore,
    resolver: ChannelIdentityResolver,
) -> bool:
    """Ejecuta el comando en el Core si el remitente corresponde a un trabajador real."""
    bridge = CoreChannelBridge(resolver)
    outcome = bridge.execute_command(
        settings.database_path,
        clock=clock,
        subject_ref=envelope.channel_subject_ref,
        raw_phone=envelope.reply_target,
        parsed=parsed,
        provider_event_id=envelope.provider_event_id,
        language=sender_lang,
    )
    if not outcome.handled_by_core:
        return False

    # Nota: los botones nativos interactivos aplican sobre Meta WhatsApp Cloud API.
    raw_channel_adapter = getattr(channel_adapter, "inner", channel_adapter)
    reply_buttons = (
        outcome.reply_buttons
        if (
            getattr(settings, "whatsapp_interactive_buttons", False)
            and isinstance(raw_channel_adapter, WhatsAppCloudAdapter)
        )
        else ()
    )
    await _send_reply(
        channel_adapter,
        envelope,
        outcome.reply_text,
        locale=sender_lang,
        buttons=reply_buttons,
    )

    if outcome.should_dispatch_outbox:
        dispatcher = CoreOutboxDispatcher(
            channel_adapter=raw_channel_adapter,
            voice_adapter=voice_adapter,
            lang_store=lang_store,
            resolver=resolver,
        )
        await dispatcher.dispatch_pending(
            settings.database_path,
            clock=clock,
            include_tts_audio=bool(settings.voice_enabled and settings.voice_tts_reply_enabled),
            interactive_buttons=bool(getattr(settings, "whatsapp_interactive_buttons", False)),
            only_templates={"recovery.offered"},
        )
    return True


async def _try_whatsapp_profile_interview(
    envelope: InboundEnvelope,
    *,
    text: str,
    channel: str,
    sender_lang: str,
    settings: Any,
    clock: Clock,
    channel_adapter: ChannelPort,
    resolver: ChannelIdentityResolver,
    llm_client: Any,
) -> bool:
    """Conecta audio transcrito o texto libre con Smart Profile (sin confirmar nunca por audio)."""
    if not (text or "").strip():
        return False
    conn = connect(settings.database_path)
    try:
        resolved = resolver.resolve_worker(
            conn,
            subject_ref=envelope.channel_subject_ref,
            raw_phone=envelope.reply_target,
        )
        if resolved is None:
            return False
        tenant_id, worker_id = resolved
        open_sess = conn.execute(
            "SELECT id, status FROM interview_sessions "
            "WHERE tenant_id = ? AND worker_id = ? AND status IN ('DRAFT', 'AWAITING_CONFIRMATION') "
            "ORDER BY updated_at DESC LIMIT 1",
            (tenant_id, worker_id),
        ).fetchone()

        normalized = text.strip().upper()
        if channel == "text" and open_sess is not None and normalized in {
            "CONFIRMO PERFIL",
            "KONFIME PWOFIL",
            "CONFIRMAR PERFIL",
        }:
            conf = smart_profile.confirm_interview_session(
                conn,
                clock,
                tenant_id=tenant_id,
                worker_id=worker_id,
                session_id=str(open_sess["id"]),
                confirm=True,
                actor_id=worker_id,
            )
            reply = (
                f"Pwofil ou mete ajou (v{conf['profile_version']}). Mèsi!"
                if sender_lang == "ht"
                else f"Listo, actualizamos tu Pasaporte Laboral (v{conf['profile_version']})."
            )
            await _send_reply(channel_adapter, envelope, reply, locale=sender_lang)
            return True

        if llm_client is None or not llm_client.available():
            return False

        turn = smart_profile.run_interview_turn(
            conn,
            clock,
            tenant_id=tenant_id,
            worker_id=worker_id,
            message=text,
            channel="voice" if channel == "voice" else "whatsapp",
            language=sender_lang,
            session_id=str(open_sess["id"]) if open_sess else None,
            llm_client=llm_client,
        )
        suffix = (
            '\nReponn "KONFIME PWOFIL" alekri si tout enfòmasyon sa yo kòrèk.'
            if sender_lang == "ht" and turn["status"] == "AWAITING_CONFIRMATION"
            else (
                '\nResponde "CONFIRMO PERFIL" por escrito para guardar estos datos.'
                if turn["status"] == "AWAITING_CONFIRMATION"
                else ""
            )
        )
        await _send_reply(channel_adapter, envelope, f"{turn['assistant_reply']}{suffix}", locale=sender_lang)
        return True
    except YuntaError:
        return False
    finally:
        conn.close()


async def _handle_envelope(
    envelope: InboundEnvelope,
    *,
    settings: Any,
    clock: Clock,
    voice_adapter: VoicePort,
    channel_adapter: ChannelPort,
    translator: TranslationPort,
    media_adapter: WhatsAppCloudAdapter | TwilioWhatsAppAdapter,
    echo_store: VoiceEchoStore,
    lang_store: LanguagePreferenceStore,
    resolver: ChannelIdentityResolver,
    payload_hash: str,
    now: datetime,
    llm_client: Any = None,
) -> None:
    if envelope.event_kind == InboundEventKind.DELIVERY_STATUS:
        conn = connect(settings.database_path)
        try:
            handle_callback(
                conn,
                provider=envelope.provider,
                provider_event_id=envelope.provider_event_id,
                tenant_id=None,
                payload_hash=payload_hash,
                received_at=now,
            )
        finally:
            conn.close()
        return

    default_lang = normalize_language_code(getattr(settings, "whatsapp_worker_default_language", "es")) or "es"
    sender_lang = lang_store.get_preference(envelope.channel_subject_ref, default=default_lang)

    if envelope.event_kind == InboundEventKind.AUDIO:
        if not settings.voice_enabled:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("voice_disabled", language=sender_lang),
                locale=sender_lang,
            )
            return

        if not envelope.media_ref:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("audio_read_error", language=sender_lang),
                locale=sender_lang,
            )
            return

        try:
            audio_bytes, mime_type = await media_adapter.fetch_media(envelope.media_ref)
        except MediaDownloadError as exc:
            logger.warning("Fallo descargando audio de WhatsApp (%s)", exc.error_code)
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("audio_read_error", language=sender_lang),
                locale=sender_lang,
            )
            return

        stt = await voice_adapter.transcribe(
            TranscribeInput(
                audio_bytes=audio_bytes,
                mime_type=mime_type or envelope.media_mime,
                locale=None,
            )
        )
        if stt.status != "OK" or not stt.transcript:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("stt_failed", language=sender_lang),
                locale=sender_lang,
            )
            return

        sender_lang = lang_store.record_detected_language(
            envelope.channel_subject_ref,
            stt.language_code,
            default=sender_lang,
            now=now,
        )
        parsed = parse_deterministic_command(stt.transcript, allow_echo_shortcut=False)

        if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
            saved_lang = lang_store.set_preference(
                envelope.channel_subject_ref,
                parsed.target_language,
                explicit=True,
                now=now,
            )
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message(
                    "language_updated",
                    language=saved_lang,
                    lang_name=language_display_name(saved_lang, in_language=saved_lang),
                ),
                locale=saved_lang,
            )
            return

        actionable = {
            CommandKind.ACCEPT,
            CommandKind.DECLINE,
            CommandKind.CANCEL_REQUEST,
            CommandKind.CANCEL_CONFIRM,
            CommandKind.STATUS,
        }
        if parsed.kind in actionable:
            # Invariante D23: audio nunca muta el Core directamente; solo crea eco escrito.
            orchestrator = VoiceCommandOrchestrator(
                echo_store,
                echo_ttl_seconds=settings.voice_echo_ttl_seconds,
            )
            echo_result = orchestrator.handle_transcript(
                subject_ref=envelope.channel_subject_ref,
                transcript=stt.transcript,
                source_event_id=envelope.provider_event_id,
                language=sender_lang,
                now=now,
            )
            echo_buttons = (
                voice_echo_buttons(sender_lang)
                if (
                    getattr(settings, "whatsapp_interactive_buttons", False)
                    and isinstance(channel_adapter, WhatsAppCloudAdapter)
                )
                else ()
            )
            await _send_reply(
                channel_adapter,
                envelope,
                echo_result.reply_text,
                locale=sender_lang,
                buttons=echo_buttons,
            )
            return

        if parsed.kind == CommandKind.UNKNOWN:
            relayed = await _try_bidirectional_relay(
                envelope,
                text=stt.transcript,
                sender_lang=sender_lang,
                settings=settings,
                voice_adapter=voice_adapter,
                channel_adapter=channel_adapter,
                translator=translator,
                lang_store=lang_store,
                now=now,
            )
            if relayed:
                return

            interviewed = await _try_whatsapp_profile_interview(
                envelope,
                text=stt.transcript,
                channel="voice",
                sender_lang=sender_lang,
                settings=settings,
                clock=clock,
                channel_adapter=channel_adapter,
                resolver=resolver,
                llm_client=llm_client,
            )
            if interviewed:
                return

        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("audio_unclear", language=sender_lang),
            locale=sender_lang,
        )
        return

    # TEXT o BUTTON: primero verificar si responde a un eco de voz pendiente.
    active_pending = echo_store.get_active_for_subject(envelope.channel_subject_ref, now=now)
    parsed = parse_deterministic_command(
        envelope.text or "",
        allow_echo_shortcut=active_pending is not None,
    )

    if parsed.kind == CommandKind.SET_LANGUAGE and parsed.target_language:
        saved_lang = lang_store.set_preference(
            envelope.channel_subject_ref,
            parsed.target_language,
            explicit=True,
            now=now,
        )
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message(
                "language_updated",
                language=saved_lang,
                lang_name=language_display_name(saved_lang, in_language=saved_lang),
            ),
            locale=saved_lang,
        )
        return

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CONFIRM:
        resolved = echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CONFIRMED",
            now=now,
        )
        if resolved and resolved.status == "CONFIRMED":
            confirmed_cmd = ParsedCommand(
                kind=resolved.intent_kind,
                faena_code=resolved.faena_code,
                normalized_text=resolved.summary_text,
                reason_code="voice_echo_confirmed",
            )
            handled = await _execute_core_and_reply(
                envelope,
                parsed=confirmed_cmd,
                sender_lang=sender_lang,
                settings=settings,
                clock=clock,
                voice_adapter=voice_adapter,
                channel_adapter=channel_adapter,
                lang_store=lang_store,
                resolver=resolver,
            )
            if not handled:
                await _send_reply(
                    channel_adapter,
                    envelope,
                    render_system_message(
                        "echo_confirmed",
                        language=sender_lang,
                        summary=resolved.summary_text,
                    ),
                    locale=sender_lang,
                )
        else:
            await _send_reply(
                channel_adapter,
                envelope,
                render_system_message("echo_expired", language=sender_lang),
                locale=sender_lang,
            )
        return

    if active_pending is not None and parsed.kind == CommandKind.ECHO_CANCEL:
        echo_store.resolve_pending(
            active_pending.pending_action_id,
            new_status="CANCELLED",
            now=now,
        )
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("echo_cancelled", language=sender_lang),
            locale=sender_lang,
        )
        return

    if parsed.kind == CommandKind.HELP:
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("help", language=sender_lang),
            locale=sender_lang,
        )
        return

    if parsed.kind == CommandKind.UNKNOWN and (envelope.text or "").strip():
        relayed = await _try_bidirectional_relay(
            envelope,
            text=(envelope.text or "").strip(),
            sender_lang=sender_lang,
            settings=settings,
            voice_adapter=voice_adapter,
            channel_adapter=channel_adapter,
            translator=translator,
            lang_store=lang_store,
            now=now,
        )
        if relayed:
            return
        interviewed = await _try_whatsapp_profile_interview(
            envelope,
            text=(envelope.text or "").strip(),
            channel="text",
            sender_lang=sender_lang,
            settings=settings,
            clock=clock,
            channel_adapter=channel_adapter,
            resolver=resolver,
            llm_client=llm_client,
        )
        if interviewed:
            return

    if parsed.requires_clarification:
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message("clarification", language=sender_lang),
            locale=sender_lang,
        )
        return

    handled = await _execute_core_and_reply(
        envelope,
        parsed=parsed,
        sender_lang=sender_lang,
        settings=settings,
        clock=clock,
        voice_adapter=voice_adapter,
        channel_adapter=channel_adapter,
        lang_store=lang_store,
        resolver=resolver,
    )
    if not handled:
        await _send_reply(
            channel_adapter,
            envelope,
            render_system_message(
                "command_received",
                language=sender_lang,
                label=parsed.command_label(language=sender_lang),
            ),
            locale=sender_lang,
        )
