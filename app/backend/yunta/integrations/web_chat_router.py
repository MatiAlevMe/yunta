"""Router HTTP autenticado para el canal de chat operativo embebido (/api/channel/chat/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict

from yunta.api.deps import get_clock, require_role
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError
from yunta.integrations.command_parser import VoiceEchoStore
from yunta.integrations.contracts import VoicePort
from yunta.integrations.core_bridge import ChannelIdentityResolver
from yunta.integrations.translation import LanguagePreferenceStore, TranslationPort
from yunta.integrations.web_chat import (
    WebChatStore,
    handle_web_chat_audio,
    handle_web_chat_text,
    require_worker_in_tenant,
    sync_outbox_to_web_chat,
    web_subject_ref,
)


class _WebChatMessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    worker_id: str | None = None
    language: str | None = None


def build_web_chat_router() -> APIRouter:
    """Construye los endpoints del chat en vivo embebido bajo /api/channel/chat/*."""
    router = APIRouter()

    @router.get("/channel/chat/threads", operation_id="list_web_chat_threads")
    async def list_web_chat_threads(
        request: Request,
        session=Depends(require_role("CONTRACTOR", "SYSTEM", "REVIEWER")),
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Lista hilos del chat operativo embebido sincronizados con outbox (solo tenant actual)."""
        settings = request.app.state.settings
        chat_store: WebChatStore = request.app.state.web_chat_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store
        sync_outbox_to_web_chat(
            settings.database_path,
            chat_store,
            lang_store,
            clock=clock,
            tenant_id=session.tenant_id,
        )
        return {
            "threads": chat_store.list_threads(session.tenant_id, lang_store),
            "voice_enabled": bool(settings.voice_enabled),
        }

    @router.get("/channel/chat/messages", operation_id="list_web_chat_messages")
    async def list_web_chat_messages(
        request: Request,
        worker_id: str | None = Query(default=None),
        session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM", "REVIEWER")),
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Devuelve historial cronológico y estado de eco pendiente para un trabajador."""
        settings = request.app.state.settings
        chat_store: WebChatStore = request.app.state.web_chat_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store
        echo_store: VoiceEchoStore = request.app.state.echo_store

        if session.role == "WORKER":
            if worker_id and worker_id != session.actor_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "No puedes leer mensajes de otro trabajador")
            target_worker = session.actor_id
        else:
            target_worker = (worker_id or "W01").strip()

        target_worker, default_lang = require_worker_in_tenant(
            settings.database_path,
            session.tenant_id,
            target_worker,
        )
        sync_outbox_to_web_chat(
            settings.database_path,
            chat_store,
            lang_store,
            clock=clock,
            tenant_id=session.tenant_id,
            worker_id=target_worker,
        )
        subject_ref = web_subject_ref(session.tenant_id, target_worker)
        lang = lang_store.get_preference(subject_ref, default=default_lang)
        active_pending = echo_store.get_active_for_subject(subject_ref, now=clock.now())
        return {
            "worker_id": target_worker,
            "language": lang,
            "voice_enabled": bool(settings.voice_enabled),
            "has_pending_echo": active_pending is not None,
            "messages": chat_store.list_messages(session.tenant_id, target_worker),
        }

    @router.post("/channel/chat/messages", operation_id="send_web_chat_message")
    async def send_web_chat_message(
        payload: _WebChatMessagePayload,
        request: Request,
        session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Envía mensaje o comando es/ht al Core (trabajador) o al trabajador (contratista)."""
        settings = request.app.state.settings
        chat_store: WebChatStore = request.app.state.web_chat_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store
        echo_store: VoiceEchoStore = request.app.state.echo_store
        resolver: ChannelIdentityResolver = request.app.state.identity_resolver
        translator: TranslationPort = request.app.state.translator

        if session.role == "WORKER":
            if payload.worker_id and payload.worker_id != session.actor_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "No puedes enviar mensajes como otro trabajador")
            target_worker = session.actor_id
        else:
            if not payload.worker_id or not payload.worker_id.strip():
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "worker_id es obligatorio para el contratista")
            target_worker = payload.worker_id.strip()

        target_worker, default_lang = require_worker_in_tenant(
            settings.database_path,
            session.tenant_id,
            target_worker,
        )
        sync_outbox_to_web_chat(
            settings.database_path,
            chat_store,
            lang_store,
            clock=clock,
            tenant_id=session.tenant_id,
            worker_id=target_worker,
        )
        mutated = await handle_web_chat_text(
            database_path=settings.database_path,
            clock=clock,
            store=chat_store,
            lang_store=lang_store,
            echo_store=echo_store,
            resolver=resolver,
            translator=translator,
            tenant_id=session.tenant_id,
            worker_id=target_worker,
            default_worker_lang=default_lang,
            actor_role=session.role,
            text=payload.text,
            explicit_language=payload.language if session.role == "WORKER" else None,
        )
        subject_ref = web_subject_ref(session.tenant_id, target_worker)
        lang = lang_store.get_preference(subject_ref, default=default_lang)
        active_pending = echo_store.get_active_for_subject(subject_ref, now=clock.now())
        return {
            "worker_id": target_worker,
            "language": lang,
            "voice_enabled": bool(settings.voice_enabled),
            "has_pending_echo": active_pending is not None,
            "mutated_core": mutated,
            "messages": chat_store.list_messages(session.tenant_id, target_worker),
        }

    @router.post("/channel/chat/audio", operation_id="send_web_chat_audio")
    async def send_web_chat_audio(
        request: Request,
        worker_id: str | None = Query(default=None),
        session=Depends(require_role("WORKER", "CONTRACTOR", "SYSTEM")),
        clock: Clock = Depends(get_clock),
    ) -> dict[str, Any]:
        """Transcribe nota/archivo de voz en memoria (D23): contratista envía texto al hilo; trabajador crea eco."""
        settings = request.app.state.settings
        chat_store: WebChatStore = request.app.state.web_chat_store
        lang_store: LanguagePreferenceStore = request.app.state.lang_store
        echo_store: VoiceEchoStore = request.app.state.echo_store
        voice_adapter: VoicePort = request.app.state.voice_adapter
        translator: TranslationPort = request.app.state.translator

        if session.role == "WORKER":
            if worker_id and worker_id.strip() != session.actor_id:
                raise YuntaError(ErrorCode.FORBIDDEN, "No puedes enviar audio como otro trabajador")
            target_worker = session.actor_id
        else:
            if not worker_id or not worker_id.strip():
                raise YuntaError(ErrorCode.VALIDATION_ERROR, "worker_id es obligatorio para el contratista")
            target_worker = worker_id.strip()

        target_worker, default_lang = require_worker_in_tenant(
            settings.database_path,
            session.tenant_id,
            target_worker,
        )
        sync_outbox_to_web_chat(
            settings.database_path,
            chat_store,
            lang_store,
            clock=clock,
            tenant_id=session.tenant_id,
            worker_id=target_worker,
        )
        audio_bytes = await request.body()
        mime_type = (request.headers.get("content-type") or "audio/webm").split(";", 1)[0].strip()
        audio_res = await handle_web_chat_audio(
            clock=clock,
            settings=settings,
            voice_adapter=voice_adapter,
            store=chat_store,
            lang_store=lang_store,
            echo_store=echo_store,
            tenant_id=session.tenant_id,
            worker_id=target_worker,
            default_worker_lang=default_lang,
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            actor_role=session.role,
            translator=translator,
        )
        subject_ref = web_subject_ref(session.tenant_id, target_worker)
        lang = lang_store.get_preference(subject_ref, default=default_lang)
        active_pending = echo_store.get_active_for_subject(subject_ref, now=clock.now())
        return {
            "worker_id": target_worker,
            "language": lang,
            "voice_enabled": bool(settings.voice_enabled),
            "has_pending_echo": active_pending is not None,
            "transcript": audio_res.get("transcript"),
            "detected_language": audio_res.get("detected_language"),
            "messages": chat_store.list_messages(session.tenant_id, target_worker),
        }

    return router
