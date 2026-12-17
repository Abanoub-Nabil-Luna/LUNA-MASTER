"""اختبارات luna_debounce_throttle — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_debounce_throttle import (
    Debouncer,
    RateStat,
    Throttle,
    debounce_predicate,
    throttle_schedule,
)


class FakeClock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, s):
        self.now += s


def test_debouncer_first_accepts():
    d = Debouncer(window=1.0, clock=FakeClock())
    assert d.should_fire() is True


def test_debouncer_window_rejects():
    clock = FakeClock()
    d = Debouncer(window=1.0, clock=clock)
    d.should_fire()
    clock.advance(0.5)
    assert d.should_fire() is False


def test_debouncer_after_window_accepts():
    clock = FakeClock()
    d = Debouncer(window=1.0, clock=clock)
    d.should_fire()
    clock.advance(1.1)
    assert d.should_fire() is True


def test_time_until_ready():
    clock = FakeClock()
    d = Debouncer(window=2.0, clock=clock)
    assert d.time_until_ready() == 0.0
    d.should_fire()
    clock.advance(0.5)
    assert d.time_until_ready() == 1.5


def test_debouncer_reset():
    clock = FakeClock()
    d = Debouncer(window=10, clock=clock)
    d.should_fire()
    d.reset()
    assert d.should_fire() is True


def test_debouncer_bad_window():
    try:
        Debouncer(window=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_throttle_alternates():
    clock = FakeClock()
    t = Throttle(min_interval=1.0, clock=clock)
    assert t.allow() is True
    assert t.allow() is False
    clock.advance(1.0)
    assert t.allow() is True


def test_throttle_counts_drops():
    clock = FakeClock()
    t = Throttle(min_interval=10.0, clock=clock)
    t.allow()
    t.allow()
    t.allow()
    assert t.drop_count() == 2


def test_throttle_bad_interval():
    try:
        Throttle(min_interval=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_debounce_predicate():
    times = [0.0, 0.5, 1.5, 2.0, 3.0]
    out = debounce_predicate(times, window=1.0)
    assert out == [True, False, True, False, True]


def test_throttle_schedule_pushes():
    out = throttle_schedule([0.0, 0.2, 0.4], min_interval=1.0)
    assert out == [0.0, 1.0, 2.0]


def test_rate_stat_counts_window():
    clock = FakeClock()
    rs = RateStat(window=2.0, clock=clock)
    rs.record()
    clock.advance(1)
    rs.record()
    assert rs.count() == 2
    clock.advance(1.5)
    assert rs.count() == 1


def test_rate_stat_per_second():
    clock = FakeClock()
    rs = RateStat(window=2.0, clock=clock)
    rs.record()
    rs.record()
    assert rs.rate_per_second() == 1.0
