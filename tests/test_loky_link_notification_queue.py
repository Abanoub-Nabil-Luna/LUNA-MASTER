# -*- coding: utf-8 -*-
"""اختبارات طابور الإشعارات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_notification_queue import NotificationQueue


def test_priority_order():
    q = NotificationQueue()
    q.push("n1", "عادي", "normal")
    q.push("n2", "عاجل", "urgent")
    q.push("n3", "منخفض", "low")
    drained = q.drain(3)
    assert [d["id"] for d in drained] == ["n2", "n1", "n3"]
    assert q.pending() == 0


def test_group_merge():
    q = NotificationQueue()
    q.push("n1", "رسالة من أحمد", "normal", group_key="conv-a")
    q.push("n2", "رسالة من أحمد", "normal", group_key="conv-a")
    merged = q.push("n3", "رسالة من أحمد", "normal", group_key="conv-a")
    assert merged["count"] == 3
    assert q.pending() == 1  # إشعار واحد مدمج
    drained = q.drain(5)
    assert drained[0]["count"] == 3


def test_capacity_drops_lowest():
    q = NotificationQueue(3)
    q.push("a", "عاجل", "urgent")
    q.push("b", "عادي", "normal")
    q.push("c", "منخفض", "low")
    q.push("d", "عادي2", "normal")  # يسقط c الأدنى
    assert q.pending() == 3
    ids = {d["id"] for d in q.drain(10)}
    assert ids == {"a", "b", "d"}


def test_drain_limit_and_clear():
    q = NotificationQueue()
    for i in range(5):
        q.push("n" + str(i), "عنوان")
    got = q.drain(2)
    assert len(got) == 2
    assert q.pending() == 3
    assert q.drain(0) == []
    q.clear()
    assert q.pending() == 0


def test_capacity_validation():
    with pytest.raises(ValueError):
        NotificationQueue(0)
    with pytest.raises(ValueError):
        NotificationQueue(501)
    q = NotificationQueue()
    item = q.push("x", "ع" * 300)  # يُقص العنوان
    assert len(item["title"]) == 100
