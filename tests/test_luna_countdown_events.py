"""اختبارات luna_countdown_events — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_countdown_events import (
    EventCounter,
    countdown_steps,
    first_repeated,
    frequency_map,
    tick_ladder,
    unique_ordered,
)


def test_event_counter():
    counter = EventCounter()
    counter.record("click")
    counter.record("click")
    counter.record("hover")
    assert counter.count_of("click") == 2
    assert counter.distinct() == 2
    assert counter.total() == 3
    assert counter.most_common(1) == [("click", 2)]


def test_countdown():
    assert countdown_steps(3) == [3, 2, 1, "LIFT OFF"]
    assert countdown_steps(0) == ["LIFT OFF"]
    try:
        countdown_steps(-1)
        assert False
    except ValueError:
        pass


def test_tick_ladder():
    assert tick_ladder(1, 5) == [1, 2, 3, 4, 5]
    assert tick_ladder(5, 1, -2) == [5, 3, 1]
    assert tick_ladder(3, 3) == [3]
    try:
        tick_ladder(1, 5, 0)
        assert False
    except ValueError:
        pass


def test_frequency():
    assert frequency_map(["a", "b", "a"]) == {"a": 2, "b": 1}
    assert frequency_map([]) == {}


def test_unique_repeated():
    assert unique_ordered([1, 2, 1, 3]) == [1, 2, 3]
    assert first_repeated([1, 2, 2]) == 2
    assert first_repeated([1, 2]) is None
