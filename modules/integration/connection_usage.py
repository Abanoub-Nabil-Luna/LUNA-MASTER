# -*- coding: utf-8 -*-
"""Per-connection usage budgets and reservation leases for VEIO integrations.

The ledger is in-memory and bounded. It does not persist account identifiers,
credentials, payloads, or provider responses. Callers reserve capacity before
dispatching a network operation, then commit or release the returned lease.
No timer, background worker, or network call is started by this module.
"""
from __future__ import annotations

import hashlib
import math
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Callable, Iterable


MAX_USAGE_KEYS = 5000
MAX_USAGE_ACTIONS = 200
MAX_ACTION_NAME = 100
MAX_PROVIDER_NAME = 48
MAX_ACCOUNT_NAME = 200
MAX_DAILY_LIMIT = 1_000_000
MAX_MINUTE_LIMIT = 100_000
MAX_BURST_CAPACITY = 100_000


class UsageError(ValueError):
    """Invalid usage budget or reservation."""


class UsageDenial(str, Enum):
    NONE = "none"
    DAILY_LIMIT = "daily_limit"
    MINUTE_LIMIT = "minute_limit"
    BURST_LIMIT = "burst_limit"
    CAPACITY = "capacity"
    DISABLED = "disabled"


class LeaseState(str, Enum):
    RESERVED = "reserved"
    COMMITTED = "committed"
    RELEASED = "released"


@dataclass(frozen=True, slots=True)
class UsagePolicy:
    daily_call_limit: int = 1000
    minute_call_limit: int = 60
    burst_capacity: int = 10
    refill_per_second: float = 1.0
    max_pending_reservations: int = 100
    enabled: bool = True

    def __post_init__(self) -> None:
        if type(self.daily_call_limit) is not int or not 1 <= self.daily_call_limit <= MAX_DAILY_LIMIT:
            raise UsageError("daily_call_limit must be within its supported range")
        if type(self.minute_call_limit) is not int or not 1 <= self.minute_call_limit <= MAX_MINUTE_LIMIT:
            raise UsageError("minute_call_limit must be within its supported range")
        if type(self.burst_capacity) is not int or not 1 <= self.burst_capacity <= MAX_BURST_CAPACITY:
            raise UsageError("burst_capacity must be within its supported range")
        if (
            type(self.refill_per_second) not in (int, float)
            or isinstance(self.refill_per_second, bool)
            or not math.isfinite(self.refill_per_second)
            or not 0 < self.refill_per_second <= MAX_BURST_CAPACITY
        ):
            raise UsageError("refill_per_second must be finite and positive")
        if type(self.max_pending_reservations) is not int or not 1 <= self.max_pending_reservations <= 10_000:
            raise UsageError("max_pending_reservations is outside its supported range")
        if type(self.enabled) is not bool:
            raise UsageError("enabled must be boolean")


@dataclass(frozen=True, slots=True)
class UsageLease:
    lease_id: str
    provider: str
    action: str
    account_fingerprint: str
    units: int
    reserved_at: float


@dataclass(frozen=True, slots=True)
class UsageDecision:
    allowed: bool
    denial: UsageDenial
    lease: UsageLease | None
    daily_remaining: int
    minute_remaining: int
    burst_remaining: float
    pending_reservations: int
    reason: str

    def to_dict(self) -> dict:
        return {
            "allowed": self.allowed,
            "denial": self.denial.value,
            "lease_id": self.lease.lease_id if self.lease else "",
            "provider": self.lease.provider if self.lease else "",
            "action": self.lease.action if self.lease else "",
            "account_fingerprint": self.lease.account_fingerprint if self.lease else "",
            "units": self.lease.units if self.lease else 0,
            "daily_remaining": self.daily_remaining,
            "minute_remaining": self.minute_remaining,
            "burst_remaining": self.burst_remaining,
            "pending_reservations": self.pending_reservations,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class UsageSnapshot:
    provider: str
    action: str
    account_fingerprint: str
    day: str
    calls_reserved: int
    calls_committed: int
    calls_succeeded: int
    calls_failed: int
    calls_denied: int
    units_committed: int
    pending_reservations: int
    daily_remaining: int
    minute_remaining: int
    burst_remaining: float

    def to_dict(self) -> dict:
        return {
            "provider": self.provider,
            "action": self.action,
            "account_fingerprint": self.account_fingerprint,
            "day": self.day,
            "calls_reserved": self.calls_reserved,
            "calls_committed": self.calls_committed,
            "calls_succeeded": self.calls_succeeded,
            "calls_failed": self.calls_failed,
            "calls_denied": self.calls_denied,
            "units_committed": self.units_committed,
            "pending_reservations": self.pending_reservations,
            "daily_remaining": self.daily_remaining,
            "minute_remaining": self.minute_remaining,
            "burst_remaining": self.burst_remaining,
        }


@dataclass(slots=True)
class _Bucket:
    provider: str
    account_fingerprint: str
    action: str
    day: date
    tokens: float
    last_refill: float
    minute_stamps: list[float] = field(default_factory=list)
    calls_reserved: int = 0
    calls_committed: int = 0
    calls_succeeded: int = 0
    calls_failed: int = 0
    calls_denied: int = 0
    units_committed: int = 0
    pending: dict[str, UsageLease] = field(default_factory=dict)
    last_seen: float = 0.0


class ConnectionUsageLedger:
    """Thread-safe usage ledger with daily, minute and token-bucket limits."""

    def __init__(
        self,
        policy: UsagePolicy | None = None,
        *,
        monotonic: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] | None = None,
    ):
        if not callable(monotonic):
            raise UsageError("monotonic clock must be callable")
        if wall_clock is not None and not callable(wall_clock):
            raise UsageError("wall_clock must be callable")
        self.policy = policy or UsagePolicy()
        self._monotonic = monotonic
        self._wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        self._lock = threading.RLock()
        self._buckets: dict[tuple[str, str, str], _Bucket] = {}
        self._leases: dict[str, tuple[str, str, str]] = {}

    @staticmethod
    def _identity(provider: object, account: object, action: object) -> tuple[str, str, str]:
        if type(provider) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", provider.strip().lower()):
            raise UsageError("provider identifier is invalid")
        if type(account) is not str or not account.strip() or len(account) > MAX_ACCOUNT_NAME:
            raise UsageError("account identifier is invalid")
        if type(action) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,99}", action.strip().lower()):
            raise UsageError("action identifier is invalid")
        provider_key = provider.strip().lower()
        action_key = action.strip().lower()
        account_key = hashlib.sha256(
            (provider_key + "\n" + account.strip().lower()).encode("utf-8")
        ).hexdigest()[:24]
        return provider_key, account_key, action_key

    def _now(self) -> tuple[float, datetime]:
        monotonic = self._monotonic()
        wall = self._wall_clock()
        if not isinstance(monotonic, (int, float)) or not math.isfinite(monotonic):
            raise UsageError("monotonic clock returned an invalid value")
        if not isinstance(wall, datetime):
            raise UsageError("wall clock must return datetime")
        if wall.tzinfo is None:
            wall = wall.replace(tzinfo=timezone.utc)
        return float(monotonic), wall.astimezone(timezone.utc)

    def _get_bucket(self, key: tuple[str, str, str], now: float, today: date) -> _Bucket:
        bucket = self._buckets.get(key)
        if bucket is None:
            if len(self._buckets) >= MAX_USAGE_KEYS:
                self._evict_idle_locked(now)
            if len(self._buckets) >= MAX_USAGE_KEYS:
                raise UsageError("usage ledger capacity reached")
            bucket = _Bucket(
                provider=key[0],
                account_fingerprint=key[1],
                action=key[2],
                day=today,
                tokens=float(self.policy.burst_capacity),
                last_refill=now,
                last_seen=now,
            )
            self._buckets[key] = bucket
        elif bucket.day != today:
            bucket.day = today
            bucket.calls_reserved = 0
            bucket.calls_committed = 0
            bucket.calls_succeeded = 0
            bucket.calls_failed = 0
            bucket.calls_denied = 0
            bucket.units_committed = 0
            bucket.minute_stamps.clear()
            # Unsettled leases remain pending across midnight until the caller
            # explicitly settles them; they still count toward pending capacity.
        bucket.last_seen = now
        return bucket

    def _evict_idle_locked(self, now: float) -> None:
        candidates = [
            (key, bucket) for key, bucket in self._buckets.items()
            if not bucket.pending and now - bucket.last_seen >= 300.0
        ]
        candidates.sort(key=lambda item: item[1].last_seen)
        for key, _bucket in candidates[: max(1, len(candidates) // 2)]:
            self._buckets.pop(key, None)

    def _refill(self, bucket: _Bucket, now: float) -> None:
        elapsed = max(0.0, now - bucket.last_refill)
        bucket.tokens = min(
            float(self.policy.burst_capacity),
            bucket.tokens + elapsed * float(self.policy.refill_per_second),
        )
        bucket.last_refill = now
        cutoff = now - 60.0
        bucket.minute_stamps = [stamp for stamp in bucket.minute_stamps if stamp > cutoff]

    def _snapshot_decision(
        self,
        bucket: _Bucket,
        *,
        allowed: bool,
        denial: UsageDenial,
        lease: UsageLease | None,
        reason: str,
    ) -> UsageDecision:
        daily_remaining = max(
            0, self.policy.daily_call_limit - bucket.calls_committed - len(bucket.pending)
        )
        minute_remaining = max(0, self.policy.minute_call_limit - len(bucket.minute_stamps))
        return UsageDecision(
            allowed=allowed,
            denial=denial,
            lease=lease,
            daily_remaining=daily_remaining,
            minute_remaining=minute_remaining,
            burst_remaining=round(bucket.tokens, 3),
            pending_reservations=len(bucket.pending),
            reason=reason,
        )

    def reserve(
        self,
        provider: str,
        account: str,
        action: str,
        *,
        units: int = 1,
    ) -> UsageDecision:
        """Reserve one call budget before dispatching a connector action."""
        if type(units) is not int or not 1 <= units <= MAX_DAILY_LIMIT:
            raise UsageError("units must be a positive integer")
        key = self._identity(provider, account, action)
        now, wall = self._now()
        with self._lock:
            bucket = self._get_bucket(key, now, wall.date())
            self._refill(bucket, now)
            if not self.policy.enabled:
                bucket.calls_denied += 1
                return self._snapshot_decision(
                    bucket, allowed=False, denial=UsageDenial.DISABLED,
                    lease=None, reason="Usage budget is disabled by policy.",
                )
            if len(bucket.pending) >= self.policy.max_pending_reservations:
                bucket.calls_denied += 1
                return self._snapshot_decision(
                    bucket, allowed=False, denial=UsageDenial.CAPACITY,
                    lease=None, reason="Too many unsettled operations are pending.",
                )
            if bucket.calls_committed + len(bucket.pending) >= self.policy.daily_call_limit:
                bucket.calls_denied += 1
                return self._snapshot_decision(
                    bucket, allowed=False, denial=UsageDenial.DAILY_LIMIT,
                    lease=None, reason="Daily connector call limit reached.",
                )
            if len(bucket.minute_stamps) >= self.policy.minute_call_limit:
                bucket.calls_denied += 1
                return self._snapshot_decision(
                    bucket, allowed=False, denial=UsageDenial.MINUTE_LIMIT,
                    lease=None, reason="Per-minute connector call limit reached.",
                )
            if bucket.tokens < units:
                bucket.calls_denied += 1
                return self._snapshot_decision(
                    bucket, allowed=False, denial=UsageDenial.BURST_LIMIT,
                    lease=None, reason="Connector burst budget is exhausted.",
                )
            lease = UsageLease(
                lease_id=uuid.uuid4().hex,
                provider=key[0],
                action=key[2],
                account_fingerprint=key[1],
                units=units,
                reserved_at=now,
            )
            bucket.tokens -= units
            bucket.minute_stamps.append(now)
            bucket.pending[lease.lease_id] = lease
            bucket.calls_reserved += 1
            self._leases[lease.lease_id] = key
            return self._snapshot_decision(
                bucket, allowed=True, denial=UsageDenial.NONE,
                lease=lease, reason="Usage budget reserved.",
            )

    def settle(
        self,
        lease: UsageLease,
        *,
        success: bool,
        consumed_units: int | None = None,
    ) -> bool:
        """Commit or refund a reservation exactly once."""
        if not isinstance(lease, UsageLease):
            raise UsageError("a UsageLease is required")
        if type(success) is not bool:
            raise UsageError("success must be boolean")
        units = lease.units if consumed_units is None else consumed_units
        if type(units) is not int or not 0 <= units <= lease.units:
            raise UsageError("consumed_units must be within the reserved amount")
        with self._lock:
            key = self._leases.get(lease.lease_id)
            if key is None:
                return False
            bucket = self._buckets.get(key)
            if bucket is None:
                self._leases.pop(lease.lease_id, None)
                return False
            current = bucket.pending.get(lease.lease_id)
            if current != lease:
                return False
            bucket.pending.pop(lease.lease_id, None)
            self._leases.pop(lease.lease_id, None)
            refund = lease.units - units
            bucket.tokens = min(
                float(self.policy.burst_capacity),
                bucket.tokens + refund,
            )
            if success:
                bucket.calls_succeeded += 1
                bucket.units_committed += units
            else:
                bucket.calls_failed += 1
                bucket.units_committed += units
            bucket.calls_committed += 1
            return True

    def release(self, lease: UsageLease) -> bool:
        """Refund an operation that did not start and consume no daily call."""
        if not isinstance(lease, UsageLease):
            raise UsageError("a UsageLease is required")
        with self._lock:
            key = self._leases.get(lease.lease_id)
            if key is None:
                return False
            bucket = self._buckets.get(key)
            if bucket is None:
                self._leases.pop(lease.lease_id, None)
                return False
            current = bucket.pending.get(lease.lease_id)
            if current != lease:
                return False
            bucket.pending.pop(lease.lease_id, None)
            self._leases.pop(lease.lease_id, None)
            bucket.tokens = min(
                float(self.policy.burst_capacity),
                bucket.tokens + lease.units,
            )
            return True

    def snapshot(
        self, provider: str, account: str, action: str
    ) -> UsageSnapshot | None:
        key = self._identity(provider, account, action)
        now, wall = self._now()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                return None
            self._refill(bucket, now)
            return UsageSnapshot(
                provider=bucket.provider,
                action=bucket.action,
                account_fingerprint=bucket.account_fingerprint,
                day=bucket.day.isoformat(),
                calls_reserved=bucket.calls_reserved,
                calls_committed=bucket.calls_committed,
                calls_succeeded=bucket.calls_succeeded,
                calls_failed=bucket.calls_failed,
                calls_denied=bucket.calls_denied,
                units_committed=bucket.units_committed,
                pending_reservations=len(bucket.pending),
                daily_remaining=max(
                    0, self.policy.daily_call_limit - bucket.calls_committed - len(bucket.pending)
                ),
                minute_remaining=max(0, self.policy.minute_call_limit - len(bucket.minute_stamps)),
                burst_remaining=round(bucket.tokens, 3),
            )

    def reset(self, provider: str, account: str, action: str = "") -> int:
        """Clear non-pending usage counters; active reservations must be settled first."""
        if action:
            keys = (self._identity(provider, account, action),)
        else:
            vendor, fingerprint, _ = self._identity(provider, account, "default")
            with self._lock:
                keys = tuple(
                    key for key in self._buckets
                    if key[0] == vendor and key[1] == fingerprint
                )
        removed = 0
        with self._lock:
            for key in keys:
                bucket = self._buckets.get(key)
                if bucket is None:
                    continue
                if bucket.pending:
                    raise UsageError("cannot reset usage while reservations are pending")
                self._buckets.pop(key, None)
                removed += 1
        return removed

    def pending_count(self) -> int:
        with self._lock:
            return sum(len(bucket.pending) for bucket in self._buckets.values())

    def key_count(self) -> int:
        with self._lock:
            return len(self._buckets)


__all__ = [
    "ConnectionUsageLedger",
    "LeaseState",
    "UsageDecision",
    "UsageDenial",
    "UsageError",
    "UsageLease",
    "UsagePolicy",
    "UsageSnapshot",
]
