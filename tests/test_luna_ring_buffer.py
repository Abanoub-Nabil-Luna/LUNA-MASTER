"""اختبارات المخزن الحلقي: استبدال الأقدم، نطاقات، ومسح دقيق."""

import pytest

from modules.core.luna_ring_buffer import (
    RingBuffer,
    RingBufferError,
    RingEvent,
    render_buffer,
)


def _event(at_ms, message="حدث"):
    return RingEvent(at_ms=at_ms, message=message)


# -- الإدخال والاستبدال ---------------------------------------------------------

def test_capacity_and_oldest_replacement():
    buffer = RingBuffer(capacity=3)
    for index in range(5):
        buffer.append(_event(index, "حدث-{}".format(index)))
    assert len(buffer) == 3
    events = buffer.snapshot()
    assert [event.message for event in events] == ["حدث-2", "حدث-3", "حدث-4"]
    snapshot = buffer.metrics_snapshot()
    assert snapshot == {"accepted": 5, "replaced": 2, "cleared": 0, "current": 3}


def test_append_and_field_validation():
    buffer = RingBuffer(capacity=2)
    with pytest.raises(RingBufferError) as wrong_type:
        buffer.append("حدث")  # type: ignore[arg-type]
    assert wrong_type.value.code == "event_invalid"
    with pytest.raises(RingBufferError) as bad_time:
        _event(-1)
    assert bad_time.value.code == "time_invalid"
    with pytest.raises(RingBufferError) as bad_capacity:
        RingBuffer(capacity=0)
    assert bad_capacity.value.code == "capacity_invalid"


# -- القراءة ------------------------------------------------------------------

def test_snapshot_limit_latest_kept_ascending():
    buffer = RingBuffer(capacity=5)
    for index in range(4):
        buffer.append(_event(index))
    latest_two = buffer.snapshot(limit=2)
    assert [event.at_ms for event in latest_two] == [2, 3]
    with pytest.raises(RingBufferError) as bad_limit:
        buffer.snapshot(limit=-1)
    assert bad_limit.value.code == "limit_invalid"


def test_events_between_inclusive_exclusive():
    buffer = RingBuffer(capacity=10)
    for index in range(0, 100, 10):
        buffer.append(_event(index))
    window = buffer.events_between(10, 30)
    assert [event.at_ms for event in window] == [10, 20]
    with pytest.raises(RingBufferError) as inverted:
        buffer.events_between(50, 10)
    assert inverted.value.code == "range_inverted"


# -- المسح والعدادات ------------------------------------------------------------

def test_clear_before_exact_count():
    buffer = RingBuffer(capacity=10)
    for index in range(5):
        buffer.append(_event(index * 10))
    removed = buffer.clear_before(20)
    assert removed == 2
    assert [event.at_ms for event in buffer.snapshot()] == [20, 30, 40]
    assert buffer.clear_before(0) == 0
    snapshot = buffer.metrics_snapshot()
    assert snapshot["cleared"] == 2


def test_fill_fraction_reduced():
    buffer = RingBuffer(capacity=4)
    buffer.append(_event(1))
    assert buffer.fill_fraction() == (1, 4)
    buffer.append(_event(2))
    assert buffer.fill_fraction() == (1, 2)


# -- العرض الحتمي -------------------------------------------------------------

def test_render_buffer_deterministic_arabic():
    buffer = RingBuffer(capacity=2)
    buffer.append(_event(5, "أول"))
    buffer.append(_event(6, "ثانٍ"))
    once = render_buffer(buffer)
    assert once == render_buffer(buffer)
    assert once.startswith("المخزن الحلقي — حي: 2 | امتلاء: 1/1 | مقبول: 2 | مستبدل: 0")
    assert "- [5] أول" in once
    limited = render_buffer(buffer, limit=1)
    assert "- [6] ثانٍ" in limited and "- [5] أول" not in limited
    with pytest.raises(RingBufferError):
        render_buffer("nope")  # type: ignore[arg-type]
