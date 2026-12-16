# -*- coding: utf-8 -*-
"""Tests for explicit connection health probes, rate limits and circuit breaks."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from modules.integration.connection_health import (
    CircuitBreaker,
    CircuitState,
    ConnectionHealthMonitor,
    HealthError,
    HealthPolicy,
    HealthStatus,
    ProbeResult,
    ProbeStatus,
    SlidingWindowLimiter,
)
from modules.integration.veio_connectors import ConnectionManager


class _Clock:
    def __init__(self, value=0.0):
        self.value = float(value)

    def __call__(self):
        return self.value

    def advance(self, amount):
        self.value += amount


def _manager(*accounts):
    manager = ConnectionManager()
    for provider, account in accounts or (("mcp", "demo"),):
        manager.connect(
            provider=provider,
            account=account,
            scopes=("read",),
            token_ref="",
        )
    return manager


def _wall_clock():
    return lambda: datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)


def test_health_policy_defaults_are_bounded():
    policy = HealthPolicy()
    assert policy.timeout_seconds == 12
    assert policy.failure_threshold == 3
    assert policy.max_records <= 1000


@pytest.mark.parametrize(
    "kwargs",
    [
        {"timeout_seconds": 0},
        {"timeout_seconds": 1000},
        {"timeout_seconds": True},
        {"degraded_latency_ms": -1},
        {"unhealthy_latency_ms": 100},
        {"failure_threshold": 0},
        {"failure_threshold": True},
        {"failure_threshold": 21},
        {"circuit_cooldown_seconds": 0},
        {"max_provider_checks_per_minute": 0},
        {"max_provider_checks_per_minute": True},
        {"max_records": 1001},
    ],
)
def test_health_policy_rejects_invalid_limits(kwargs):
    with pytest.raises(HealthError):
        HealthPolicy(**kwargs)


def test_probe_result_rejects_invalid_metadata():
    with pytest.raises(HealthError):
        ProbeResult(status="ok")
    with pytest.raises(HealthError):
        ProbeResult(status=ProbeStatus.OK, retry_after_seconds=float("nan"))
    with pytest.raises(HealthError):
        ProbeResult(status=ProbeStatus.OK, tool_count=-1)
    with pytest.raises(HealthError):
        ProbeResult(status=ProbeStatus.OK, server_version="x" * 101)


def test_circuit_breaker_opens_after_configured_failure_threshold():
    clock = _Clock()
    breaker = CircuitBreaker(
        failure_threshold=2, cooldown_seconds=5, monotonic=clock
    )
    assert breaker.state() is CircuitState.CLOSED
    assert breaker.allow_probe() is True
    breaker.record_failure("first failure")
    assert breaker.state() is CircuitState.CLOSED
    breaker.record_failure("second failure")
    assert breaker.state() is CircuitState.OPEN
    assert breaker.allow_probe() is False
    assert breaker.snapshot()["cooldown_remaining"] == 5


def test_circuit_breaker_allows_one_half_open_probe_after_cooldown():
    clock = _Clock(10)
    breaker = CircuitBreaker(
        failure_threshold=1, cooldown_seconds=3, monotonic=clock
    )
    breaker.record_failure("provider unavailable")
    assert breaker.state() is CircuitState.OPEN
    clock.advance(3)
    assert breaker.state() is CircuitState.HALF_OPEN
    assert breaker.allow_probe() is True
    assert breaker.allow_probe() is False
    breaker.record_success()
    assert breaker.state() is CircuitState.CLOSED
    assert breaker.snapshot()["consecutive_failures"] == 0


def test_half_open_failure_reopens_the_circuit():
    clock = _Clock()
    breaker = CircuitBreaker(
        failure_threshold=4, cooldown_seconds=2, monotonic=clock
    )
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()
    breaker.record_failure()
    assert breaker.state() is CircuitState.OPEN
    clock.advance(2)
    assert breaker.allow_probe() is True
    breaker.record_failure("still unavailable")
    assert breaker.state() is CircuitState.OPEN


def test_circuit_breaker_reset_clears_all_state():
    breaker = CircuitBreaker(failure_threshold=1, cooldown_seconds=5)
    breaker.record_failure("failure")
    assert breaker.state() is CircuitState.OPEN
    breaker.reset()
    assert breaker.state() is CircuitState.CLOSED
    assert breaker.snapshot()["consecutive_failures"] == 0


def test_sliding_window_limiter_enforces_limit_and_expiry():
    clock = _Clock()
    limiter = SlidingWindowLimiter(2, 10, monotonic=clock)
    assert limiter.acquire()
    assert limiter.acquire()
    assert limiter.acquire() is False
    clock.advance(10.1)
    assert limiter.acquire()
    assert limiter.count() == 1


@pytest.mark.parametrize(
    "args",
    [
        (0, 10),
        (601, 10),
        (2, 0),
        (2, 4000),
        (True, 10),
    ],
)
def test_sliding_window_limiter_rejects_invalid_limits(args):
    with pytest.raises(HealthError):
        SlidingWindowLimiter(*args)


def test_monitor_requires_connection_manager():
    with pytest.raises(HealthError, match="ConnectionManager"):
        ConnectionHealthMonitor(None)


def test_monitor_startup_does_not_probe_network_or_read_connections():
    class NoReadManager:
        def get(self, *args):
            raise AssertionError("constructor must not inspect saved connections")

    monitor = ConnectionHealthMonitor(NoReadManager())
    assert monitor.list() == []


def test_healthy_probe_records_latency_tool_count_and_version(tmp_path):
    manager = _manager()
    monitor = ConnectionHealthMonitor(manager, wall_clock=_wall_clock())
    seen = []

    def probe(connection, timeout):
        seen.append((connection["provider"], connection["account"], timeout))
        return ProbeResult(
            status=ProbeStatus.OK,
            tool_count=12,
            server_version="2.1",
        )

    result = monitor.check("mcp", "demo", probe)
    assert result.status is HealthStatus.HEALTHY
    assert result.total_checks == 1
    assert result.total_successes == 1
    assert result.consecutive_failures == 0
    assert result.tool_count == 12
    assert result.server_version == "2.1"
    assert result.checked_at == "2026-12-16T12:00:00+00:00"
    assert seen == [("mcp", "demo", 12.0)]


def test_probe_receives_only_connection_metadata_not_raw_tokens():
    manager = ConnectionManager()
    manager.connect(
        provider="mcp", account="demo", scopes=("read",), token_ref=""
    )
    monitor = ConnectionHealthMonitor(manager)
    observed = []

    def probe(connection, timeout):
        observed.append(connection)
        return True

    monitor.check("mcp", "demo", probe)
    assert observed
    assert "access_token" not in repr(observed).lower()
    assert "refresh_token" not in repr(observed).lower()


def test_disconnected_account_is_not_probed():
    manager = ConnectionManager()
    monitor = ConnectionHealthMonitor(manager)
    called = []
    result = monitor.check("mcp", "missing", lambda *_: called.append(True))
    assert result.status is HealthStatus.DISCONNECTED
    assert called == []
    assert result.total_checks == 0


@pytest.mark.parametrize(
    "probe_status,expected",
    [
        (ProbeStatus.OK, HealthStatus.HEALTHY),
        (ProbeStatus.SLOW, HealthStatus.DEGRADED),
        (ProbeStatus.UNAUTHORIZED, HealthStatus.UNHEALTHY),
        (ProbeStatus.FORBIDDEN, HealthStatus.UNHEALTHY),
        (ProbeStatus.RATE_LIMITED, HealthStatus.RATE_LIMITED),
        (ProbeStatus.TIMEOUT, HealthStatus.DEGRADED),
        (ProbeStatus.UNAVAILABLE, HealthStatus.DEGRADED),
        (ProbeStatus.MISCONFIGURED, HealthStatus.UNHEALTHY),
        (ProbeStatus.ERROR, HealthStatus.CHECK_ERROR),
    ],
)
def test_probe_status_maps_to_safe_health_state(probe_status, expected):
    monitor = ConnectionHealthMonitor(_manager())
    result = monitor.check(
        "mcp", "demo", lambda *_: ProbeResult(status=probe_status)
    )
    assert result.status is expected


def test_latency_thresholds_mark_slow_and_unhealthy_responses():
    clock = _Clock()
    manager = _manager()
    monitor = ConnectionHealthMonitor(
        manager,
        monotonic=clock,
        wall_clock=_wall_clock(),
        policy=HealthPolicy(
            degraded_latency_ms=100,
            unhealthy_latency_ms=1000,
        ),
    )

    def slow_probe(connection, timeout):
        clock.advance(0.2)
        return ProbeResult(status=ProbeStatus.OK)

    degraded = monitor.check("mcp", "demo", slow_probe)
    assert degraded.status is HealthStatus.DEGRADED

    def very_slow_probe(connection, timeout):
        clock.advance(1.2)
        return ProbeResult(status=ProbeStatus.OK)

    unhealthy = monitor.check("mcp", "demo", very_slow_probe)
    assert unhealthy.status is HealthStatus.UNHEALTHY


def test_probe_exception_is_sanitized_and_recorded():
    secret = "ghp_" + "A" * 32
    monitor = ConnectionHealthMonitor(_manager())

    def fail(*_args):
        raise RuntimeError("provider rejected token " + secret)

    result = monitor.check("mcp", "demo", fail)
    assert result.status is HealthStatus.CHECK_ERROR
    assert secret not in result.last_error
    assert result.consecutive_failures == 1


def test_invalid_probe_payload_fails_closed_as_check_error():
    monitor = ConnectionHealthMonitor(_manager())
    result = monitor.check("mcp", "demo", lambda *_: object())
    assert result.status is HealthStatus.CHECK_ERROR
    assert result.last_error


def test_rate_limit_is_applied_per_provider_and_force_bypasses_it():
    monitor = ConnectionHealthMonitor(
        _manager(("mcp", "one"), ("mcp", "two")),
        policy=HealthPolicy(max_provider_checks_per_minute=1),
    )
    first = monitor.check("mcp", "one", lambda *_: True)
    second = monitor.check("mcp", "two", lambda *_: True)
    third = monitor.check("mcp", "two", lambda *_: True, force=True)
    assert first.status is HealthStatus.HEALTHY
    assert second.status is HealthStatus.RATE_LIMITED
    assert third.status is HealthStatus.HEALTHY


def test_circuit_breaker_blocks_repeated_provider_failures():
    monitor = ConnectionHealthMonitor(
        _manager(),
        policy=HealthPolicy(failure_threshold=2, circuit_cooldown_seconds=5),
    )
    called = []

    def fail(*_args):
        called.append(True)
        return ProbeResult(status=ProbeStatus.UNAVAILABLE)

    monitor.check("mcp", "demo", fail)
    monitor.check("mcp", "demo", fail)
    blocked = monitor.check("mcp", "demo", fail)
    assert blocked.status is HealthStatus.CIRCUIT_OPEN
    assert len(called) == 2
    assert blocked.circuit_state is CircuitState.OPEN


def test_circuit_breaker_recovers_after_cooldown_and_successful_probe():
    clock = _Clock()
    monitor = ConnectionHealthMonitor(
        _manager(),
        monotonic=clock,
        policy=HealthPolicy(failure_threshold=1, circuit_cooldown_seconds=2),
    )
    monitor.check(
        "mcp", "demo",
        lambda *_: ProbeResult(status=ProbeStatus.UNAVAILABLE),
    )
    assert monitor.circuit("mcp", "demo")["state"] == CircuitState.OPEN.value
    clock.advance(2)
    recovered = monitor.check("mcp", "demo", lambda *_: True)
    assert recovered.status is HealthStatus.HEALTHY
    assert recovered.circuit_state is CircuitState.CLOSED


def test_forced_probe_does_not_override_an_open_circuit_before_cooldown():
    monitor = ConnectionHealthMonitor(
        _manager(),
        policy=HealthPolicy(failure_threshold=1, circuit_cooldown_seconds=30),
    )
    monitor.check("mcp", "demo", lambda *_: False)
    called = []
    result = monitor.check("mcp", "demo", lambda *_: called.append(True), force=True)
    assert result.status is HealthStatus.CIRCUIT_OPEN
    assert called == []


def test_batch_checks_deduplicate_and_preserve_input_order():
    monitor = ConnectionHealthMonitor(
        _manager(("mcp", "one"), ("mcp", "two"))
    )
    seen = []

    def factory(provider, account):
        return lambda *_: seen.append((provider, account)) or True

    result = monitor.check_many(
        [("mcp", "one"), ("mcp", "two"), ("mcp", "one")],
        factory,
    )
    assert [row.account for row in result] == ["one", "two"]
    assert seen == [("mcp", "one"), ("mcp", "two")]


def test_batch_checks_enforce_size_limit():
    monitor = ConnectionHealthMonitor(_manager())
    rows = [("mcp", f"account-{index}") for index in range(51)]
    with pytest.raises(HealthError, match="batch exceeds"):
        monitor.check_many(rows, lambda *_: lambda *_args: True)


def test_batch_checks_reject_malformed_rows():
    monitor = ConnectionHealthMonitor(_manager())
    with pytest.raises(HealthError, match="pair"):
        monitor.check_many([("mcp",)], lambda *_: lambda *_args: True)


def test_list_filters_by_provider_and_get_returns_immutable_snapshot():
    monitor = ConnectionHealthMonitor(
        _manager(("mcp", "one"), ("slack", "team"))
    )
    monitor.check("mcp", "one", lambda *_: True)
    monitor.check("slack", "team", lambda *_: False)
    assert [row.provider for row in monitor.list()] == ["mcp", "slack"]
    assert [row.account for row in monitor.list("mcp")] == ["one"]
    snapshot = monitor.get("mcp", "one")
    assert snapshot.status is HealthStatus.HEALTHY
    with pytest.raises((AttributeError, TypeError)):
        snapshot.status = HealthStatus.UNHEALTHY


def test_reset_clears_health_state_without_revoking_connection():
    manager = _manager()
    monitor = ConnectionHealthMonitor(manager)
    monitor.check("mcp", "demo", lambda *_: True)
    assert monitor.reset("mcp", "demo") is True
    assert monitor.get("mcp", "demo") is None
    assert manager.get("mcp", "demo") is not None


def test_audit_does_not_include_account_name_or_probe_message():
    secret_account = "private-user@example.test"
    manager = _manager(("mcp", secret_account))
    audit = []
    monitor = ConnectionHealthMonitor(manager, audit=lambda action, payload: audit.append((action, payload)))
    monitor.check("mcp", secret_account, lambda *_: ProbeResult(
        status=ProbeStatus.UNAUTHORIZED,
        message="account secret rejected",
    ))
    assert audit
    assert secret_account not in repr(audit)
    assert "account secret" not in repr(audit)


@pytest.mark.parametrize("provider,account", [
    ("", "user"), ("x" * 49, "user"), ("mcp", ""), ("mcp", "x\nbad"),
    (None, "user"), ("mcp", None),
])
def test_invalid_health_identity_is_rejected(provider, account):
    monitor = ConnectionHealthMonitor(_manager())
    with pytest.raises(HealthError):
        monitor.check(provider, account, lambda *_: True)


def test_force_parameter_must_be_boolean():
    monitor = ConnectionHealthMonitor(_manager())
    with pytest.raises(HealthError, match="force"):
        monitor.check("mcp", "demo", lambda *_: True, force="yes")


def test_health_records_are_bounded():
    accounts = tuple(("mcp", f"demo-{i}") for i in range(3))
    monitor = ConnectionHealthMonitor(
        _manager(*accounts),
        policy=HealthPolicy(max_records=2),
    )
    monitor.check("mcp", "demo-0", lambda *_: True)
    monitor.check("mcp", "demo-1", lambda *_: True)
    with pytest.raises(HealthError, match="capacity"):
        monitor.check("mcp", "demo-2", lambda *_: True)


def test_health_account_locks_are_released_after_last_probe_user():
    monitor = ConnectionHealthMonitor(_manager())
    monitor.check("mcp", "demo", lambda *_: True)
    assert monitor._account_locks == {}


def test_health_reset_keeps_connection_and_releases_temporary_lock():
    manager = _manager()
    monitor = ConnectionHealthMonitor(manager)
    monitor.check("mcp", "demo", lambda *_: True)

    assert monitor.reset("mcp", "demo") is True
    assert monitor._account_locks == {}
    assert monitor.get("mcp", "demo") is None
    assert manager.get("mcp", "demo") is not None


def test_health_batch_consumes_at_most_limit_plus_one_generator_items():
    monitor = ConnectionHealthMonitor(_manager())
    consumed = []
    probes = []

    def accounts():
        for index in range(1000000):
            consumed.append(index)
            yield ("mcp", f"user-{index}")

    with pytest.raises(HealthError, match="batch exceeds"):
        monitor.check_many(
            accounts(),
            lambda *_: lambda *_args: probes.append(True) or True,
        )

    assert len(consumed) == 51
    assert probes == []


def test_health_state_and_circuit_maps_remain_bounded_at_capacity():
    manager = _manager(
        *tuple(("mcp", f"user-{index}") for index in range(3))
    )
    monitor = ConnectionHealthMonitor(
        manager,
        policy=HealthPolicy(max_records=2),
    )
    monitor.check("mcp", "user-0", lambda *_: True)
    monitor.check("mcp", "user-1", lambda *_: True)
    # Existing healthy records are retained rather than silently discarded.
    with pytest.raises(HealthError, match="capacity"):
        monitor.check("mcp", "user-2", lambda *_: True)
    assert len(monitor._records) <= 2
    assert len(monitor._breakers) <= 2
