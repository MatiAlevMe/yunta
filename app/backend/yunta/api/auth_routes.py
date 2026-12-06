"""Login demo con usuarios, contraseña y sesión en cookie (ADR 0006).

No es autenticación de producción: no hay registro, recuperación, MFA ni verificación de
identidad. Los usuarios se siembran en el entorno de demo y el actor sale de la sesión.
"""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from yunta.api.deps import Session, get_clock, get_db, get_session
from yunta.auth.rate_limit import UNKNOWN_CLIENT, LoginRateLimiter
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


def _login_limiter(request: Request) -> LoginRateLimiter | None:
    return getattr(request.app.state, "login_limiter", None)


def _client_ip(request: Request, settings: Settings) -> str:
    """IP para el límite de intentos. X-Forwarded-For solo se usa si se confía en el proxy."""
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        candidate = forwarded.split(",", 1)[0].strip()
        if candidate:
            return candidate
    return request.client.host if request.client else UNKNOWN_CLIENT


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
    now = clock.now()
    limiter = _login_limiter(request)
    client_ip = _client_ip(request, settings)
    retry_after = (
        limiter.blocked_for(client_ip, body.username, now) if limiter is not None else None
    )
    if retry_after is not None:
        raise YuntaError(
            ErrorCode.RATE_LIMITED,
            "Demasiados intentos fallidos. Espera antes de reintentar.",
            {"retry_after_seconds": retry_after},
            retryable=True,
            retry_after_seconds=retry_after,
        )
    user = authenticate(conn, body.username, body.password)
    if user is None:
        if limiter is not None:
            limiter.register_failure(client_ip, body.username, now)
        raise YuntaError(ErrorCode.UNAUTHORIZED, "Usuario o contraseña incorrectos")
    if limiter is not None:
        limiter.register_success(client_ip, body.username)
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
