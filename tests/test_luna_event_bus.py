"""اختبارات luna_event_bus — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_event_bus import EventBus, collect_events


def test_exact_subscription():
    bus = EventBus()
    got = []
    bus.subscribe("user.created", lambda n, p: got.append((n, p)))
    delivered = bus.publish("user.created", {"id": 1})
    assert delivered == ["user.created"]
    assert got == [("user.created", {"id": 1})]


def test_star_wildcard():
    bus = EventBus()
    got = []
    bus.subscribe("*", lambda n, p: got.append(n))
    bus.publish("a.b")
    bus.publish("x")
    assert got == ["a.b", "x"]


def test_prefix_wildcard():
    bus = EventBus()
    got = []
    bus.subscribe("app.*", lambda n, p: got.append(n))
    bus.publish("app.start")
    bus.publish("web.start")
    assert got == ["app.start"]


def test_suffix_wildcard():
    bus = EventBus()
    got = []
    bus.subscribe("*.error", lambda n, p: got.append(n))
    bus.publish("db.error")
    bus.publish("db.warning")
    assert got == ["db.error"]


def test_no_match_no_delivery():
    bus = EventBus()
    got = []
    bus.subscribe("a.b", lambda n, p: got.append(n))
    bus.publish("a.c")
    assert got == []


def test_unsubscribe():
    bus = EventBus()
    got = []
    idx = bus.subscribe("e", lambda n, p: got.append(n))
    bus.unsubscribe(idx)
    bus.publish("e")
    assert got == []
    assert bus.active_count() == 0


def test_unsubscribe_bad_index():
    try:
        EventBus().unsubscribe(5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_subscribe_non_callable():
    try:
        EventBus().subscribe("e", "not-callable")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_publish_empty_name():
    try:
        EventBus().publish("  ")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_history():
    bus, _ = collect_events()
    bus.publish("x", 1)
    bus.publish("y", 2)
    bus.publish("x", 3)
    assert len(bus.history()) == 3
    assert len(bus.history("x")) == 2
    bus.clear_history()
    assert bus.history() == []


def test_multiple_subscribers_all_deliver():
    bus = EventBus()
    a, b = [], []
    bus.subscribe("e", lambda n, p: a.append(1))
    bus.subscribe("e", lambda n, p: b.append(1))
    delivered = bus.publish("e")
    assert len(delivered) == 2
    assert a == [1] and b == [1]


def test_collect_events_helper():
    bus, collected = collect_events()
    bus.publish("ping", "p1")
    bus.publish("pong")
    assert collected == [("ping", "p1"), ("pong", None)]
