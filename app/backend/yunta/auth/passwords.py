"""Hash de contraseñas con la biblioteca estándar (ADR 0006).

No se guarda la contraseña en claro. `scrypt` es memory-hard y no requiere dependencias
externas; el formato almacenado incluye parámetros y sal para poder verificar sin estado
adicional.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

PREFIX = "scrypt"
SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SALT_BYTES = 16
MAX_PASSWORD_LENGTH = 256


class PasswordError(ValueError):
    """Contraseña inválida o hash con formato desconocido."""


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _validate_password(password: str) -> bytes:
    if not isinstance(password, str) or not password:
        raise PasswordError("La contraseña no puede estar vacía")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise PasswordError("La contraseña supera el largo permitido")
    return password.encode("utf-8")


def hash_password(password: str) -> str:
    """Genera un hash `scrypt$N$r$p$sal$hash` con sal aleatoria."""
    raw = _validate_password(password)
    salt = secrets.token_bytes(SALT_BYTES)
    digest = hashlib.scrypt(
        raw,
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
        maxmem=64 * 1024 * 1024,
    )
    return f"{PREFIX}${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    """Verifica una contraseña sin filtrar si el usuario existe o el hash es válido."""
    try:
        prefix, n_raw, r_raw, p_raw, salt_raw, digest_raw = encoded.split("$")
        if prefix != PREFIX:
            return False
        n, r, p = int(n_raw), int(r_raw), int(p_raw)
        if n < 2**14 or r < 8 or p < 1:
            return False
        salt = _b64decode(salt_raw)
        expected = _b64decode(digest_raw)
        raw = _validate_password(password)
        actual = hashlib.scrypt(
            raw,
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
            maxmem=64 * 1024 * 1024,
        )
        return hmac.compare_digest(actual, expected)
    except (PasswordError, ValueError, TypeError):
        return False
