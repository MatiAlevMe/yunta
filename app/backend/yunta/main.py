"""Aplicación FastAPI del MVP de Yunta (Backend Core READY + canales/voz D23)."""

from __future__ import annotations

import asyncio
import logging
import platform
import sqlite3
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from yunta import __version__
from yunta.agents.llm_client import MistralLLMClient
from yunta.agents.smart_profile import ProfileAgentPortBridge
from yunta.api.agents_routes import router as agents_router
from yunta.api.auth_routes import router as auth_router
from yunta.api.demo_routes import router as demo_router
from yunta.api.engines_routes import router as engines_router
from yunta.api.passport_routes import router as passport_router
from yunta.api.proof_routes import router as proof_router
from yunta.api.routes import router as api_router
from yunta.api.trust_routes import router as trust_router
from yunta.auth.rate_limit import LoginRateLimiter
from yunta.auth.users import ensure_demo_auth, passwords_from_settings
from yunta.config import Settings, get_settings
from yunta.contracts.errors import YuntaError
from yunta.contracts.extensions import CONTRACT_VERSION, ExtensionManifest, register_extension
from yunta.contracts.ports import Capability
from yunta.db import connect, read_runtime, register_boot
from yunta.engines.confidence_adapter import CROMA_MANIFEST, CromaSourceAdapter
from yunta.engines.optimizer_adapter import OPTIMIZER_MANIFEST, YoeOptimizerAdapter
from yunta.integrations.command_parser import VoiceEchoStore
from yunta.integrations.contracts import ChannelPort, VoicePort
from yunta.integrations.core_bridge import (
    ChannelIdentityResolver,
    CoreChannelPortBridge,
    CoreOutboxDispatcher,
    CoreVoicePortBridge,
)
from yunta.jobs.worker import background_worker_loop
from yunta.integrations.registry import PortRegistry
from yunta.integrations.translation import (
    LanguagePreferenceStore,
    TranslationPort,
    build_translator,
)
from yunta.integrations.voice import build_voice_adapter
from yunta.integrations.web_chat import WebChatStore
from yunta.integrations.webhook_router import build_channels_router
from yunta.integrations.twilio_whatsapp import TwilioWhatsAppAdapter
from yunta.integrations.whatsapp import (
    ChannelInboxStore,
    WhatsAppCloudAdapter,
    build_channel_adapter,
)
from yunta.persistence.migrator import migrate_path, migration_status

logger = logging.getLogger("yunta")


def _migration_status(path):
    conn = connect(path)
    try:
        return migration_status(conn)
    finally:
        conn.close()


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


def seed_if_empty(settings: Settings) -> str:
    """Siembra el escenario sintético solo si se pidió, la base está vacía y hay secreto de acceso.

    Pensado para un hosting sin CLI (Railway). Nunca reinicia una base con datos.
    """
    if not settings.demo_seed_if_empty:
        return "DESACTIVADA"
    conn = connect(settings.database_path)
    try:
        tenants = conn.execute("SELECT COUNT(*) FROM tenants").fetchone()[0]
    finally:
        conn.close()
    if tenants:
        return "BASE_CON_DATOS"
    if not settings.demo_access_code:
        logger.warning("DEMO_SEED_IF_EMPTY sin DEMO_ACCESS_CODE válido: no se siembra la demo")
        return "SIN_SECRETO"
    from yunta.contracts.clock import SystemClock
    from yunta.demo.reset import ResetRefused, reset_demo

    try:
        reset_demo(
            settings.database_path,
            SystemClock(),
            demo_mode=settings.demo_mode,
            force=True,
            access_code=settings.demo_access_code,
            passwords=passwords_from_settings(settings),
        )
    except ResetRefused as exc:
        logger.warning("Siembra de demo rechazada: %s", exc)
        return "RECHAZADA"
    logger.info("Escenario sintético sembrado en una base vacía")
    return "SEMBRADA"


def create_app(
    *,
    settings: Settings | None = None,
    voice_adapter: VoicePort | None = None,
    channel_adapter: ChannelPort | None = None,
    translator: TranslationPort | None = None,
    llm_client: MistralLLMClient | None = None,
) -> FastAPI:
    """Construye la aplicación FastAPI del Core + webhooks firmados (sin /api/voice/* ni /static/audio)."""

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        active_settings = settings or get_settings()
        app_instance.state.settings = active_settings
        app_instance.state.ports = PortRegistry()
        migrate_path(active_settings.database_path)
        app_instance.state.migrations = _migration_status(active_settings.database_path)
        app_instance.state.demo_seed = seed_if_empty(active_settings)
        app_instance.state.auth_seed = ensure_demo_auth(active_settings)
        app_instance.state.login_limiter = LoginRateLimiter(
            max_failures=active_settings.login_rate_limit_max_failures,
            window_seconds=active_settings.login_rate_limit_window_seconds,
            ip_max_failures=active_settings.login_rate_limit_ip_max_failures,
        )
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
        app_instance.state.web_chat_store = WebChatStore(active_settings.database_path)
        app_instance.state.identity_resolver = ChannelIdentityResolver(
            active_settings.whatsapp_worker_map
        )
        app_instance.state.outbox_dispatcher = CoreOutboxDispatcher(
            channel_adapter=active_channel,
            voice_adapter=active_voice,
            lang_store=app_instance.state.lang_store,
            resolver=app_instance.state.identity_resolver,
        )
        app_instance.state.voice_capability_cached = await active_voice.capability_report(verify_provider=False)

        if active_settings.voice_enabled:
            app_instance.state.ports.register(
                Capability.VOICE,
                CoreVoicePortBridge(enabled=True),
            )
        if isinstance(active_channel, (WhatsAppCloudAdapter, TwilioWhatsAppAdapter)) and active_channel.is_configured:
            app_instance.state.ports.register(
                Capability.CHANNEL,
                CoreChannelPortBridge(configured=True),
            )
        register_extension(app_instance.state.ports, OPTIMIZER_MANIFEST, YoeOptimizerAdapter())
        active_llm = llm_client or MistralLLMClient(active_settings)
        app_instance.state.llm_client = active_llm
        register_extension(
            app_instance.state.ports,
            ExtensionManifest(
                extension_id="yunta.smart_profile",
                version="1.0.0",
                capability=Capability.PROFILE_AGENT,
                contract_version=CONTRACT_VERSION,
                description="Agente conversacional de perfil laboral F03 vía Mistral LLM (es/ht, confirmación explícita).",
                enabled=active_llm.available(),
            ),
            ProfileAgentPortBridge(enabled=active_llm.available(), llm_client=active_llm),
        )
        croma_adapter = CromaSourceAdapter(active_settings)
        if croma_adapter.available():
            register_extension(
                app_instance.state.ports,
                CROMA_MANIFEST.model_copy(update={"enabled": True}),
                croma_adapter,
            )
        app_instance.state.croma_adapter = croma_adapter

        app_instance.state.egress = {"estado": "no verificado"}
        tasks: list[asyncio.Task[None]] = []
        worker_stop = asyncio.Event()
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

        if active_settings.background_jobs_enabled:
            tasks.append(asyncio.create_task(background_worker_loop(app_instance.state, worker_stop)))

        yield

        worker_stop.set()
        for task in tasks:
            if not task.done():
                task.cancel()

    application = FastAPI(
        title="Yunta — coordinación de cuadrillas",
        version=__version__,
        lifespan=lifespan,
        openapi_url="/openapi.json",
        docs_url="/docs",
    )

    def custom_openapi():
        from yunta.api.openapi import build_openapi

        return build_openapi(application)

    application.openapi = custom_openapi
    application.include_router(auth_router)
    application.include_router(api_router)
    application.include_router(demo_router)
    application.include_router(engines_router)
    application.include_router(agents_router)
    application.include_router(passport_router)
    application.include_router(proof_router)
    application.include_router(trust_router)
    application.include_router(build_channels_router())

    @application.exception_handler(YuntaError)
    async def yunta_error_handler(request: Request, exc: YuntaError) -> JSONResponse:
        headers = (
            {"Retry-After": str(exc.retry_after_seconds)}
            if exc.retry_after_seconds is not None
            else None
        )
        return JSONResponse(
            status_code=exc.http_status,
            content=exc.to_body(request.headers.get("X-Request-ID")),
            headers=headers,
        )

    @application.middleware("http")
    async def same_origin_guard(request: Request, call_next):
        """Defensa CSRF: las mutaciones con `Origin` deben venir del mismo host (ADR 0006)."""
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/"):
            if not request.url.path.endswith(("/webhooks/whatsapp", "/webhooks/twilio")):
                origin = request.headers.get("origin")
                if origin and urlsplit(origin).netloc != request.headers.get("host", ""):
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": {
                                "code": "FORBIDDEN",
                                "message": "Origen no permitido",
                                "details": {},
                                "request_id": request.headers.get("X-Request-ID"),
                                "retryable": False,
                            }
                        },
                    )
        return await call_next(request)

    @application.get("/api/salud", operation_id="get_salud")
    async def salud() -> dict:
        active_settings: Settings = application.state.settings
        runtime = read_runtime(active_settings.database_path)
        cached_voice = getattr(application.state, "voice_capability_cached", None)
        voice_cap = cached_voice or await application.state.voice_adapter.capability_report(
            verify_provider=False
        )
        channel_cap = application.state.channel_adapter.capability_report()
        translation_cap = application.state.translator.capability_report()
        croma_adapter = getattr(application.state, "croma_adapter", None)
        web_dist_dir = getattr(active_settings, "web_dist", None)
        canal_info: dict[str, object] = {
            "estado": channel_cap.status.value,
            "modo": channel_cap.mode,
            "motivo": channel_cap.reason_code,
        }
        twilio_diag = getattr(application.state, "twilio_webhook_diag", None)
        if channel_cap.mode == "twilio_whatsapp" or twilio_diag is not None:
            canal_info["diagnostico_webhook"] = twilio_diag or {"hits": 0}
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
            "migraciones": application.state.migrations,
            "siembra_demo": getattr(application.state, "demo_seed", "DESACTIVADA"),
            "auth_demo": getattr(application.state, "auth_seed", "DESACTIVADA"),
            "salida_https": application.state.egress,
            "capacidades": {
                "voz": {
                    "estado": voice_cap.status.value,
                    "modo": voice_cap.mode,
                    "motivo": voice_cap.reason_code,
                },
                "canal": canal_info,
                "traduccion": {
                    "estado": translation_cap.status.value,
                    "modo": translation_cap.mode,
                    "motivo": translation_cap.reason_code,
                },
            },
            "motores": {
                "optimizador": "despacho_gobernado" if active_settings.optimized_waves_enabled else "activo_solo_lectura",
                "recuperacion": "fifo_activo",
                "what_if": "aplicacion_gobernada" if active_settings.what_if_apply_enabled else "activo_solo_lectura",
                "confianza": "activo",
                "croma": "activo" if (croma_adapter and croma_adapter.available()) else "deshabilitado",
                "llm": "configurado_sin_sondeo" if application.state.llm_client.available() else "no_disponible",
                "frontend_spa": bool(web_dist_dir and (web_dist_dir / "index.html").is_file()),
            },
            "trabajos": {
                "habilitados": active_settings.background_jobs_enabled,
                "ultimo_ciclo_correcto": getattr(application.state, "jobs_last_success_at", None),
                "ultimo_error": getattr(application.state, "jobs_last_error_at", None),
            },
        }

    # UI compilada de `app/web` (Docker multi-stage). Middleware 404 para GET evita 405 en POST /api/*.
    # En local/tests `WEB_DIST` queda vacío y no se monta.
    web_dist = (settings or get_settings()).web_dist
    if web_dist is not None and (web_dist / "index.html").is_file():
        assets = web_dist / "assets"
        if assets.is_dir():
            application.mount("/assets", StaticFiles(directory=assets), name="web-assets")

        @application.middleware("http")
        async def spa_fallback_middleware(request: Request, call_next):
            response = await call_next(request)
            if response.status_code != 404 or request.method != "GET":
                return response
            full_path = request.url.path.lstrip("/")
            if (
                full_path == "api"
                or full_path.startswith(("api/", "static/", "assets/"))
                or full_path in {"openapi.json", "docs", "redoc"}
            ):
                return response
            root = web_dist.resolve()
            if full_path:
                candidate = (root / full_path).resolve()
                if candidate.is_relative_to(root) and candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(root / "index.html")
    elif web_dist is not None:
        logger.warning("WEB_DIST=%s no contiene index.html; no se sirve la UI", web_dist)

    return application


app = create_app()
