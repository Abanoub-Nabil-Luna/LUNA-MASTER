# -*- coding: utf-8 -*-
"""Explicit, bounded health checks for VEIO application connections.

No worker, timer, socket, or network request is started at import time. A probe
runs only when the caller explicitly invokes check() or check_many() and must be
supplied by the existing integration client. Credentials are never copied into
health records or audit events.
"""
from __future__ import annotations

import math
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Iterable, Mapping

from modules.foundation.secrets import scrub_text

MAX_HEALTH_RECORDS = 1000
MAX_BATCH_CHECKS = 50
MAX_ERROR_CHARS = 180
MAX_PROVIDER_CHARS = 48
MAX_ACCOUNT_CHARS = 200


class HealthError(RuntimeError):
    """Safe health-monitor error."""


class HealthStatus(str, Enum):
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    DISCONNECTED = "disconnected"
    RATE_LIMITED = "rate_limited"
    CIRCUIT_OPEN = "circuit_open"
    CHECK_ERROR = "check_error"


class ProbeStatus(str, Enum):
    OK = "ok"
    SLOW = "slow"
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"
    MISCONFIGURED = "misconfigured"
    ERROR = "error"


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass(frozen=True, slots=True)
class HealthPolicy:
    """Resource and failure bounds for explicit health probes."""

    timeout_seconds: float = 12.0
    degraded_latency_ms: float = 2500.0
    unhealthy_latency_ms: float = 10000.0
    failure_threshold: int = 3
    circuit_cooldown_seconds: float = 60.0
    max_provider_checks_per_minute: int = 30
    max_records: int = 500

    def __post_init__(self) -> None:
        numeric = (
            self.timeout_seconds,
            self.degraded_latency_ms,
            self.unhealthy_latency_ms,
            self.circuit_cooldown_seconds,
        )
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in numeric):
            raise HealthError("health policy contains a non-finite numeric value")
        if not 0.1 <= self.timeout_seconds <= 60:
            raise HealthError("timeout_seconds must be within [0.1, 60]")
        if not 10 <= self.degraded_latency_ms <= 120000:
            raise HealthError("degraded_latency_ms is outside its supported range")
        if not self.degraded_latency_ms < self.unhealthy_latency_ms <= 300000:
            raise HealthError("unhealthy_latency_ms must exceed degraded latency")
        if type(self.failure_threshold) is not int or not 1 <= self.failure_threshold <= 20:
            raise HealthError("failure_threshold must be an integer within [1, 20]")
        if not 1 <= self.circuit_cooldown_seconds <= 3600:
            raise HealthError("circuit cooldown must be within [1, 3600]")
        if type(self.max_provider_checks_per_minute) is not int or not 1 <= self.max_provider_checks_per_minute <= 600:
            raise HealthError("provider check rate must be within [1, 600]")
        if type(self.max_records) is not int or not 1 <= self.max_records <= MAX_HEALTH_RECORDS:
            raise HealthError(f"max_records must be within [1, {MAX_HEALTH_RECORDS}]")


@dataclass(frozen=True, slots=True)
class ProbeResult:
    """Sanitized result returned by a provider-specific probe callback."""

    status: ProbeStatus
    message: str = ""
    retry_after_seconds: float = 0.0
    tool_count: int | None = None
    server_version: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.status, ProbeStatus):
            raise HealthError("probe status must be a ProbeStatus")
        if type(self.message) is not str or len(self.message) > 2000:
            raise HealthError("probe message must be a string of at most 2000 characters")
        if type(self.server_version) is not str or len(self.server_version) > 100:
            raise HealthError("server_version must be a string of at most 100 characters")
        if type(self.retry_after_seconds) not in (int, float):
            raise HealthError("retry_after_seconds must be numeric")
        if not math.isfinite(self.retry_after_seconds) or not 0 <= self.retry_after_seconds <= 86400:
            raise HealthError("retry_after_seconds is outside its supported range")
        if self.tool_count is not None and (
            type(self.tool_count) is not int or not 0 <= self.tool_count <= 100000
        ):
            raise HealthError("tool_count must be an integer within [0, 100000]")


@dataclass(frozen=True, slots=True)
class HealthSnapshot:
    """Immutable connection health view safe for UI consumption."""

    provider: str
    account: str
    status: HealthStatus
    checked_at: str
    latency_ms: float | None
    consecutive_failures: int
    total_checks: int
    total_successes: int
    last_error: str
    retry_after_seconds: float
    circuit_state: CircuitState
    tool_count: int | None = None
    server_version: str = ""

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "account": self.account,
            "status": self.status.value,
            "checked_at": self.checked_at,
            "latency_ms": self.latency_ms,
            "consecutive_failures": self.consecutive_failures,
            "total_checks": self.total_checks,
            "total_successes": self.total_successes,
            "last_error": self.last_error,
            "retry_after_seconds": self.retry_after_seconds,
            "circuit_state": self.circuit_state.value,
            "tool_count": self.tool_count,
            "server_version": self.server_version,
        }


@dataclass(slots=True)
class _MutableHealth:
    provider: str
    account: str
    status: HealthStatus = HealthStatus.UNKNOWN
    checked_at: str = ""
    latency_ms: float | None = None
    consecutive_failures: int = 0
    total_checks: int = 0
    total_successes: int = 0
    last_error: str = ""
    retry_after_seconds: float = 0.0
    tool_count: int | None = None
    server_version: str = ""

    def snapshot(self, circuit: CircuitState) -> HealthSnapshot:
        return HealthSnapshot(
            provider=self.provider,
            account=self.account,
            status=self.status,
            checked_at=self.checked_at,
            latency_ms=self.latency_ms,
            consecutive_failures=self.consecutive_failures,
            total_checks=self.total_checks,
            total_successes=self.total_successes,
            last_error=self.last_error,
            retry_after_seconds=self.retry_after_seconds,
            circuit_state=circuit,
            tool_count=self.tool_count,
            server_version=self.server_version,
        )


class CircuitBreaker:
    """Thread-safe circuit breaker with a single half-open probe reservation."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        cooldown_seconds: float = 60.0,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        if type(failure_threshold) is not int or not 1 <= failure_threshold <= 20:
            raise HealthError("invalid circuit failure threshold")
        if type(cooldown_seconds) not in (int, float) or not math.isfinite(cooldown_seconds):
            raise HealthError("invalid circuit cooldown")
        if not 1 <= cooldown_seconds <= 3600:
            raise HealthError("circuit cooldown must be within [1, 3600]")
        if not callable(monotonic):
            raise HealthError("monotonic clock must be callable")
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = float(cooldown_seconds)
        self._monotonic = monotonic
        self._lock = threading.RLock()
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._opened_at = 0.0
        self._half_open_reserved = False
        self._last_reason = ""

    def state(self) -> CircuitState:
        with self._lock:
            self._refresh_locked()
            return self._state

    def _refresh_locked(self) -> None:
        if self._state is CircuitState.OPEN:
            if self._monotonic() - self._opened_at >= self.cooldown_seconds:
                self._state = CircuitState.HALF_OPEN
                self._half_open_reserved = False

    def allow_probe(self) -> bool:
        """Reserve the only half-open attempt after the cooldown has elapsed."""
        with self._lock:
            self._refresh_locked()
            if self._state is CircuitState.OPEN:
                return False
            if self._state is CircuitState.HALF_OPEN:
                if self._half_open_reserved:
                    return False
                self._half_open_reserved = True
                return True
            return True

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._state = CircuitState.CLOSED
            self._opened_at = 0.0
            self._half_open_reserved = False
            self._last_reason = ""

    def record_failure(self, reason: str = "") -> None:
        with self._lock:
            self._failures += 1
            self._last_reason = scrub_text(str(reason), max_chars=MAX_ERROR_CHARS)
            if self._state is CircuitState.HALF_OPEN or self._failures >= self.failure_threshold:
                self._state = CircuitState.OPEN
                self._opened_at = self._monotonic()
                self._half_open_reserved = False

    def reset(self) -> None:
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failures = 0
            self._opened_at = 0.0
            self._half_open_reserved = False
            self._last_reason = ""

    def snapshot(self) -> dict:
        with self._lock:
            self._refresh_locked()
            remaining = 0.0
            if self._state is CircuitState.OPEN:
                remaining = max(0.0, self.cooldown_seconds - (self._monotonic() - self._opened_at))
            return {
                "state": self._state.value,
                "consecutive_failures": self._failures,
                "cooldown_remaining": remaining,
                "last_reason": self._last_reason,
            }


class SlidingWindowLimiter:
    """Small fixed-window limiter; the caller supplies monotonic time in tests."""

    def __init__(
        self,
        limit: int,
        window_seconds: float = 60.0,
        *,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        if type(limit) is not int or not 1 <= limit <= 600:
            raise HealthError("rate limit must be within [1, 600]")
        if type(window_seconds) not in (int, float) or not math.isfinite(window_seconds):
            raise HealthError("window_seconds must be finite")
        if not 1 <= window_seconds <= 3600:
            raise HealthError("window_seconds must be within [1, 3600]")
        if not callable(monotonic):
            raise HealthError("monotonic clock must be callable")
        self.limit = limit
        self.window_seconds = float(window_seconds)
        self._monotonic = monotonic
        self._lock = threading.Lock()
        self._timestamps: list[float] = []

    def acquire(self, now: float | None = None) -> bool:
        moment = self._monotonic() if now is None else float(now)
        if not math.isfinite(moment):
            raise HealthError("limiter clock must be finite")
        with self._lock:
            cutoff = moment - self.window_seconds
            self._timestamps = [stamp for stamp in self._timestamps if stamp > cutoff]
            if len(self._timestamps) >= self.limit:
                return False
            self._timestamps.append(moment)
            return True

    def reset(self) -> None:
        with self._lock:
            self._timestamps.clear()

    def count(self) -> int:
        with self._lock:
            return len(self._timestamps)


class ConnectionHealthMonitor:
    """Explicit health checks for already registered connection metadata.

    The probe callback uses VEIO's existing provider client and returns a
    ProbeResult, a compatible mapping, or a boolean. It must not return a raw
    token. The monitor never constructs clients, opens sockets, or schedules
    work by itself.
    """

    def __init__(
        self,
        connection_manager,
        *,
        policy: HealthPolicy | None = None,
        audit: Callable[[str, dict], None] | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] | None = None,
    ):
        if connection_manager is None:
            raise HealthError("ConnectionManager is required")
        if not callable(monotonic):
            raise HealthError("monotonic clock must be callable")
        if audit is not None and not callable(audit):
            raise HealthError("audit must be callable")
        self.connection_manager = connection_manager
        self.policy = policy or HealthPolicy()
        self._audit = audit
        self._monotonic = monotonic
        self._wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        self._lock = threading.RLock()
        self._records: dict[tuple[str, str], _MutableHealth] = {}
        self._breakers: dict[tuple[str, str], CircuitBreaker] = {}
        self._limiters: dict[str, SlidingWindowLimiter] = {}
        self._account_locks: dict[tuple[str, str], tuple[threading.Lock, int]] = {}

    @staticmethod
    def _identity(provider: object, account: object) -> tuple[str, str]:
        if type(provider) is not str or not provider.strip():
            raise HealthError("provider is required")
        if type(account) is not str or not account.strip():
            raise HealthError("account is required")
        vendor = provider.strip().lower()
        identity = account.strip().lower()
        if len(vendor) > MAX_PROVIDER_CHARS or any(ord(ch) < 33 for ch in vendor):
            raise HealthError("provider identifier is invalid")
        if len(identity) > MAX_ACCOUNT_CHARS or any(ord(ch) < 32 for ch in identity):
            raise HealthError("account identifier is invalid")
        return vendor, identity

    @staticmethod
    def _now_iso(clock: Callable[[], datetime]) -> str:
        value = clock()
        if not isinstance(value, datetime):
            raise HealthError("wall clock must return datetime")
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat(timespec="seconds")

    def _get_breaker(self, key: tuple[str, str]) -> CircuitBreaker:
        with self._lock:
            breaker = self._breakers.get(key)
            if breaker is None:
                if len(self._breakers) >= self.policy.max_records:
                    removable = [
                        identity for identity in self._breakers
                        if identity not in self._records
                        and identity not in self._account_locks
                    ]
                    for identity in removable[: max(1, len(removable) // 2)]:
                        self._breakers.pop(identity, None)
                    if len(self._breakers) >= self.policy.max_records:
                        raise HealthError("health circuit-breaker capacity reached")
                breaker = CircuitBreaker(
                    failure_threshold=self.policy.failure_threshold,
                    cooldown_seconds=self.policy.circuit_cooldown_seconds,
                    monotonic=self._monotonic,
                )
                self._breakers[key] = breaker
            return breaker

    def _get_limiter(self, provider: str) -> SlidingWindowLimiter:
        with self._lock:
            limiter = self._limiters.get(provider)
            if limiter is None:
                limiter = SlidingWindowLimiter(
                    self.policy.max_provider_checks_per_minute,
                    60.0,
                    monotonic=self._monotonic,
                )
                self._limiters[provider] = limiter
            return limiter

    @contextmanager
    def _serialized(self, key: tuple[str, str]):
        with self._lock:
            entry = self._account_locks.get(key)
            if entry is None:
                if len(self._account_locks) >= self.policy.max_records * 2:
                    raise HealthError("health concurrent-account capacity reached")
                lock = threading.Lock()
                users = 0
            else:
                lock, users = entry
            self._account_locks[key] = (lock, users + 1)
        lock.acquire()
        try:
            yield
        finally:
            lock.release()
            with self._lock:
                current = self._account_locks.get(key)
                if current is not None and current[0] is lock:
                    remaining = current[1] - 1
                    if remaining <= 0:
                        self._account_locks.pop(key, None)
                    else:
                        self._account_locks[key] = (lock, remaining)

    def _record_for(self, key: tuple[str, str]) -> _MutableHealth:
        with self._lock:
            record = self._records.get(key)
            if record is None:
                if len(self._records) >= self.policy.max_records:
                    terminal = [
                        identity for identity, row in self._records.items()
                        if row.status in (HealthStatus.DISCONNECTED, HealthStatus.UNKNOWN)
                        and identity not in self._account_locks
                    ]
                    for identity in terminal[: max(1, len(terminal) // 2)]:
                        self._records.pop(identity, None)
                        self._breakers.pop(identity, None)
                    if len(self._records) >= self.policy.max_records:
                        raise HealthError("health record capacity reached")
                record = _MutableHealth(provider=key[0], account=key[1])
                self._records[key] = record
            return record

    @staticmethod
    def _coerce_probe_result(value: object) -> ProbeResult:
        if isinstance(value, ProbeResult):
            return value
        if type(value) is bool:
            return ProbeResult(
                status=ProbeStatus.OK if value else ProbeStatus.UNAVAILABLE,
                message="" if value else "Provider probe returned false.",
            )
        if isinstance(value, Mapping):
            try:
                status = ProbeStatus(str(value.get("status", "error")))
                return ProbeResult(
                    status=status,
                    message=str(value.get("message", ""))[:2000],
                    retry_after_seconds=value.get("retry_after_seconds", 0.0),
                    tool_count=value.get("tool_count"),
                    server_version=str(value.get("server_version", ""))[:100],
                )
            except (ValueError, TypeError, HealthError):
                raise HealthError("provider probe returned an invalid result") from None
        raise HealthError("provider probe must return ProbeResult, mapping, or bool")

    def _status_from_probe(self, result: ProbeResult, latency_ms: float) -> HealthStatus:
        if result.status is ProbeStatus.OK:
            if latency_ms >= self.policy.unhealthy_latency_ms:
                return HealthStatus.UNHEALTHY
            if latency_ms >= self.policy.degraded_latency_ms:
                return HealthStatus.DEGRADED
            return HealthStatus.HEALTHY
        if result.status is ProbeStatus.SLOW:
            return HealthStatus.DEGRADED
        if result.status is ProbeStatus.RATE_LIMITED:
            return HealthStatus.RATE_LIMITED
        if result.status in (ProbeStatus.UNAUTHORIZED, ProbeStatus.FORBIDDEN, ProbeStatus.MISCONFIGURED):
            return HealthStatus.UNHEALTHY
        if result.status in (ProbeStatus.TIMEOUT, ProbeStatus.UNAVAILABLE):
            return HealthStatus.DEGRADED
        return HealthStatus.CHECK_ERROR

    @staticmethod
    def _safe_probe_message(result: ProbeResult) -> str:
        if result.status is ProbeStatus.OK:
            return ""
        safe = scrub_text(result.message or result.status.value, max_chars=MAX_ERROR_CHARS)
        return safe or result.status.value

    def _emit_audit(self, action: str, key: tuple[str, str], status: HealthStatus) -> None:
        if self._audit is None:
            return
        try:
            self._audit(action, {
                "provider": key[0],
                "status": status.value,
            })
        except Exception:
            pass

    def check(
        self,
        provider: str,
        account: str,
        probe: Callable[[dict, float], object],
        *,
        force: bool = False,
    ) -> HealthSnapshot:
        """Probe one connected account on explicit caller request."""
        if not callable(probe):
            raise HealthError("probe callback is required")
        if type(force) is not bool:
            raise HealthError("force must be a boolean")
        key = self._identity(provider, account)
        with self._serialized(key):
            connection = self.connection_manager.get(*key)
            record = self._record_for(key)
            if connection is None:
                record.status = HealthStatus.DISCONNECTED
                record.last_error = "No active connection metadata is available."
                record.checked_at = self._now_iso(self._wall_clock)
                breaker = self._get_breaker(key)
                return record.snapshot(breaker.state())

            breaker = self._get_breaker(key)
            if not force and not self._get_limiter(key[0]).acquire():
                record.status = HealthStatus.RATE_LIMITED
                record.last_error = "Local health-check rate limit reached."
                record.retry_after_seconds = 60.0
                record.checked_at = self._now_iso(self._wall_clock)
                self._emit_audit("connection_health_rate_limited", key, record.status)
                return record.snapshot(breaker.state())

            if not force and not breaker.allow_probe():
                record.status = HealthStatus.CIRCUIT_OPEN
                record.last_error = "Provider circuit breaker is open."
                record.retry_after_seconds = float(breaker.snapshot()["cooldown_remaining"])
                record.checked_at = self._now_iso(self._wall_clock)
                return record.snapshot(breaker.state())

            if force and breaker.state() is CircuitState.OPEN and not breaker.allow_probe():
                record.status = HealthStatus.CIRCUIT_OPEN
                record.last_error = "Provider circuit breaker is open."
                record.retry_after_seconds = float(breaker.snapshot()["cooldown_remaining"])
                record.checked_at = self._now_iso(self._wall_clock)
                return record.snapshot(breaker.state())

            started = self._monotonic()
            try:
                value = probe(dict(connection), self.policy.timeout_seconds)
                result = self._coerce_probe_result(value)
            except Exception as exc:
                result = ProbeResult(
                    status=ProbeStatus.ERROR,
                    message=scrub_text(f"{type(exc).__name__}: {exc}", max_chars=MAX_ERROR_CHARS),
                )
            elapsed = max(0.0, (self._monotonic() - started) * 1000.0)
            if not math.isfinite(elapsed):
                elapsed = self.policy.unhealthy_latency_ms
            status = self._status_from_probe(result, elapsed)
            record.total_checks += 1
            record.checked_at = self._now_iso(self._wall_clock)
            record.latency_ms = round(elapsed, 2)
            record.status = status
            record.last_error = self._safe_probe_message(result)
            record.retry_after_seconds = float(result.retry_after_seconds)
            record.tool_count = result.tool_count
            record.server_version = result.server_version

            if result.status in (ProbeStatus.OK, ProbeStatus.SLOW):
                record.total_successes += 1
                record.consecutive_failures = 0
                breaker.record_success()
            else:
                record.consecutive_failures += 1
                breaker.record_failure(record.last_error or status.value)
            if result.status is ProbeStatus.RATE_LIMITED and record.retry_after_seconds <= 0:
                record.retry_after_seconds = 60.0
            self._emit_audit("connection_health_checked", key, status)
            return record.snapshot(breaker.state())

    def check_many(
        self,
        accounts: Iterable[tuple[str, str]],
        probe_factory: Callable[[str, str], Callable[[dict, float], object]],
    ) -> list[HealthSnapshot]:
        """Run a bounded series of explicit probes in deterministic input order."""
        if not callable(probe_factory):
            raise HealthError("probe_factory must be callable")
        selected: list[tuple[str, str]] = []
        for item in accounts:
            if len(selected) >= MAX_BATCH_CHECKS:
                raise HealthError(f"health batch exceeds {MAX_BATCH_CHECKS} accounts")
            selected.append(item)
        results: list[HealthSnapshot] = []
        seen: set[tuple[str, str]] = set()
        for item in selected:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise HealthError("each batch item must be a (provider, account) pair")
            key = self._identity(item[0], item[1])
            if key in seen:
                continue
            seen.add(key)
            callback = probe_factory(*key)
            results.append(self.check(*key, callback))
        return results

    def get(self, provider: str, account: str) -> HealthSnapshot | None:
        key = self._identity(provider, account)
        with self._lock:
            record = self._records.get(key)
            if record is None:
                return None
        return record.snapshot(self._get_breaker(key).state())

    def list(self, provider: str = "") -> list[HealthSnapshot]:
        selected = provider.strip().lower() if provider else ""
        if selected and (len(selected) > MAX_PROVIDER_CHARS or any(ord(ch) < 33 for ch in selected)):
            raise HealthError("provider identifier is invalid")
        with self._lock:
            keys = sorted(key for key in self._records if not selected or key[0] == selected)
            rows = [(key, self._records[key]) for key in keys]
        return [record.snapshot(self._get_breaker(key).state()) for key, record in rows]

    def reset(self, provider: str, account: str) -> bool:
        key = self._identity(provider, account)
        # Keep the per-account mutex in the registry for the monitor lifetime.
        # Removing it while another caller is waiting could create two locks
        # for the same account and permit overlapping probes.
        with self._serialized(key):
            with self._lock:
                existed = key in self._records or key in self._breakers
                self._records.pop(key, None)
                breaker = self._breakers.get(key)
            if breaker is not None:
                breaker.reset()
            return existed

    def circuit(self, provider: str, account: str) -> dict:
        key = self._identity(provider, account)
        return self._get_breaker(key).snapshot()


__all__ = [
    "CircuitBreaker",
    "CircuitState",
    "ConnectionHealthMonitor",
    "HealthError",
    "HealthPolicy",
    "HealthSnapshot",
    "HealthStatus",
    "ProbeResult",
    "ProbeStatus",
    "SlidingWindowLimiter",
]
