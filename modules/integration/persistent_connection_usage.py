# -*- coding: utf-8 -*-
"""SQLite-backed, cross-process usage quotas for VEIO integrations.

This backend preserves daily quotas, rolling-minute limits, burst tokens and
unsettled leases across application restarts. It stores a one-way account
fingerprint rather than an account identifier, and never stores credentials or
request payloads. SQLite transactions make reservations atomic across VEIO
processes; the caller still owns execution and settlement.
"""
from __future__ import annotations

import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterator

from modules.foundation.path_safety import has_reparse_component
from modules.integration.connection_usage import (
    MAX_USAGE_KEYS,
    ConnectionUsageLedger,
    UsageDecision,
    UsageDenial,
    UsageError,
    UsageLease,
    UsagePolicy,
    UsageSnapshot,
)


STORE_SCHEMA_VERSION = 1
DEFAULT_BUSY_TIMEOUT_MS = 10_000
MAX_DB_FILE_BYTES = 64 * 1024 * 1024
MINUTE_WINDOW_SECONDS = 60.0
MAX_BUCKET_IDLE_DAYS = 90


class PersistentUsageError(RuntimeError):
    """Safe failure while reading or committing persistent usage quotas."""


class PersistentConnectionUsageLedger:
    """Drop-in usage ledger backed by a transactionally updated SQLite database."""

    def __init__(
        self,
        path: str | Path,
        policy: UsagePolicy | None = None,
        *,
        wall_clock=None,
        busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
    ):
        if path is None:
            raise PersistentUsageError("usage database path is required")
        if type(busy_timeout_ms) is not int or not 100 <= busy_timeout_ms <= 60_000:
            raise PersistentUsageError("busy_timeout_ms is outside its supported range")
        self.path = Path(path).expanduser()
        if self.path.name in ("", ".", ".."):
            raise PersistentUsageError("usage database filename is invalid")
        if has_reparse_component(self.path):
            raise PersistentUsageError("usage database path contains a reparse point")
        self.policy = policy or UsagePolicy()
        self._wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        if not callable(self._wall_clock):
            raise PersistentUsageError("wall_clock must be callable")
        self.busy_timeout_ms = busy_timeout_ms
        self._lock = threading.RLock()
        self._initialize()

    def _now(self) -> tuple[float, datetime]:
        wall = self._wall_clock()
        if not isinstance(wall, datetime):
            raise PersistentUsageError("wall clock must return datetime")
        if wall.tzinfo is None:
            wall = wall.replace(tzinfo=timezone.utc)
        wall = wall.astimezone(timezone.utc)
        return wall.timestamp(), wall

    def _assert_safe_path(self) -> None:
        if has_reparse_component(self.path):
            raise PersistentUsageError("usage database path contains a reparse point")
        try:
            if self.path.exists() and self.path.stat().st_size > MAX_DB_FILE_BYTES:
                raise PersistentUsageError("usage database exceeds its size limit")
        except OSError:
            raise PersistentUsageError("usage database path could not be inspected") from None

    def _connect(self) -> sqlite3.Connection:
        self._assert_safe_path()
        try:
            conn = sqlite3.connect(
                str(self.path),
                timeout=self.busy_timeout_ms / 1000.0,
                isolation_level=None,
            )
            conn.row_factory = sqlite3.Row
            conn.execute(f"PRAGMA busy_timeout={self.busy_timeout_ms}")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=FULL")
            self._assert_safe_path()
            return conn
        except (sqlite3.Error, OSError) as exc:
            raise PersistentUsageError(
                f"usage database could not be opened ({type(exc).__name__})"
            ) from None

    @contextmanager
    def _transaction(self, *, immediate: bool = True) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
                yield conn
                conn.commit()
            except Exception:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
                raise
            finally:
                conn.close()

    def _initialize(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._assert_safe_path()
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute("PRAGMA journal_mode=WAL")
                    conn.execute("BEGIN IMMEDIATE")
                    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
                    if version not in (0, STORE_SCHEMA_VERSION):
                        raise PersistentUsageError("usage database schema is unsupported")
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS usage_buckets (
                            provider TEXT NOT NULL,
                            account_fingerprint TEXT NOT NULL,
                            action TEXT NOT NULL,
                            usage_day TEXT NOT NULL,
                            tokens REAL NOT NULL,
                            last_refill REAL NOT NULL,
                            last_seen REAL NOT NULL,
                            calls_reserved INTEGER NOT NULL DEFAULT 0,
                            calls_committed INTEGER NOT NULL DEFAULT 0,
                            calls_succeeded INTEGER NOT NULL DEFAULT 0,
                            calls_failed INTEGER NOT NULL DEFAULT 0,
                            calls_denied INTEGER NOT NULL DEFAULT 0,
                            units_committed INTEGER NOT NULL DEFAULT 0,
                            PRIMARY KEY (provider, account_fingerprint, action)
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS usage_leases (
                            lease_id TEXT PRIMARY KEY,
                            provider TEXT NOT NULL,
                            account_fingerprint TEXT NOT NULL,
                            action TEXT NOT NULL,
                            units INTEGER NOT NULL,
                            reserved_at REAL NOT NULL,
                            FOREIGN KEY (provider, account_fingerprint, action)
                              REFERENCES usage_buckets(provider, account_fingerprint, action)
                              ON DELETE CASCADE
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS usage_minute_events (
                            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                            provider TEXT NOT NULL,
                            account_fingerprint TEXT NOT NULL,
                            action TEXT NOT NULL,
                            occurred_at REAL NOT NULL
                        )
                        """
                    )
                    conn.execute(
                        """
                        CREATE INDEX IF NOT EXISTS idx_usage_minute_identity_time
                        ON usage_minute_events(provider, account_fingerprint, action, occurred_at)
                        """
                    )
                    conn.execute(
                        """
                        CREATE INDEX IF NOT EXISTS idx_usage_lease_identity
                        ON usage_leases(provider, account_fingerprint, action)
                        """
                    )
                    conn.execute(f"PRAGMA user_version={STORE_SCHEMA_VERSION}")
                    conn.commit()
                except Exception:
                    conn.rollback()
                    raise
                finally:
                    conn.close()
            self._assert_safe_path()
        except PersistentUsageError:
            raise
        except Exception as exc:
            raise PersistentUsageError(
                f"usage database initialization failed ({type(exc).__name__})"
            ) from None

    @staticmethod
    def _identity(provider: str, account: str, action: str) -> tuple[str, str, str]:
        try:
            return ConnectionUsageLedger._identity(provider, account, action)
        except UsageError as exc:
            raise PersistentUsageError(str(exc)) from None

    def _bucket(self, conn: sqlite3.Connection, key: tuple[str, str, str], now: float, today: date):
        row = conn.execute(
            """
            SELECT * FROM usage_buckets
            WHERE provider=? AND account_fingerprint=? AND action=?
            """,
            key,
        ).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO usage_buckets
                    (provider, account_fingerprint, action, usage_day, tokens,
                     last_refill, last_seen)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (*key, today.isoformat(), float(self.policy.burst_capacity), now, now),
            )
            row = conn.execute(
                """
                SELECT * FROM usage_buckets
                WHERE provider=? AND account_fingerprint=? AND action=?
                """,
                key,
            ).fetchone()
        elif row["usage_day"] != today.isoformat():
            conn.execute(
                """
                UPDATE usage_buckets
                SET usage_day=?, calls_reserved=0, calls_committed=0,
                    calls_succeeded=0, calls_failed=0, calls_denied=0,
                    units_committed=0
                WHERE provider=? AND account_fingerprint=? AND action=?
                """,
                (today.isoformat(), *key),
            )
            row = conn.execute(
                """
                SELECT * FROM usage_buckets
                WHERE provider=? AND account_fingerprint=? AND action=?
                """,
                key,
            ).fetchone()

        elapsed = max(0.0, now - float(row["last_refill"]))
        tokens = min(
            float(self.policy.burst_capacity),
            float(row["tokens"]) + elapsed * float(self.policy.refill_per_second),
        )
        conn.execute(
            """
            UPDATE usage_buckets SET tokens=?, last_refill=?, last_seen=?
            WHERE provider=? AND account_fingerprint=? AND action=?
            """,
            (tokens, now, now, *key),
        )
        conn.execute(
            """
            DELETE FROM usage_minute_events
            WHERE provider=? AND account_fingerprint=? AND action=? AND occurred_at<=?
            """,
            (*key, now - MINUTE_WINDOW_SECONDS),
        )
        return conn.execute(
            """
            SELECT * FROM usage_buckets
            WHERE provider=? AND account_fingerprint=? AND action=?
            """,
            key,
        ).fetchone()

    def _decision(
        self,
        conn: sqlite3.Connection,
        row: sqlite3.Row,
        key: tuple[str, str, str],
        *,
        allowed: bool,
        denial: UsageDenial,
        lease: UsageLease | None,
        reason: str,
    ) -> UsageDecision:
        pending = int(conn.execute(
            """
            SELECT COUNT(*) FROM usage_leases
            WHERE provider=? AND account_fingerprint=? AND action=?
            """,
            key,
        ).fetchone()[0])
        minute_count = int(conn.execute(
            """
            SELECT COUNT(*) FROM usage_minute_events
            WHERE provider=? AND account_fingerprint=? AND action=?
            """,
            key,
        ).fetchone()[0])
        return UsageDecision(
            allowed=allowed,
            denial=denial,
            lease=lease,
            daily_remaining=max(
                0, self.policy.daily_call_limit - int(row["calls_committed"]) - pending
            ),
            minute_remaining=max(0, self.policy.minute_call_limit - minute_count),
            burst_remaining=round(float(row["tokens"]), 3),
            pending_reservations=pending,
            reason=reason,
        )

    def reserve(self, provider: str, account: str, action: str, *, units: int = 1) -> UsageDecision:
        if type(units) is not int or not 1 <= units <= self.policy.daily_call_limit:
            raise PersistentUsageError("units must be a positive bounded integer")
        key = self._identity(provider, account, action)
        now, wall = self._now()
        try:
            with self._transaction() as conn:
                count = int(conn.execute("SELECT COUNT(*) FROM usage_buckets").fetchone()[0])
                exists = conn.execute(
                    """
                    SELECT 1 FROM usage_buckets
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()
                if exists is None and count >= MAX_USAGE_KEYS:
                    raise PersistentUsageError("persistent usage ledger capacity reached")
                row = self._bucket(conn, key, now, wall.date())
                pending = int(conn.execute(
                    """
                    SELECT COUNT(*) FROM usage_leases
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()[0])
                minute_count = int(conn.execute(
                    """
                    SELECT COUNT(*) FROM usage_minute_events
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()[0])
                denial = UsageDenial.NONE
                reason = "Usage budget reserved."
                if not self.policy.enabled:
                    denial, reason = UsageDenial.DISABLED, "Usage budget is disabled by policy."
                elif pending >= self.policy.max_pending_reservations:
                    denial, reason = UsageDenial.CAPACITY, "Too many unsettled operations are pending."
                elif int(row["calls_committed"]) + pending >= self.policy.daily_call_limit:
                    denial, reason = UsageDenial.DAILY_LIMIT, "Daily connector call limit reached."
                elif minute_count >= self.policy.minute_call_limit:
                    denial, reason = UsageDenial.MINUTE_LIMIT, "Per-minute connector call limit reached."
                elif float(row["tokens"]) < units:
                    denial, reason = UsageDenial.BURST_LIMIT, "Connector burst budget is exhausted."
                if denial is not UsageDenial.NONE:
                    conn.execute(
                        """
                        UPDATE usage_buckets SET calls_denied=calls_denied+1
                        WHERE provider=? AND account_fingerprint=? AND action=?
                        """,
                        key,
                    )
                    row = conn.execute(
                        """
                        SELECT * FROM usage_buckets
                        WHERE provider=? AND account_fingerprint=? AND action=?
                        """,
                        key,
                    ).fetchone()
                    return self._decision(
                        conn, row, key, allowed=False, denial=denial, lease=None, reason=reason
                    )
                lease = UsageLease(
                    lease_id=uuid.uuid4().hex,
                    provider=key[0],
                    action=key[2],
                    account_fingerprint=key[1],
                    units=units,
                    reserved_at=now,
                )
                conn.execute(
                    """
                    UPDATE usage_buckets SET tokens=tokens-?, calls_reserved=calls_reserved+1
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    (units, *key),
                )
                conn.execute(
                    """
                    INSERT INTO usage_leases
                        (lease_id, provider, account_fingerprint, action, units, reserved_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (lease.lease_id, *key, units, now),
                )
                conn.execute(
                    """
                    INSERT INTO usage_minute_events
                        (provider, account_fingerprint, action, occurred_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (*key, now),
                )
                row = conn.execute(
                    """
                    SELECT * FROM usage_buckets
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()
                return self._decision(
                    conn, row, key, allowed=True, denial=UsageDenial.NONE,
                    lease=lease, reason=reason,
                )
        except PersistentUsageError:
            raise
        except (sqlite3.Error, OSError) as exc:
            raise PersistentUsageError(
                f"usage reservation could not be committed ({type(exc).__name__})"
            ) from None

    @staticmethod
    def _lease_matches(row: sqlite3.Row, lease: UsageLease) -> bool:
        return (
            row["lease_id"] == lease.lease_id
            and row["provider"] == lease.provider
            and row["account_fingerprint"] == lease.account_fingerprint
            and row["action"] == lease.action
            and int(row["units"]) == lease.units
            and float(row["reserved_at"]) == float(lease.reserved_at)
        )

    def settle(
        self,
        lease: UsageLease,
        *,
        success: bool,
        consumed_units: int | None = None,
    ) -> bool:
        if not isinstance(lease, UsageLease):
            raise PersistentUsageError("a UsageLease is required")
        if type(success) is not bool:
            raise PersistentUsageError("success must be boolean")
        units = lease.units if consumed_units is None else consumed_units
        if type(units) is not int or not 0 <= units <= lease.units:
            raise PersistentUsageError("consumed_units must be within the reserved amount")
        key = (lease.provider, lease.account_fingerprint, lease.action)
        try:
            with self._transaction() as conn:
                row = conn.execute(
                    "SELECT * FROM usage_leases WHERE lease_id=?",
                    (lease.lease_id,),
                ).fetchone()
                if row is None or not self._lease_matches(row, lease):
                    return False
                refund = lease.units - units
                conn.execute(
                    """
                    UPDATE usage_buckets
                    SET tokens=MIN(?, tokens+?),
                        calls_committed=calls_committed+1,
                        calls_succeeded=calls_succeeded+?,
                        calls_failed=calls_failed+?,
                        units_committed=units_committed+?
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    (
                        float(self.policy.burst_capacity), refund,
                        1 if success else 0, 0 if success else 1, units, *key,
                    ),
                )
                conn.execute("DELETE FROM usage_leases WHERE lease_id=?", (lease.lease_id,))
                return True
        except PersistentUsageError:
            raise
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage settlement could not be committed ({type(exc).__name__})"
            ) from None

    def release(self, lease: UsageLease) -> bool:
        if not isinstance(lease, UsageLease):
            raise PersistentUsageError("a UsageLease is required")
        key = (lease.provider, lease.account_fingerprint, lease.action)
        try:
            with self._transaction() as conn:
                row = conn.execute(
                    "SELECT * FROM usage_leases WHERE lease_id=?",
                    (lease.lease_id,),
                ).fetchone()
                if row is None or not self._lease_matches(row, lease):
                    return False
                conn.execute(
                    """
                    UPDATE usage_buckets SET tokens=MIN(?, tokens+?)
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    (float(self.policy.burst_capacity), lease.units, *key),
                )
                conn.execute("DELETE FROM usage_leases WHERE lease_id=?", (lease.lease_id,))
                return True
        except PersistentUsageError:
            raise
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage release could not be committed ({type(exc).__name__})"
            ) from None

    def snapshot(self, provider: str, account: str, action: str) -> UsageSnapshot | None:
        key = self._identity(provider, account, action)
        now, wall = self._now()
        try:
            with self._transaction() as conn:
                exists = conn.execute(
                    """
                    SELECT 1 FROM usage_buckets
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()
                if exists is None:
                    return None
                row = self._bucket(conn, key, now, wall.date())
                pending = int(conn.execute(
                    """
                    SELECT COUNT(*) FROM usage_leases
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()[0])
                minute_count = int(conn.execute(
                    """
                    SELECT COUNT(*) FROM usage_minute_events
                    WHERE provider=? AND account_fingerprint=? AND action=?
                    """,
                    key,
                ).fetchone()[0])
                return UsageSnapshot(
                    provider=key[0],
                    action=key[2],
                    account_fingerprint=key[1],
                    day=row["usage_day"],
                    calls_reserved=int(row["calls_reserved"]),
                    calls_committed=int(row["calls_committed"]),
                    calls_succeeded=int(row["calls_succeeded"]),
                    calls_failed=int(row["calls_failed"]),
                    calls_denied=int(row["calls_denied"]),
                    units_committed=int(row["units_committed"]),
                    pending_reservations=pending,
                    daily_remaining=max(
                        0, self.policy.daily_call_limit - int(row["calls_committed"]) - pending
                    ),
                    minute_remaining=max(0, self.policy.minute_call_limit - minute_count),
                    burst_remaining=round(float(row["tokens"]), 3),
                )
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage snapshot could not be read ({type(exc).__name__})"
            ) from None

    def reset(self, provider: str, account: str, action: str = "") -> int:
        if action:
            keys = (self._identity(provider, account, action),)
        else:
            vendor, fingerprint, _ = self._identity(provider, account, "default")
            with self._transaction(immediate=False) as conn:
                rows = conn.execute(
                    """
                    SELECT provider, account_fingerprint, action
                    FROM usage_buckets
                    WHERE provider=? AND account_fingerprint=?
                    """,
                    (vendor, fingerprint),
                ).fetchall()
            keys = tuple((r["provider"], r["account_fingerprint"], r["action"]) for r in rows)
        try:
            with self._transaction() as conn:
                for key in keys:
                    pending = int(conn.execute(
                        """
                        SELECT COUNT(*) FROM usage_leases
                        WHERE provider=? AND account_fingerprint=? AND action=?
                        """,
                        key,
                    ).fetchone()[0])
                    if pending:
                        raise PersistentUsageError("cannot reset usage while reservations are pending")
                removed = 0
                for key in keys:
                    conn.execute(
                        """
                        DELETE FROM usage_minute_events
                        WHERE provider=? AND account_fingerprint=? AND action=?
                        """,
                        key,
                    )
                    result = conn.execute(
                        """
                        DELETE FROM usage_buckets
                        WHERE provider=? AND account_fingerprint=? AND action=?
                        """,
                        key,
                    )
                    removed += result.rowcount
                return removed
        except PersistentUsageError:
            raise
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage reset could not be committed ({type(exc).__name__})"
            ) from None

    def pending_count(self) -> int:
        try:
            with self._transaction(immediate=False) as conn:
                return int(conn.execute("SELECT COUNT(*) FROM usage_leases").fetchone()[0])
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"pending usage count could not be read ({type(exc).__name__})"
            ) from None

    def key_count(self) -> int:
        try:
            with self._transaction(immediate=False) as conn:
                return int(conn.execute("SELECT COUNT(*) FROM usage_buckets").fetchone()[0])
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage key count could not be read ({type(exc).__name__})"
            ) from None

    def owns_lease(self, lease: UsageLease) -> bool:
        """Check a pending reservation restored from a prior process."""
        if not isinstance(lease, UsageLease):
            return False
        try:
            with self._transaction(immediate=False) as conn:
                row = conn.execute(
                    "SELECT * FROM usage_leases WHERE lease_id=?",
                    (lease.lease_id,),
                ).fetchone()
            return row is not None and self._lease_matches(row, lease)
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage lease lookup failed ({type(exc).__name__})"
            ) from None

    def list_pending(self, *, limit: int = 1000) -> tuple[UsageLease, ...]:
        """Recover unsettled leases after a restart without restoring account names."""
        if type(limit) is not int or not 1 <= limit <= 10_000:
            raise PersistentUsageError("pending lease limit is invalid")
        try:
            with self._transaction(immediate=False) as conn:
                rows = conn.execute(
                    """
                    SELECT lease_id, provider, action, account_fingerprint, units, reserved_at
                    FROM usage_leases
                    ORDER BY reserved_at, lease_id
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return tuple(
                UsageLease(
                    lease_id=row["lease_id"],
                    provider=row["provider"],
                    action=row["action"],
                    account_fingerprint=row["account_fingerprint"],
                    units=int(row["units"]),
                    reserved_at=float(row["reserved_at"]),
                )
                for row in rows
            )
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"pending leases could not be read ({type(exc).__name__})"
            ) from None

    def prune(self, *, older_than_days: int = MAX_BUCKET_IDLE_DAYS) -> int:
        """Remove old inactive quota buckets and expired minute-window events."""
        if type(older_than_days) is not int or not 7 <= older_than_days <= 365:
            raise PersistentUsageError("older_than_days must be within [7, 365]")
        now, _wall = self._now()
        cutoff = now - older_than_days * 86400.0
        try:
            with self._transaction() as conn:
                conn.execute(
                    "DELETE FROM usage_minute_events WHERE occurred_at<=?",
                    (now - MINUTE_WINDOW_SECONDS,),
                )
                result = conn.execute(
                    """
                    DELETE FROM usage_buckets
                    WHERE last_seen<? AND NOT EXISTS (
                        SELECT 1 FROM usage_leases
                        WHERE usage_leases.provider=usage_buckets.provider
                          AND usage_leases.account_fingerprint=usage_buckets.account_fingerprint
                          AND usage_leases.action=usage_buckets.action
                    )
                    """,
                    (cutoff,),
                )
                return result.rowcount
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage pruning failed ({type(exc).__name__})"
            ) from None

    def integrity_check(self) -> dict:
        """Return SQLite and referential-integrity diagnostics."""
        try:
            with self._transaction(immediate=False) as conn:
                status = str(conn.execute("PRAGMA integrity_check").fetchone()[0])
                orphan_leases = int(conn.execute(
                    """
                    SELECT COUNT(*) FROM usage_leases AS l
                    LEFT JOIN usage_buckets AS b
                      ON b.provider=l.provider
                     AND b.account_fingerprint=l.account_fingerprint
                     AND b.action=l.action
                    WHERE b.provider IS NULL
                    """
                ).fetchone()[0])
                bucket_count = int(conn.execute("SELECT COUNT(*) FROM usage_buckets").fetchone()[0])
                pending_count = int(conn.execute("SELECT COUNT(*) FROM usage_leases").fetchone()[0])
            return {
                "valid": status == "ok" and orphan_leases == 0,
                "sqlite_status": status,
                "orphan_leases": orphan_leases,
                "bucket_count": bucket_count,
                "pending_count": pending_count,
                "stores_account_identifiers": False,
                "stores_credentials": False,
            }
        except sqlite3.Error as exc:
            raise PersistentUsageError(
                f"usage integrity check failed ({type(exc).__name__})"
            ) from None


__all__ = [
    "PersistentConnectionUsageLedger",
    "PersistentUsageError",
    "STORE_SCHEMA_VERSION",
]
