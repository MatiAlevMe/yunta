"""Configuración leída desde variables de entorno. Sin valores secretos por defecto."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _find_env_file(start: Path) -> Path | None:
    """Devuelve el `.env` más cercano en los primeros niveles, sin asumir la profundidad.

    En el repositorio el paquete vive en `app/backend/yunta/` (cuatro niveles hasta la raíz); en el
    contenedor, en `/srv/yunta/`, con menos. Acceder a `parents[3]` sin comprobar levantaba
    `IndexError` dentro de la imagen y el servicio no arrancaba.
    """
    for parent in start.resolve().parents[:4]:
        candidate = parent / ".env"
        if candidate.is_file():
            return candidate
    return None


def _load_local_env() -> None:
    """Carga `.env` local sin dependencia externa; el entorno del proceso siempre prevalece."""
    env_path = _find_env_file(Path(__file__))
    if env_path is None:
        return
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        item = line.strip()
        if not item or item.startswith("#") or "=" not in item:
            continue
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_local_env()


def _flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "si", "sí", "yes"}


def _int_env(name: str, default: int, *, minimum: int = 1) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        parsed = int(value.strip())
        return parsed if parsed >= minimum else default
    except ValueError:
        return default


def _float_env(name: str, default: float, *, minimum: float = 0.0) -> float:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        parsed = float(value.strip())
        return parsed if parsed >= minimum else default
    except ValueError:
        return default


def _csv_tuple(name: str) -> tuple[str, ...]:
    raw = os.getenv(name, "")
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _path_env(name: str) -> Path | None:
    raw = os.getenv(name, "").strip()
    return Path(raw) if raw else None


def parse_worker_map(raw: str) -> tuple[tuple[str, str], ...]:
    """Parsea WHATSAPP_WORKER_MAP ('W01:56911111111,W02:56922222222') a pares (worker_id, phone)."""
    pairs: list[tuple[str, str]] = []
    for entry in (raw or "").split(","):
        cleaned = entry.strip()
        if not cleaned or ":" not in cleaned:
            continue
        worker_id, phone = cleaned.split(":", 1)
        w = worker_id.strip()
        p = phone.strip()
        if w and p:
            pairs.append((w, p))
    return tuple(pairs)


@dataclass(frozen=True)
class Settings:
    database_path: Path
    demo_mode: bool
    verify_egress: bool
    egress_url: str
    egress_timeout_s: float
    # Voz (ADR 0003 D23): apagada por defecto.
    voice_enabled: bool = False
    verify_voice_provider: bool = False
    voice_echo_ttl_seconds: int = 180
    voice_tts_reply_enabled: bool = False
    # Traducción bidireccional de mensajes libres (plantillas es/ht siempre activas).
    translation_enabled: bool = False
    translation_api_key: str = ""
    translation_base_url: str = "https://inkling.velum.sh/v1"
    translation_model: str = "inkling-2-mini"
    # Canal (ADR 0003 D6/D12/D17): simulado por defecto hasta configurar Meta.
    channel_mode: str = "simulated"
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_graph_version: str = "v21.0"
    whatsapp_allowed_numbers: tuple[str, ...] = ()
    whatsapp_worker_map: tuple[tuple[str, str], ...] = ()
    whatsapp_contractor_number: str = ""
    whatsapp_worker_default_language: str = "es"
    whatsapp_interactive_buttons: bool = False
    whatsapp_auto_dispatch: bool = False
    # Canal Twilio Sandbox para WhatsApp (alternativa sin verificación de empresa).
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    twilio_webhook_url: str = ""
    # UI compilada de `app/web`. Vacío en local/tests; `/srv/web` en la imagen Docker.
    web_dist: Path | None = None
    # Acceso demo (D16): los códigos se derivan de este secreto; sin él, la siembra no crea sesiones.
    demo_access_code: str = ""
    # Login demo (ADR 0006): usuarios sembrados y sesión persistida en SQLite.
    demo_password_contratista: str = ""
    demo_password_trabajador: str = ""
    demo_password_trabajador2: str = ""
    demo_password_trabajador3: str = ""
    demo_password_trabajador4: str = ""
    demo_password_revisor: str = ""
    session_ttl_hours: int = 168
    session_cookie_name: str = "yunta_session"
    session_cookie_secure: bool = True
    # Mitigación de fuerza bruta en memoria (B-127): no es distribuida ni de producción.
    login_rate_limit_max_failures: int = 5
    login_rate_limit_window_seconds: int = 300
    login_rate_limit_ip_max_failures: int = 50
    # Detrás de un proxy (Railway), confiar en X-Forwarded-For solo si se habilita explícitamente.
    trust_proxy_headers: bool = False
    # Siembra el escenario sintético al arrancar si la base está vacía (hosting sin CLI).
    demo_seed_if_empty: bool = False
    # Croma normativo contextual (F09): fail-closed por defecto.
    croma_enabled: bool = False
    croma_api_key: str = ""
    croma_base_url: str = "https://api.croma.run"
    # Extensiones operacionales gobernadas por bandera (ADR 0007 propuesta): apagadas por defecto.
    optimized_waves_enabled: bool = False
    what_if_apply_enabled: bool = False
    llm_enabled: bool = False
    llm_provider: str = "mistral"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.mistral.ai/v1"
    llm_model: str = "mistral-small-latest"
    llm_timeout_seconds: float = 20.0
    llm_max_retries: int = 2
    llm_max_tokens: int = 4096
    # Tarifas verificadas de Mistral Small 4 (mistral-small-latest): USD por millón de tokens.
    # Se pueden sobreescribir si el proveedor cambia de modelo o de precio.
    llm_cost_input_per_mtok: float = 0.15
    llm_cost_output_per_mtok: float = 0.6
    evaluation_min_sample: int = 5
    proof_challenge_required: bool = False
    proof_challenge_secret: str = field(default="", repr=False)
    proof_challenge_ttl_seconds: int = 300
    background_jobs_enabled: bool = False
    jobs_poll_seconds: int = 30
    simulation_artifacts_dir: Path | None = None


def get_settings() -> Settings:
    raw_channel_mode = os.getenv("CHANNEL_MODE", "simulated").strip().lower()
    if raw_channel_mode == "twilio":
        raw_channel_mode = "twilio_whatsapp"
    channel_mode = (
        raw_channel_mode
        if raw_channel_mode in {"simulated", "whatsapp", "twilio_whatsapp"}
        else "simulated"
    )
    translation_api_key = (
        os.getenv("TRANSLATION_API_KEY", "").strip()
        or os.getenv("INKLING_API_KEY", "").strip()
    )
    translation_base_url = (
        os.getenv("TRANSLATION_BASE_URL", "").strip()
        or os.getenv("INKLING_BASE_URL", "https://inkling.velum.sh/v1").strip()
    )
    translation_model = (
        os.getenv("TRANSLATION_MODEL", "").strip()
        or os.getenv("INKLING_MODEL", "inkling-2-mini").strip()
    )
    worker_map = parse_worker_map(os.getenv("WHATSAPP_WORKER_MAP", ""))
    allowed_set: list[str] = list(_csv_tuple("WHATSAPP_ALLOWED_NUMBERS"))
    for _worker_id, mapped_phone in worker_map:
        if mapped_phone not in allowed_set:
            allowed_set.append(mapped_phone)
    return Settings(
        database_path=Path(os.getenv("DATABASE_PATH", "data/demo.sqlite")),
        demo_mode=_flag("DEMO_MODE", True),
        verify_egress=_flag("VERIFY_EGRESS", True),
        # Destino real que el MVP necesita alcanzar (WhatsApp Cloud API). Sin token: solo prueba la red.
        egress_url=os.getenv("EGRESS_CHECK_URL", "https://graph.facebook.com/"),
        egress_timeout_s=float(os.getenv("EGRESS_TIMEOUT_S", "10")),
        voice_enabled=_flag("VOICE_ENABLED", False),
        verify_voice_provider=_flag("VERIFY_VOICE_PROVIDER", False),
        voice_echo_ttl_seconds=_int_env("VOICE_ECHO_TTL_SECONDS", 180, minimum=30),
        voice_tts_reply_enabled=_flag("VOICE_TTS_REPLY_ENABLED", False),
        translation_enabled=_flag("TRANSLATION_ENABLED", False),
        translation_api_key=translation_api_key,
        translation_base_url=translation_base_url,
        translation_model=translation_model,
        channel_mode=channel_mode,
        whatsapp_access_token=os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip(),
        whatsapp_phone_number_id=os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip(),
        whatsapp_app_secret=os.getenv("WHATSAPP_APP_SECRET", "").strip(),
        whatsapp_verify_token=os.getenv("WHATSAPP_VERIFY_TOKEN", "").strip(),
        whatsapp_graph_version=os.getenv("WHATSAPP_GRAPH_VERSION", "v21.0").strip() or "v21.0",
        whatsapp_allowed_numbers=tuple(allowed_set),
        whatsapp_worker_map=worker_map,
        whatsapp_contractor_number=os.getenv("WHATSAPP_CONTRACTOR_NUMBER", "").strip(),
        whatsapp_worker_default_language=os.getenv("WHATSAPP_WORKER_DEFAULT_LANGUAGE", "es").strip() or "es",
        whatsapp_interactive_buttons=_flag("WHATSAPP_INTERACTIVE_BUTTONS", channel_mode == "whatsapp"),
        whatsapp_auto_dispatch=_flag(
            "WHATSAPP_AUTO_DISPATCH",
            channel_mode in {"whatsapp", "twilio_whatsapp"},
        ),
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", "").strip(),
        twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", "").strip(),
        twilio_whatsapp_from=(
            os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886").strip()
            or "whatsapp:+14155238886"
        ),
        twilio_webhook_url=os.getenv("TWILIO_WEBHOOK_URL", "").strip(),
        web_dist=_path_env("WEB_DIST"),
        demo_access_code=_access_code(os.getenv("DEMO_ACCESS_CODE", "")),
        demo_password_contratista=os.getenv("DEMO_PASSWORD_CONTRATISTA", "").strip(),
        demo_password_trabajador=os.getenv("DEMO_PASSWORD_TRABAJADOR", "").strip(),
        demo_password_trabajador2=os.getenv("DEMO_PASSWORD_TRABAJADOR2", "").strip(),
        demo_password_trabajador3=os.getenv("DEMO_PASSWORD_TRABAJADOR3", "").strip(),
        demo_password_trabajador4=os.getenv("DEMO_PASSWORD_TRABAJADOR4", "").strip(),
        demo_password_revisor=os.getenv("DEMO_PASSWORD_REVISOR", "").strip(),
        session_ttl_hours=_int_env("SESSION_TTL_HOURS", 168, minimum=1),
        session_cookie_name=os.getenv("SESSION_COOKIE_NAME", "yunta_session").strip() or "yunta_session",
        session_cookie_secure=_flag("SESSION_COOKIE_SECURE", True),
        login_rate_limit_max_failures=_int_env(
            "LOGIN_RATE_LIMIT_MAX_FAILURES",
            _int_env("LOGIN_RATE_LIMIT_MAX", 5, minimum=1),
            minimum=1,
        ),
        login_rate_limit_window_seconds=_int_env(
            "LOGIN_RATE_LIMIT_WINDOW_SECONDS", 300, minimum=1
        ),
        login_rate_limit_ip_max_failures=_int_env(
            "LOGIN_RATE_LIMIT_IP_MAX_FAILURES", 50, minimum=1
        ),
        trust_proxy_headers=_flag("TRUST_PROXY_HEADERS", False),
        demo_seed_if_empty=_flag("DEMO_SEED_IF_EMPTY", False),
        croma_enabled=_flag("CROMA_ENABLED", False),
        croma_api_key=os.getenv("CROMA_API_KEY", "").strip(),
        croma_base_url=os.getenv("CROMA_BASE_URL", "https://api.croma.run").strip() or "https://api.croma.run",
        optimized_waves_enabled=_flag("OPTIMIZED_WAVES_ENABLED", False),
        what_if_apply_enabled=_flag("WHAT_IF_APPLY_ENABLED", False),
        llm_enabled=_flag("LLM_ENABLED", False),
        llm_provider=(os.getenv("LLM_PROVIDER", "").strip() or "mistral"),
        llm_api_key=(
            os.getenv("MISTRAL_API_KEY", "").strip()
            or os.getenv("LLM_API_KEY", "").strip()
        ),
        llm_base_url=(os.getenv("LLM_BASE_URL", "").strip() or "https://api.mistral.ai/v1"),
        llm_model=(os.getenv("LLM_MODEL", "").strip() or "mistral-small-latest"),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "20")),
        llm_max_retries=_int_env("LLM_MAX_RETRIES", 2, minimum=0),
        llm_max_tokens=_int_env("LLM_MAX_TOKENS", 4096, minimum=128),
        llm_cost_input_per_mtok=_float_env("LLM_COST_INPUT_PER_MTOK", 0.15, minimum=0),
        llm_cost_output_per_mtok=_float_env("LLM_COST_OUTPUT_PER_MTOK", 0.6, minimum=0),
        evaluation_min_sample=_int_env("EVALUATION_MIN_SAMPLE", 5, minimum=1),
        proof_challenge_required=_flag("PROOF_CHALLENGE_REQUIRED", False),
        proof_challenge_secret=os.getenv("PROOF_CHALLENGE_SECRET", "").strip(),
        proof_challenge_ttl_seconds=min(900, _int_env("PROOF_CHALLENGE_TTL_SECONDS", 300, minimum=30)),
        background_jobs_enabled=_flag("BACKGROUND_JOBS_ENABLED", False),
        jobs_poll_seconds=_int_env("JOBS_POLL_SECONDS", 30, minimum=5),
        simulation_artifacts_dir=_path_env("SIMULATION_ARTIFACTS_DIR"),
    )


MIN_ACCESS_CODE_LENGTH = 16


def _access_code(value: str) -> str:
    """Un secreto corto o ausente equivale a no tener acceso: nunca hay un valor por defecto."""
    value = value.strip()
    return value if len(value) >= MIN_ACCESS_CODE_LENGTH else ""
