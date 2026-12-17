# -*- coding: utf-8 -*-
"""اختبارات سياسة الاحتفاظ — pytest محلي خالص."""

from modules.core.loky_link_retention import enforce, expired, summary

DAY = 86_400


def _items(now):
    return [
        {"id": "old1", "ts": now - 40 * DAY},
        {"id": "old2", "ts": now - 35 * DAY, "pinned": True},
        {"id": "mid", "ts": now - 10 * DAY},
        {"id": "new", "ts": now - DAY},
    ]


def test_expired_list():
    now = 1_000_000
    ids = [i["id"] for i in expired(_items(now), now, 30)]
    assert ids == ["old1"]  # old2 مثبتة فلا تُحسب


def test_enforce_removes_only_expired():
    now = 1_000_000
    alive, removed = enforce(_items(now), now, 30)
    assert removed == 1
    assert [i["id"] for i in alive] == ["old2", "mid", "new"]


def test_enforce_max_keep_prefers_recent_and_pinned():
    now = 1_000_000
    items = [{"id": "p", "ts": now - 100 * DAY, "pinned": True}]
    items += [{"id": "n" + str(i), "ts": now - i * DAY} for i in range(10)]
    alive, removed = enforce(items, now, 30, max_keep=5)
    assert removed == 6
    assert len(alive) == 5
    assert alive[0]["id"] == "p"
    ids = {i["id"] for i in alive}
    assert "n0" in ids and "n4" in ids
    assert "n9" not in ids


def test_summary():
    now = 1_000_000
    s = summary(_items(now), now, 30)
    assert s == {"total": 4, "expired": 1, "pinned": 1}
