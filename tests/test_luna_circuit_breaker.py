"""اختبارات luna_circuit_breaker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_circuit_breaker import (
    CLOSED,
    HALF_OPEN,
    OPEN,
    CircuitBreaker,
    RetryPolicy,
)


class FakeClock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, s):
        self.now += s


def test_starts_closed():
    cb = CircuitBreaker(clock=FakeClock())
    assert cb.state == CLOSED
    assert cb.allow() is True


def test_opens_after_threshold():
    clock = FakeClock()
    cb = CircuitBreaker(failure_threshold=3, clock=clock)
    for _ in range(3):
        cb.record_failure()
    assert cb.state == OPEN
    assert cb.allow() is False


def test_rejects_when_open():
    cb = CircuitBreaker(failure_threshold=1, clock=FakeClock())
    cb.record_failure()
    before = cb.stats()["rejects"]
    assert cb.allow() is False
    assert cb.stats()["rejects"] == before + 1


def test_half_open_after_recovery():
    clock = FakeClock()
    cb = CircuitBreaker(failure_threshold=2, recovery_seconds=10, clock=clock)
    cb.record_failure()
    cb.record_failure()
    clock.advance(11)
    assert cb.allow() is True
    assert cb.state == HALF_OPEN


def test_half_open_closes_after_successes():
    clock = FakeClock()
    cb = CircuitBreaker(failure_threshold=1, recovery_seconds=1, clock=clock)
    cb.record_failure()
    clock.advance(2)
    cb.allow()
    cb.record_success()
    cb.record_success()
    assert cb.state == CLOSED


def test_half_open_failure_reopens():
    clock = FakeClock()
    cb = CircuitBreaker(failure_threshold=1, recovery_seconds=1, clock=clock)
    cb.record_failure()
    clock.advance(2)
    cb.allow()
    cb.record_failure()
    assert cb.state == OPEN


def test_call_success_passthrough():
    cb = CircuitBreaker(clock=FakeClock())
    assert cb.call(lambda x: x * 2, 5) == 10


def test_call_failure_propagates_and_counts():
    cb = CircuitBreaker(failure_threshold=2, clock=FakeClock())

    def boom():
        raise ValueError("x")

    for _ in range(2):
        try:
            cb.call(boom)
        except ValueError:
            pass
    assert cb.state == OPEN


def test_call_rejected_when_open():
    cb = CircuitBreaker(failure_threshold=1, clock=FakeClock())
    cb.record_failure()
    try:
        cb.call(lambda: 1)
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass


def test_reset():
    cb = CircuitBreaker(failure_threshold=1, clock=FakeClock())
    cb.record_failure()
    cb.reset()
    assert cb.state == CLOSED
    assert cb.stats()["failures"] == 0


def test_invalid_threshold():
    try:
        CircuitBreaker(failure_threshold=0, clock=FakeClock())
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_retry_success_first():
    policy = RetryPolicy(max_attempts=3, delay=0, retry_on=ValueError)
    result, attempt = policy.run(lambda: 7)
    assert result == 7 and attempt == 1


def test_retry_recovers_second():
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 2:
            raise ValueError("try again")
        return "ok"

    result, attempt = RetryPolicy(max_attempts=3, delay=0).run(flaky)
    assert result == "ok" and attempt == 2


def test_retry_exhausted():
    def always_fails():
        raise ValueError("no")

    try:
        RetryPolicy(max_attempts=2, delay=0).run(always_fails)
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
