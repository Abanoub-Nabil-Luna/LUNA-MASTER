# -*- coding: utf-8 -*-
"""Persistent usage quotas remain stable across VEIO restarts and processes."""
from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from modules.integration.connection_usage import ConnectionUsageLedger, UsageDenial, UsagePolicy
from modules.integration.persistent_connection_usage import (
    PersistentConnectionUsageLedger,
    PersistentUsageError,
)


class _Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _ledger(path, clock=None, policy=None):
    return PersistentConnectionUsageLedger(
        path,
        policy or UsagePolicy(),
        wall_clock=clock or _Clock(),
    )


def test_ledger_initializes_a_valid_sqlite_schema(tmp_path):
    path = tmp_path / "usage.sqlite3"
    ledger = _ledger(path)
    assert path.is_file()
    assert ledger.integrity_check()["valid"] is True
    assert ledger.key_count() == 0
    assert ledger.pending_count() == 0


def test_daily_usage_counters_survive_a_new_ledger_instance(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    first = _ledger(path, clock)
    reservation = first.reserve("google", "user@example.test", "mail.read")
    assert reservation.allowed is True
    assert first.settle(reservation.lease, success=True) is True

    reopened = _ledger(path, clock)
    snapshot = reopened.snapshot("google", "user@example.test", "mail.read")
    assert snapshot is not None
    assert snapshot.calls_reserved == 1
    assert snapshot.calls_committed == 1
    assert snapshot.calls_succeeded == 1
    assert snapshot.calls_failed == 0
    assert snapshot.daily_remaining == 999


def test_pending_leases_survive_restart_and_can_be_recovered(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    first = _ledger(path, clock)
    reservation = first.reserve("notion", "workspace", "page.read")
    assert reservation.lease is not None

    reopened = _ledger(path, clock)
    recovered = reopened.list_pending()
    assert recovered == (reservation.lease,)
    assert reopened.owns_lease(reservation.lease) is True
    assert reopened.pending_count() == 1
    assert reopened.settle(reservation.lease, success=True) is True
    assert reopened.pending_count() == 0


def test_persisted_lease_can_be_released_from_another_instance(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    first = _ledger(path, clock)
    reservation = first.reserve("github", "owner", "issues.read")
    second = _ledger(path, clock)
    assert second.release(reservation.lease) is True
    assert first.pending_count() == 0
    snapshot = first.snapshot("github", "owner", "issues.read")
    assert snapshot.calls_committed == 0
    assert snapshot.burst_remaining == 10


def test_forged_or_modified_lease_cannot_settle_a_persisted_reservation(tmp_path):
    from dataclasses import replace

    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    first = _ledger(path, clock)
    reservation = first.reserve("slack", "team", "messages.read")
    forged = replace(reservation.lease, units=reservation.lease.units + 1)
    reopened = _ledger(path, clock)

    assert reopened.owns_lease(forged) is False
    assert reopened.settle(forged, success=True) is False
    assert reopened.pending_count() == 1
    assert reopened.settle(reservation.lease, success=True) is True


def test_daily_quota_is_not_reset_by_reopening_the_database(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(daily_call_limit=2, burst_capacity=10)
    first = _ledger(path, clock, policy)
    for _ in range(2):
        reservation = first.reserve("google", "user", "mail.read")
        assert reservation.allowed
        first.settle(reservation.lease, success=True)

    reopened = _ledger(path, clock, policy)
    blocked = reopened.reserve("google", "user", "mail.read")
    assert blocked.allowed is False
    assert blocked.denial is UsageDenial.DAILY_LIMIT


def test_daily_quota_rolls_over_at_utc_date_boundary(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(daily_call_limit=1, burst_capacity=5, refill_per_second=10)
    ledger = _ledger(path, clock, policy)
    first = ledger.reserve("notion", "workspace", "page.read")
    ledger.settle(first.lease, success=True)
    assert ledger.reserve("notion", "workspace", "page.read").denial is UsageDenial.DAILY_LIMIT

    clock.advance(24 * 3600)
    reopened = _ledger(path, clock, policy)
    next_day = reopened.reserve("notion", "workspace", "page.read")
    assert next_day.allowed is True
    assert reopened.snapshot("notion", "workspace", "page.read").calls_committed == 0


def test_pending_reservation_remains_counted_across_midnight(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(daily_call_limit=1, max_pending_reservations=1)
    first = _ledger(path, clock, policy)
    pending = first.reserve("google", "user", "mail.read")
    clock.advance(24 * 3600)
    reopened = _ledger(path, clock, policy)
    assert reopened.pending_count() == 1
    assert reopened.reserve("google", "user", "mail.read").denial is UsageDenial.CAPACITY
    assert reopened.settle(pending.lease, success=True) is True
    assert reopened.snapshot("google", "user", "mail.read").calls_committed == 1


def test_minute_window_limit_survives_restart_and_expires(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(minute_call_limit=2, burst_capacity=10, refill_per_second=10)
    first = _ledger(path, clock, policy)
    for _ in range(2):
        reservation = first.reserve("slack", "team", "messages.read")
        first.settle(reservation.lease, success=True)

    reopened = _ledger(path, clock, policy)
    blocked = reopened.reserve("slack", "team", "messages.read")
    assert blocked.allowed is False
    assert blocked.denial is UsageDenial.MINUTE_LIMIT

    clock.advance(61)
    recovered = reopened.reserve("slack", "team", "messages.read")
    assert recovered.allowed is True


def test_released_reservation_still_counts_against_minute_rate_limit(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(minute_call_limit=1, burst_capacity=10)
    ledger = _ledger(path, clock, policy)
    reservation = ledger.reserve("notion", "workspace", "page.read")
    assert ledger.release(reservation.lease)
    blocked = ledger.reserve("notion", "workspace", "page.read")
    assert blocked.denial is UsageDenial.MINUTE_LIMIT


def test_burst_tokens_and_partial_settlement_survive_restart(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(
        daily_call_limit=100,
        minute_call_limit=100,
        burst_capacity=5,
        refill_per_second=0.1,
    )
    ledger = _ledger(path, clock, policy)
    reservation = ledger.reserve("mcp", "server", "tools.call", units=4)
    assert reservation.burst_remaining == 1
    reopened = _ledger(path, clock, policy)
    assert reopened.settle(reservation.lease, success=True, consumed_units=2)
    snapshot = reopened.snapshot("mcp", "server", "tools.call")
    assert snapshot.burst_remaining == 3
    assert snapshot.units_committed == 2


def test_disabled_policy_records_denial_across_restart(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(enabled=False)
    first = _ledger(path, clock, policy)
    denied = first.reserve("mcp", "server", "tools.call")
    assert denied.denial is UsageDenial.DISABLED
    second = _ledger(path, clock, policy)
    snapshot = second.snapshot("mcp", "server", "tools.call")
    assert snapshot.calls_denied == 1


def test_usage_store_does_not_persist_account_names_or_credentials(tmp_path):
    path = tmp_path / "usage.sqlite3"
    account = "sensitive-user@example.test"
    ledger = _ledger(path)
    reservation = ledger.reserve("google", account, "mail.read")
    assert reservation.lease.account_fingerprint != account
    data = path.read_bytes()
    assert account.encode() not in data
    assert b"access_token" not in data
    assert b"refresh_token" not in data
    assert b"client_secret" not in data


def test_account_identifiers_are_hashed_and_stable(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    one = _ledger(path, clock)
    a = one.reserve("google", "USER@example.test", "mail.read")
    one.release(a.lease)
    two = _ledger(path, clock)
    b = two.reserve("google", "user@example.test", "mail.read")
    assert a.lease.account_fingerprint == b.lease.account_fingerprint


def test_two_instances_share_atomic_daily_capacity(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(
        daily_call_limit=10,
        minute_call_limit=100,
        burst_capacity=100,
        refill_per_second=100,
    )
    ledgers = [_ledger(path, clock, policy) for _ in range(4)]

    def reserve(index):
        ledger = ledgers[index % len(ledgers)]
        return ledger.reserve("google", "user", "mail.read")

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(reserve, range(30)))
    allowed = [item for item in results if item.allowed]
    denied = [item for item in results if not item.allowed]
    assert len(allowed) == 10
    assert len(denied) == 20
    assert all(item.denial is UsageDenial.DAILY_LIMIT for item in denied)
    assert ledgers[0].pending_count() == 10
    assert ledgers[0].integrity_check()["valid"] is True


def test_pending_capacity_is_atomic_across_multiple_instances(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(
        daily_call_limit=100,
        minute_call_limit=100,
        burst_capacity=100,
        max_pending_reservations=3,
        refill_per_second=100,
    )
    ledgers = [_ledger(path, clock, policy) for _ in range(3)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(
            lambda index: ledgers[index % 3].reserve("mcp", "server", "tool.call"),
            range(20),
        ))
    assert sum(item.allowed for item in results) == 3
    assert ledgers[0].pending_count() == 3


def test_rate_limit_denials_are_persisted_as_counters(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(daily_call_limit=1, burst_capacity=5)
    ledger = _ledger(path, clock, policy)
    first = ledger.reserve("github", "owner", "issues.read")
    ledger.settle(first.lease, success=True)
    assert ledger.reserve("github", "owner", "issues.read").denial is UsageDenial.DAILY_LIMIT
    reopened = _ledger(path, clock, policy)
    assert reopened.snapshot("github", "owner", "issues.read").calls_denied == 1


def test_reset_refuses_pending_reservations_without_mutating_data(tmp_path):
    ledger = _ledger(tmp_path / "usage.sqlite3")
    pending = ledger.reserve("mcp", "server", "tool.call")
    with pytest.raises(PersistentUsageError, match="pending"):
        ledger.reset("mcp", "server")
    assert ledger.pending_count() == 1
    assert ledger.release(pending.lease)


def test_reset_removes_minute_window_events_as_well_as_counters(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(minute_call_limit=1, burst_capacity=5)
    ledger = _ledger(path, clock, policy)
    pending = ledger.reserve("mcp", "server", "tool.call")
    ledger.release(pending.lease)
    assert ledger.reset("mcp", "server", "tool.call") == 1
    assert ledger.reserve("mcp", "server", "tool.call").allowed


def test_reset_all_actions_is_account_scoped(tmp_path):
    ledger = _ledger(tmp_path / "usage.sqlite3")
    for action in ("mail.read", "mail.search", "mail.send"):
        reservation = ledger.reserve("google", "one", action)
        ledger.settle(reservation.lease, success=True)
    other = ledger.reserve("google", "two", "mail.read")
    ledger.settle(other.lease, success=True)
    assert ledger.reset("google", "one") == 3
    assert ledger.key_count() == 1


def test_prune_removes_only_old_inactive_buckets(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    ledger = _ledger(path, clock)
    completed = ledger.reserve("mcp", "server", "old.call")
    ledger.settle(completed.lease, success=True)
    active = ledger.reserve("mcp", "server", "pending.call")
    clock.advance(91 * 86400)
    assert ledger.prune(older_than_days=90) == 1
    assert ledger.snapshot("mcp", "server", "old.call") is None
    assert ledger.pending_count() == 1
    assert ledger.owns_lease(active.lease)


def test_integrity_check_reports_store_counts_and_privacy(tmp_path):
    ledger = _ledger(tmp_path / "usage.sqlite3")
    result = ledger.integrity_check()
    assert result["valid"] is True
    assert result["sqlite_status"] == "ok"
    assert result["stores_account_identifiers"] is False
    assert result["stores_credentials"] is False


def test_corrupted_database_fails_closed(tmp_path):
    path = tmp_path / "usage.sqlite3"
    path.write_bytes(b"not a sqlite database")
    with pytest.raises(PersistentUsageError):
        _ledger(path)


def test_unsupported_user_version_fails_closed(tmp_path):
    path = tmp_path / "usage.sqlite3"
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA user_version=999")
    conn.commit()
    conn.close()
    with pytest.raises(PersistentUsageError, match="schema"):
        _ledger(path)


def test_symlinked_store_path_is_rejected_when_supported(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    target = real / "usage.sqlite3"
    linked = tmp_path / "linked.sqlite3"
    try:
        linked.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks are not available on this platform")
    with pytest.raises(PersistentUsageError, match="reparse point"):
        _ledger(linked)


def test_invalid_store_path_and_clock_are_rejected(tmp_path):
    with pytest.raises(PersistentUsageError, match="path"):
        PersistentConnectionUsageLedger(None)
    with pytest.raises(PersistentUsageError, match="wall_clock"):
        PersistentConnectionUsageLedger(
            tmp_path / "bad.sqlite3",
            wall_clock="not callable",
        )


@pytest.mark.parametrize("timeout", [0, 99, 60_001, True])
def test_busy_timeout_is_bounded(timeout, tmp_path):
    with pytest.raises(PersistentUsageError, match="busy_timeout"):
        PersistentConnectionUsageLedger(
            tmp_path / f"{timeout}.sqlite3",
            busy_timeout_ms=timeout,
        )


def test_pending_lease_listing_is_bounded(tmp_path):
    ledger = _ledger(tmp_path / "usage.sqlite3")
    with pytest.raises(PersistentUsageError, match="limit"):
        ledger.list_pending(limit=0)


def test_database_reopens_with_changed_policy_without_losing_counters(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    first = _ledger(path, clock, UsagePolicy(daily_call_limit=10))
    reservation = first.reserve("notion", "workspace", "page.read")
    first.settle(reservation.lease, success=True)

    stricter = _ledger(path, clock, UsagePolicy(daily_call_limit=1))
    assert stricter.reserve("notion", "workspace", "page.read").denial is UsageDenial.DAILY_LIMIT


def test_refill_uses_nonnegative_elapsed_time_when_wall_clock_moves_backwards(tmp_path):
    path = tmp_path / "usage.sqlite3"
    clock = _Clock()
    policy = UsagePolicy(burst_capacity=2, refill_per_second=1)
    ledger = _ledger(path, clock, policy)
    one = ledger.reserve("mcp", "server", "tool.call", units=2)
    ledger.settle(one.lease, success=True)
    clock.advance(-60)
    reopened = _ledger(path, clock, policy)
    snapshot = reopened.snapshot("mcp", "server", "tool.call")
    assert snapshot.burst_remaining == 0
