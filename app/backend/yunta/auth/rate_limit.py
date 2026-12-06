"""Limitador de intentos de login de la demo (B-127).

El objetivo es frenar fuerza bruta contra las credenciales demo sin convertirlo en una garantía
productiva. El estado vive en memoria del proceso: se reinicia con el servicio y no se comparte
entre réplicas. Es una mitigación acotada y declarada, no un control distribuido.

Se cuentan solo los intentos fallidos. Un login válido limpia el contador de esa identidad; los
fallos de otras identidades desde la misma IP se conservan hasta que expira la ventana.
"""

from __future__ import annotations

import math
import threading
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

UNKNOWN_CLIENT = "unknown"
_MAX_TRACKED_BUCKETS = 5_000
_MAX_FAILURES_PER_BUCKET = 1_000


@dataclass
class _Bucket:
    failures: deque[datetime] = field(default_factory=deque)

    def prune(self, cutoff: datetime) -> None:
        while self.failures and self.failures[0] <= cutoff:
            self.failures.popleft()

    def record(self, now: datetime, cutoff: datetime) -> None:
        self.prune(cutoff)
        self.failures.append(now)
        while len(self.failures) > _MAX_FAILURES_PER_BUCKET:
            self.failures.popleft()


class LoginRateLimiter:
    """Ventana deslizante en memoria para intentos fallidos de login."""

    def __init__(
        self,
        *,
        max_failures: int,
        window_seconds: int,
        ip_max_failures: int = 0,
    ) -> None:
        self.max_failures = max(1, int(max_failures))
        self.window = timedelta(seconds=max(1, int(window_seconds)))
        self.ip_max_failures = max(0, int(ip_max_failures))
        self._identity: dict[tuple[str, str], _Bucket] = {}
        self._by_ip: dict[str, _Bucket] = {}
        self._lock = threading.Lock()

    def blocked_for(self, client_ip: str, username: str, now: datetime) -> int | None:
        """Devuelve los segundos de bloqueo restantes o ``None`` si el intento puede seguir."""
        cutoff = now - self.window
        key = self._identity_key(client_ip, username)
        with self._lock:
            retry = self._retry_seconds(
                self._identity.get(key), now, cutoff, self.window, self.max_failures
            )
            if retry is not None:
                return retry
            if self.ip_max_failures:
                retry = self._retry_seconds(
                    self._by_ip.get(client_ip), now, cutoff, self.window, self.ip_max_failures
                )
            return retry

    def register_failure(self, client_ip: str, username: str, now: datetime) -> None:
        cutoff = now - self.window
        key = self._identity_key(client_ip, username)
        with self._lock:
            self._identity.setdefault(key, _Bucket()).record(now, cutoff)
            if self.ip_max_failures:
                self._by_ip.setdefault(client_ip, _Bucket()).record(now, cutoff)
            if len(self._identity) > _MAX_TRACKED_BUCKETS:
                self._prune_store(self._identity, cutoff)
            if len(self._by_ip) > _MAX_TRACKED_BUCKETS:
                self._prune_store(self._by_ip, cutoff)

    def register_success(self, client_ip: str, username: str) -> None:
        """Un login válido libera el contador de esa identidad, no el de la IP."""
        key = self._identity_key(client_ip, username)
        with self._lock:
            self._identity.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._identity.clear()
            self._by_ip.clear()

    @staticmethod
    def _identity_key(client_ip: str, username: str) -> tuple[str, str]:
        return (client_ip or UNKNOWN_CLIENT, username.strip().lower())

    @staticmethod
    def _retry_seconds(
        bucket: _Bucket | None,
        now: datetime,
        cutoff: datetime,
        window: timedelta,
        limit: int,
    ) -> int | None:
        if bucket is None:
            return None
        bucket.prune(cutoff)
        if len(bucket.failures) < limit:
            return None
        remaining = (bucket.failures[0] + window - now).total_seconds()
        return max(1, math.ceil(remaining))

    @staticmethod
    def _prune_store(store: dict, cutoff: datetime) -> None:
        empty = [key for key, bucket in store.items() if not bucket.failures]
        for key in empty:
            store.pop(key, None)
        if len(store) <= _MAX_TRACKED_BUCKETS:
            return
        for key, bucket in list(store.items()):
            bucket.prune(cutoff)
            if not bucket.failures:
                store.pop(key, None)
