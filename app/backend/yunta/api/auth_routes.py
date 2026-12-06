"""Login demo con usuarios, contraseña y sesión en cookie (ADR 0006).

No es autenticación de producción: no hay registro, recuperación, MFA ni verificación de
identidad. Los usuarios se siembran en el entorno de demo y el actor sale de la sesión.
"""

from __future__ import annotations

from collections import defaultdict, deque
import sqlite3
import time

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from yunta.api.deps import Session, get_clock, get_db, get_session
from yunta.auth.sessions import create_session, revoke_session
from yunta.auth.users import authenticate
from yunta.config import Settings
from yunta.contracts.clock import Clock
from yunta.contracts.errors import ErrorCode, YuntaError

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


def _settings(request: Request) -> Settings:
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise YuntaError(ErrorCode.INTERNAL_ERROR, "Configuración no disponible")
    return settings


def _user_payload(row: sqlite3.Row) -> dict[str, object]:
    return {
        "username": row["username"],
        "display_name": row["display_name"],
        "role": row["role"],
        "actor_id": row["actor_id"],
    }


class _LoginRateLimiter:
    """Limita intentos fallidos consecutivos de login por IP + usuario (en memoria)."""

    def __init__(self) -> None:
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str, now_ts: float, window_s: int) -> deque[float]:
        bucket = self._failures[key]
        cutoff = now_ts - window_s
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return bucket

    def check(self, key: str, *, max_attempts: int, window_s: int) -> None:
        now_ts = time.monotonic()
        bucket = self._prune(key, now_ts, window_s)
        if len(bucket) >= max_attempts:
            raise YuntaError(
                ErrorCode.RATE_LIMITED,
                "Demasiados intentos de inicio de sesión; espera unos segundos antes de reintentar.",
                {"retry_after_seconds": window_s},
                retryable=True,
            )

    def record_failure(self, key: str, *, window_s: int) -> None:
        now_ts = time.monotonic()
        bucket = self._prune(key, now_ts, window_s)
        bucket.append(now_ts)

    def clear(self, key: str) -> None:
        self._failures.pop(key, None)


def _limiter(request: Request) -> _LoginRateLimiter:
    limiter = getattr(request.app.state, "login_rate_limiter", None)
    if limiter is None:
        limiter = _LoginRateLimiter()
        request.app.state.login_rate_limiter = limiter
    return limiter


@router.post("/login", operation_id="auth_login")
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Valida usuario/contraseña y crea una sesión en la base."""
    settings = _settings(request)
    client_host = request.client.host if request.client else "unknown"
    rate_key = f"{client_host}:{body.username.strip().lower()}"
    limiter = _limiter(request)
    limiter.check(
        rate_key,
        max_attempts=settings.login_rate_limit_max,
        window_s=settings.login_rate_limit_window_seconds,
    )
    user = authenticate(conn, body.username, body.password)
    if user is None:
        limiter.record_failure(rate_key, window_s=settings.login_rate_limit_window_seconds)
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Usuario o contraseña incorrectos")
    limiter.clear(rate_key)
    token, expires_at = create_session(
        conn,
        clock,
        user=user,
        ttl_hours=settings.session_ttl_hours,
    )
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    return {
        "authenticated": True,
        "user": _user_payload(user),
        "expires_at": expires_at,
    }


@router.post("/logout", operation_id="auth_logout")
def logout(
    request: Request,
    response: Response,
    conn: sqlite3.Connection = Depends(get_db),
    clock: Clock = Depends(get_clock),
):
    """Revoca la sesión actual si existe y borra la cookie."""
    settings = _settings(request)
    token = request.cookies.get(settings.session_cookie_name)
    if token:
        revoke_session(conn, token, clock)
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    return {"authenticated": False}


@router.get("/me", operation_id="auth_me")
def me(session: Session = Depends(get_session)):
    """Devuelve el contexto de la sesión actual sin secretos."""
    return {
        "authenticated": True,
        "user_id": session.user_id,
        "username": session.username,
        "display_name": session.display_name,
        "tenant_id": session.tenant_id,
        "actor_type": session.actor_type,
        "actor_id": session.actor_id,
        "role": session.role,
    }
