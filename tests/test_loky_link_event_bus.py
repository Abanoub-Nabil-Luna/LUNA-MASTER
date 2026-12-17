# -*- coding: utf-8 -*-
"""اختبارات ناقل الأحداث (pytest)."""

import pytest

from modules.core.loky_link_event_bus import CHANNELS, LocalEventBus


def test_subscribe_publish_poll():
    bus = LocalEventBus()
    sid = bus.subscribe(["sync", "attachments"])
    ev = bus.publish("sync", "started", "n=10")
    assert ev is not None and ev.seq > 0
    bus.publish("attachments", "uploaded", "a.png")
    bus.publish("errors", "boom", "x")  # غير مشترك به
    events = bus.poll(sid)
    assert [e.channel for e in events] == ["sync", "attachments"]
    assert bus.poll(sid) == []  # فرغ بعد السحب


def test_unknown_channel_rejected():
    bus = LocalEventBus()
    assert bus.publish("hacker", "x") is None


def test_payload_limit():
    bus = LocalEventBus()
    assert bus.publish("sync", "k", "x" * 1024) is not None
    assert bus.publish("sync", "k", "x" * 1025) is None


def test_empty_kind_rejected():
    assert LocalEventBus().publish("sync", "") is None


def test_log_cap():
    bus = LocalEventBus(max_log=5)
    for i in range(8):
        bus.publish("sync", "tick", str(i))
    recent = bus.recent(limit=10)
    assert len(recent) == 5
    assert recent[0].payload == "3"  # الأقدم قُص


def test_recent_filter():
    bus = LocalEventBus()
    bus.publish("sync", "a")
    bus.publish("errors", "b")
    assert all(e.channel == "errors" for e in bus.recent(channel="errors"))
    assert bus.recent(limit=0) == []


def test_sub_buffer_cap():
    bus = LocalEventBus()
    sid = bus.subscribe(["sync"], max_buffer=3)
    for i in range(5):
        bus.publish("sync", "t", str(i))
    events = bus.poll(sid)
    assert [e.payload for e in events] == ["2", "3", "4"]


def test_unsubscribe_stops_delivery():
    bus = LocalEventBus()
    sid = bus.subscribe(["sync"])
    assert bus.unsubscribe(sid) is True
    assert bus.unsubscribe(sid) is False
    bus.publish("sync", "x")
    assert bus.poll(sid) == []
    assert bus.sub_count() == 0


def test_bad_subscribe():
    with pytest.raises(ValueError):
        LocalEventBus().subscribe(["not_a_channel"])
    with pytest.raises(ValueError):
        LocalEventBus().subscribe(["sync"], max_buffer=0)
    assert CHANNELS == {"sync", "attachments", "presence", "errors"}
