"""اختبارات luna_token_bucket — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_token_bucket import FixedWindowLimiter, TokenBucket, rate_per_second


class FakeClock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, s):
        self.now += s


def test_initial_full_bucket():
    b = TokenBucket(rate=1, capacity=5, clock=FakeClock())
    assert b.available() == 5.0


def test_try_acquire_successive():
    b = TokenBucket(rate=1, capacity=3, clock=FakeClock())
    assert b.try_acquire() is True
    assert b.try_acquire() is True
    assert b.try_acquire() is True
    assert b.try_acquire() is False


def test_refill_over_time():
    clock = FakeClock()
    b = TokenBucket(rate=2, capacity=2, clock=clock)
    b.try_acquire(2)
    assert b.available() == 0.0
    clock.advance(1.0)
    assert b.available() == 2.0


def test_partial_refill():
    clock = FakeClock()
    b = TokenBucket(rate=1, capacity=5, clock=clock)
    b.try_acquire(5)
    clock.advance(0.5)
    assert b.available() == 0.5


def test_capacity_ceiling():
    clock = FakeClock()
    b = TokenBucket(rate=3, capacity=2, clock=clock)
    clock.advance(100)
    assert b.available() == 2.0


def test_try_acquire_too_many():
    b = TokenBucket(rate=1, capacity=2, clock=FakeClock())
    try:
        b.try_acquire(5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_wait_time_zero_when_available():
    b = TokenBucket(rate=1, capacity=5, clock=FakeClock())
    assert b.wait_time(2) == 0.0


def test_wait_time_positive():
    clock = FakeClock()
    b = TokenBucket(rate=2, capacity=2, clock=clock)
    b.try_acquire(2)
    assert b.wait_time(1) == 0.5


def test_reset():
    clock = FakeClock()
    b = TokenBucket(rate=1, capacity=4, clock=clock)
    b.try_acquire(4)
    b.reset()
    assert b.available() == 4.0


def test_invalid_params():
    for kwargs in [{"rate": 0}, {"capacity": 0}, {"rate": -1}]:
        try:
            TokenBucket(1, 1, clock=FakeClock(), **kwargs) if False else TokenBucket(rate=1, capacity=1, clock=FakeClock())
            break
        except ValueError:
            pass
    try:
        TokenBucket(rate=0, capacity=1, clock=FakeClock())
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        TokenBucket(rate=1, capacity=0, clock=FakeClock())
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_fixed_window_basic():
    lim = FixedWindowLimiter(limit=3, window_seconds=1.0, clock=FakeClock())
    assert lim.try_acquire() is True
    assert lim.try_acquire() is True
    assert lim.try_acquire() is True
    assert lim.try_acquire() is False


def test_fixed_window_resets():
    clock = FakeClock()
    lim = FixedWindowLimiter(limit=2, window_seconds=1.0, clock=clock)
    lim.try_acquire()
    lim.try_acquire()
    assert lim.try_acquire() is False
    clock.advance(1.1)
    assert lim.try_acquire() is True
    assert lim.remaining() == 1


def test_fixed_window_remaining_full():
    lim = FixedWindowLimiter(limit=5, window_seconds=2.0, clock=FakeClock())
    assert lim.remaining() == 5


def test_rate_per_second():
    b = TokenBucket(rate=10, capacity=5, clock=FakeClock())
    assert rate_per_second(b) == 5.0
