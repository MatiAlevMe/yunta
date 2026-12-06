"""Aplicación FastAPI del MVP de Yunta (ADR 0003 D8, D12, D22, D23)."""

from __future__ import annotations

import asyncio
import logging
import platform
import sqlite3
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI

from yunta import __version__
from yunta.config import Settings, get_settings
from yunta.db import read_runtime, register_boot
from yunta.integrations.command_parser import VoiceEchoStore
from yunta.integrations.contracts import ChannelPort, VoicePort
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationPort,
    build_translator,
)
from yunta.integrations.voice import build_voice_adapter
from yunta.integrations.webhook_router import build_channels_router
from yunta.integrations.whatsapp import ChannelInboxStore, build_channel_adapter

logger = logging.getLogger("yunta")


async def check_egress(settings: Settings) -> dict:
    """Comprueba una llamada saliente HTTPS. Cualquier respuesta HTTP prueba que la red sale."""
    checked_at = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        async with httpx.AsyncClient(timeout=settings.egress_timeout_s) as client:
            response = await client.get(settings.egress_url)
        return {
            "destino": settings.egress_url,
            "alcanzable": True,
            "http_status": response.status_code,
            "verificado_en": checked_at,
        }
    except httpx.HTTPError as exc:
        logger.warning("Salida HTTPS fallida hacia %s: %s", settings.egress_url, type(exc).__name__)
        return {
            "destino": settings.egress_url,
            "alcanzable": False,
            "error": type(exc).__name__,
            "verificado_en": checked_at,
        }


def create_app(
    *,
    settings: Settings | None = None,
    voice_adapter: VoicePort | None = None,
    channel_adapter: ChannelPort | None = None,
    translator: TranslationPort | None = None,
) -> FastAPI:
    """Construye la aplicación FastAPI (sin montar nunca /api/voice/* ni /static/audio)."""

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        active_settings = settings or get_settings()
        app_instance.state.settings = active_settings
        register_boot(active_settings.database_path)

        active_voice = voice_adapter or build_voice_adapter(active_settings)
        active_channel = channel_adapter or build_channel_adapter(active_settings)
        active_translator = translator or build_translator(active_settings)
        app_instance.state.voice_adapter = active_voice
        app_instance.state.channel_adapter = active_channel
        app_instance.state.translator = active_translator
        app_instance.state.inbox_store = ChannelInboxStore(active_settings.database_path)
        app_instance.state.echo_store = VoiceEchoStore(active_settings.database_path)
        app_instance.state.lang_store = LanguagePreferenceStore(active_settings.database_path)
        app_instance.state.voice_capability_cached = None

        app_instance.state.egress = {"estado": "no verificado"}
        tasks: list[asyncio.Task[None]] = []
        if active_settings.verify_egress:
            async def _run_egress() -> None:
                app_instance.state.egress = await check_egress(active_settings)

            tasks.append(asyncio.create_task(_run_egress()))

        if active_settings.voice_enabled and active_settings.verify_voice_provider:
            async def _run_voice_probe() -> None:
                app_instance.state.voice_capability_cached = await active_voice.capability_report(
                    verify_provider=True
                )

            tasks.append(asyncio.create_task(_run_voice_probe()))

        yield

        for task in tasks:
            if not task.done():
                task.cancel()

    application = FastAPI(
        title="Yunta — coordinación de cuadrillas",
        version=__version__,
        lifespan=lifespan,
    )
    application.include_router(build_channels_router())

    @application.get("/api/salud")
    async def salud() -> dict:
        active_settings: Settings = application.state.settings
        runtime = read_runtime(active_settings.database_path)
        cached_voice = getattr(application.state, "voice_capability_cached", None)
        voice_cap = cached_voice or await application.state.voice_adapter.capability_report(
            verify_provider=False
        )
        channel_cap = application.state.channel_adapter.capability_report()
        translation_cap = application.state.translator.capability_report()
        return {
            "estado": "ok",
            "version": __version__,
            "modo_demo": active_settings.demo_mode,
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "base": {
                "archivo": active_settings.database_path.name,
                "arranques": runtime["boot_count"] if runtime else 0,
                "primer_arranque": runtime["first_boot_at"] if runtime else None,
                "ultimo_arranque": runtime["last_boot_at"] if runtime else None,
            },
            "salida_https": application.state.egress,
            "capacidades": {
                "voz": {
                    "estado": voice_cap.status.value,
                    "modo": voice_cap.mode,
                    "motivo": voice_cap.reason_code,
                },
                "canal": {
                    "estado": channel_cap.status.value,
                    "modo": channel_cap.mode,
                    "motivo": channel_cap.reason_code,
                },
                "traduccion": {
                    "estado": translation_cap.status.value,
                    "modo": translation_cap.mode,
                    "motivo": translation_cap.reason_code,
                },
            },
        }

    return application


app = create_app()
