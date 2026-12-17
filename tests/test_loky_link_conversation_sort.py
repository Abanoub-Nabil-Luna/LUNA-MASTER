# -*- coding: utf-8 -*-
"""اختبارات فرز المحادثات — pytest محلي خالص."""

from modules.core.loky_link_conversation_sort import (
    mark_read,
    pinned_ids,
    sort_conversations,
)


def _sample():
    return [
        {"id": "a", "last_ts": 100, "unread_count": 0, "pinned": False},
        {"id": "b", "last_ts": 300, "unread_count": 2, "pinned": False},
        {"id": "c", "last_ts": 200, "unread_count": 1, "pinned": True},
    ]


def test_recent_order():
    ids = [c["id"] for c in sort_conversations(_sample())]
    assert ids == ["b", "c", "a"]


def test_unread_first():
    ids = [c["id"] for c in sort_conversations(_sample(), "unread_first")]
    assert ids[0] in ("b", "c")
    assert "a" == ids[-1]


def test_pinned_first():
    ids = [c["id"] for c in sort_conversations(_sample(), "pinned_first")]
    assert ids == ["c", "b", "a"]


def test_unknown_mode_falls_back():
    ids = [c["id"] for c in sort_conversations(_sample(), "bogus")]
    assert ids == ["b", "c", "a"]


def test_bad_timestamp_treated_as_zero():
    convs = [{"id": "x", "last_ts": "abc", "unread_count": 0},
             {"id": "y", "last_ts": 5, "unread_count": 0}]
    ids = [c["id"] for c in sort_conversations(convs)]
    assert ids == ["y", "x"]


def test_mark_read_and_pinned():
    convs = _sample()
    assert mark_read(convs, "b") == 1
    assert mark_read(convs, "b") == 0
    assert mark_read(convs, "ghost") == 0
    assert pinned_ids(_sample()) == ["c"]
