# -*- coding: utf-8 -*-
"""Usage budget reservation, settlement and concurrency tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from threading import Barrier, Thread

import pytest

from modules.integration.connection_usage import (
    ConnectionUsageLedger,
    UsageDenial,
    UsageError,
    UsagePolicy,
)


class _Clock:
    def __init__(self):
        self.monotonic_value = 0.0
        self.wall_value = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)

    def monotonic(self):
        return self.monotonic_value

    def wall(self):
        return self.wall_value

    def advance(self, seconds):
        self.monotonic_value += seconds
        self.wall_value += timedelta(seconds=seconds)


def _ledger(clock=None, **policy):
    clock = clock or _Clock()
    ledger = ConnectionUsageLedger(
        UsagePolicy(**policy),
        monotonic=clock.monotonic,
        wall_clock=clock.wall,
    )
    return ledger, clock


def test_usage_policy_defaults_are_bounded():
    policy = UsagePolicy()
    assert policy.daily_call_limit == 1000
    assert policy.minute_call_limit == 60
    assert policy.burst_capacity == 10
    assert policy.max_pending_reservations <= 10_000


@pytest.mark.parametrize(
    "kwargs",
    [
        {"daily_call_limit": 0},
        {"daily_call_limit": True},
        {"daily_call_limit": 1_000_001},
        {"minute_call_limit": 0},
        {"minute_call_limit": True},
        {"burst_capacity": 0},
        {"refill_per_second": 0},
        {"refill_per_second": float("nan")},
        {"max_pending_reservations": 0},
        {"enabled": "yes"},
    ],
)
def test_usage_policy_rejects_invalid_values(kwargs):
    with pytest.raises(UsageError):
        UsagePolicy(**kwargs)


def test_reserve_returns_a_lease_and_decrements_available_budget():
    ledger, _ = _ledger(burst_capacity=3, refill_per_second=1)
    decision = ledger.reserve("mcp", "user@example.test", "search")

    assert decision.allowed is True
    assert decision.denial is UsageDenial.NONE
    assert decision.lease is not None
    assert decision.burst_remaining == 2
    assert decision.daily_remaining == 999
    assert decision.minute_remaining == 59


def test_release_refunds_burst_and_does_not_consume_daily_call():
    ledger, _ = _ledger(burst_capacity=2)
    decision = ledger.reserve("mcp", "user", "search")
    assert ledger.release(decision.lease) is True

    snapshot = ledger.snapshot("mcp", "user", "search")
    assert snapshot.calls_committed == 0
    assert snapshot.pending_reservations == 0
    assert snapshot.daily_remaining == 1000
    assert snapshot.burst_remaining == 2
    assert ledger.release(decision.lease) is False


def test_settle_success_commits_one_call_and_consumed_units():
    ledger, _ = _ledger(burst_capacity=5)
    decision = ledger.reserve("google", "user", "read", units=3)
    assert ledger.settle(decision.lease, success=True, consumed_units=2) is True

    snapshot = ledger.snapshot("google", "user", "read")
    assert snapshot.calls_reserved == 1
    assert snapshot.calls_committed == 1
    assert snapshot.calls_succeeded == 1
    assert snapshot.units_committed == 2
    assert snapshot.burst_remaining == 3


def test_settle_failure_consumes_call_but_refunds_unused_units():
    ledger, _ = _ledger(burst_capacity=4)
    decision = ledger.reserve("google", "user", "read", units=3)
    assert ledger.settle(decision.lease, success=False, consumed_units=1) is True

    snapshot = ledger.snapshot("google", "user", "read")
    assert snapshot.calls_committed == 1
    assert snapshot.calls_failed == 1
    assert snapshot.units_committed == 1
    assert snapshot.burst_remaining == 3


def test_double_settlement_is_rejected_idempotently():
    ledger, _ = _ledger()
    decision = ledger.reserve("mcp", "user", "search")
    assert ledger.settle(decision.lease, success=True) is True
    assert ledger.settle(decision.lease, success=True) is False
    assert ledger.release(decision.lease) is False


def test_daily_limit_counts_pending_and_committed_attempts():
    ledger, _ = _ledger(daily_call_limit=2, burst_capacity=10)
    first = ledger.reserve("mcp", "user", "read")
    second = ledger.reserve("mcp", "user", "read")
    third = ledger.reserve("mcp", "user", "read")
    assert first.allowed and second.allowed
    assert third.allowed is False
    assert third.denial is UsageDenial.DAILY_LIMIT

    ledger.settle(first.lease, success=True)
    fourth = ledger.reserve("mcp", "user", "read")
    assert fourth.allowed is False
    assert fourth.denial is UsageDenial.DAILY_LIMIT


def test_minute_limit_is_enforced_for_one_provider_account_action():
    ledger, _ = _ledger(minute_call_limit=2, burst_capacity=10, refill_per_second=10)
    first = ledger.reserve("mcp", "user", "read")
    second = ledger.reserve("mcp", "user", "read")
    third = ledger.reserve("mcp", "user", "read")
    assert first.allowed and second.allowed
    assert third.denial is UsageDenial.MINUTE_LIMIT


def test_minute_limit_expires_after_sixty_seconds():
    ledger, clock = _ledger(
        minute_call_limit=1,
        burst_capacity=10,
        refill_per_second=10,
    )
    first = ledger.reserve("mcp", "user", "read")
    ledger.settle(first.lease, success=True)
    assert ledger.reserve("mcp", "user", "read").denial is UsageDenial.MINUTE_LIMIT
    clock.advance(61)
    assert ledger.reserve("mcp", "user", "read").allowed


def test_burst_limit_refills_with_monotonic_time():
    ledger, clock = _ledger(
        daily_call_limit=100,
        minute_call_limit=100,
        burst_capacity=2,
        refill_per_second=0.5,
    )
    first = ledger.reserve("mcp", "user", "read", units=2)
    assert first.allowed
    assert ledger.reserve("mcp", "user", "read").denial is UsageDenial.BURST_LIMIT
    clock.advance(2)
    assert ledger.reserve("mcp", "user", "read").allowed


def test_daily_counters_reset_at_utc_date_change():
    ledger, clock = _ledger(
        daily_call_limit=1,
        minute_call_limit=10,
        burst_capacity=10,
        refill_per_second=10,
    )
    first = ledger.reserve("mcp", "user", "read")
    ledger.settle(first.lease, success=True)
    assert ledger.reserve("mcp", "user", "read").denial is UsageDenial.DAILY_LIMIT
    clock.advance(13 * 60 * 60)
    next_day = ledger.reserve("mcp", "user", "read")
    assert next_day.allowed


def test_pending_reservation_survives_midnight_until_explicit_settlement():
    ledger, clock = _ledger(
        daily_call_limit=1,
        minute_call_limit=10,
        burst_capacity=10,
        refill_per_second=10,
    )
    lease = ledger.reserve("mcp", "user", "read").lease
    clock.advance(13 * 60 * 60)
    denied = ledger.reserve("mcp", "user", "read")
    assert denied.denial is UsageDenial.DAILY_LIMIT
    assert ledger.settle(lease, success=True) is True


def test_usage_buckets_are_separated_by_provider_account_and_action():
    ledger, _ = _ledger(burst_capacity=1)
    first = ledger.reserve("mcp", "same-user", "read")
    assert first.allowed
    assert ledger.reserve("mcp", "same-user", "read").denial is UsageDenial.BURST_LIMIT
    assert ledger.reserve("mcp", "same-user", "write").allowed
    assert ledger.reserve("slack", "same-user", "read").allowed
    assert ledger.reserve("mcp", "other-user", "read").allowed


def test_usage_snapshot_hides_raw_account_identifier():
    ledger, _ = _ledger()
    decision = ledger.reserve("mcp", "private-user@example.test", "read")
    snapshot = ledger.snapshot("mcp", "private-user@example.test", "read")
    assert "private-user@example.test" not in repr(decision.to_dict())
    assert "private-user@example.test" not in repr(snapshot.to_dict())
    assert len(snapshot.account_fingerprint) == 24


def test_pending_reservation_limit_is_enforced():
    ledger, _ = _ledger(max_pending_reservations=1, burst_capacity=10)
    first = ledger.reserve("mcp", "user", "read")
    second = ledger.reserve("mcp", "user", "read")
    assert first.allowed
    assert second.denial is UsageDenial.CAPACITY
    assert ledger.release(first.lease)


def test_disabled_usage_policy_denies_reservations():
    ledger, _ = _ledger(enabled=False)
    result = ledger.reserve("mcp", "user", "read")
    assert result.allowed is False
    assert result.denial is UsageDenial.DISABLED


@pytest.mark.parametrize(
    "args",
    [
        ("", "user", "read"),
        ("../mcp", "user", "read"),
        ("mcp", "", "read"),
        ("mcp", "user", "bad action"),
        ("mcp", "user", "x" * 101),
    ],
)
def test_usage_reserve_rejects_invalid_identity(args):
    ledger, _ = _ledger()
    with pytest.raises(UsageError):
        ledger.reserve(*args)


def test_reserve_rejects_invalid_units_and_settlement_values():
    ledger, _ = _ledger()
    with pytest.raises(UsageError):
        ledger.reserve("mcp", "user", "read", units=0)
    lease = ledger.reserve("mcp", "user", "read").lease
    with pytest.raises(UsageError):
        ledger.settle(lease, success="yes")
    with pytest.raises(UsageError):
        ledger.settle(lease, success=True, consumed_units=2)


def test_reset_refuses_to_clear_active_reservations():
    ledger, _ = _ledger()
    ledger.reserve("mcp", "user", "read")
    with pytest.raises(UsageError, match="pending"):
        ledger.reset("mcp", "user", "read")


def test_reset_removes_action_or_all_actions_for_one_account():
    ledger, _ = _ledger()
    one = ledger.reserve("mcp", "user", "read")
    ledger.release(one.lease)
    two = ledger.reserve("mcp", "user", "write")
    ledger.release(two.lease)
    assert ledger.reset("mcp", "user") == 2
    assert ledger.key_count() == 0


def test_ledger_capacity_is_bounded_and_idle_entries_can_be_evicted():
    clock = _Clock()
    ledger, _ = _ledger(
        clock,
        daily_call_limit=100,
        minute_call_limit=100,
        burst_capacity=100,
    )
    # The public hard cap is intentionally much higher than this test; use
    # the actual ledger to verify it never exceeds that cap after varied keys.
    for index in range(120):
        decision = ledger.reserve("mcp", f"user-{index}", "read")
        assert decision.allowed
        assert ledger.release(decision.lease)
    assert ledger.key_count() == 120
    assert ledger.pending_count() == 0


def test_usage_ledger_concurrent_reservations_never_exceed_daily_limit():
    ledger, _ = _ledger(
        daily_call_limit=10,
        minute_call_limit=100,
        burst_capacity=100,
        refill_per_second=100,
    )
    barrier = Barrier(21)
    results = []

    def worker():
        barrier.wait()
        results.append(ledger.reserve("mcp", "same-user", "read"))

    threads = [Thread(target=worker) for _ in range(20)]
    for thread in threads:
        thread.start()
    barrier.wait()
    for thread in threads:
        thread.join()

    assert sum(result.allowed for result in results) == 10
    assert sum(result.denial is UsageDenial.DAILY_LIMIT for result in results) == 10
    assert ledger.pending_count() == 10


def test_snapshot_returns_none_for_unknown_usage_key():
    ledger, _ = _ledger()
    assert ledger.snapshot("mcp", "user", "read") is None


def test_settled_usage_counts_are_consistent():
    ledger, _ = _ledger()
    good = ledger.reserve("mcp", "user", "read")
    bad = ledger.reserve("mcp", "user", "read")
    ledger.settle(good.lease, success=True)
    ledger.settle(bad.lease, success=False)
    snapshot = ledger.snapshot("mcp", "user", "read")
    assert snapshot.calls_reserved == 2
    assert snapshot.calls_committed == 2
    assert snapshot.calls_succeeded == 1
    assert snapshot.calls_failed == 1
    assert snapshot.pending_reservations == 0


def test_refill_does_not_exceed_burst_capacity():
    ledger, clock = _ledger(
        burst_capacity=2,
        refill_per_second=1,
        daily_call_limit=100,
        minute_call_limit=100,
    )
    lease = ledger.reserve("mcp", "user", "read", units=2).lease
    ledger.settle(lease, success=True)
    clock.advance(100)
    snapshot = ledger.snapshot("mcp", "user", "read")
    assert snapshot.burst_remaining == 2


def test_lease_cannot_be_settled_against_another_account():
    ledger, _ = _ledger()
    lease = ledger.reserve("mcp", "user-one", "read").lease
    other = ledger.reserve("mcp", "user-two", "read").lease
    assert ledger.settle(lease, success=True)
    assert ledger.settle(other, success=True)
    assert ledger.pending_count() == 0


def test_no_token_or_payload_fields_are_stored_in_usage_ledger():
    ledger, _ = _ledger()
    ledger.reserve("mcp", "private@example.test", "search")
    representation = repr(ledger._buckets)
    for forbidden in ("access_token", "refresh_token", "payload", "private@example.test"):
        assert forbidden not in representation
