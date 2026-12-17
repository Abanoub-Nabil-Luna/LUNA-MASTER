# -*- coding: utf-8 -*-
"""اختبارات دمج قوائم الرفيق (pytest)."""

import pytest

from modules.core.loky_link_merge import Item, MergeConflict, merge_items, summarize


def test_one_sided_items():
    server = [Item("a", {"title": "خادم"}, 10.0)]
    device = [Item("b", {"title": "رفيق"}, 5.0)]
    merged, decisions = merge_items(server, device)
    assert [i.item_id for i in merged] == ["a", "b"]
    assert any("من الخادم فقط" in d for d in decisions)
    assert any("من الرفيق فقط" in d for d in decisions)


def test_newer_wins_per_field():
    server = [Item("a", {"title": "قديم", "body": "ثابت"}, 10.0)]
    device = [Item("a", {"title": "جديد"}, 20.0)]
    merged, _ = merge_items(server, device)
    assert merged[0].fields == {"title": "جديد", "body": "ثابت"}
    assert merged[0].modified_at == 20.0


def test_server_newer_keeps_field():
    server = [Item("a", {"title": "خادم أحدث"}, 30.0)]
    device = [Item("a", {"title": "رفيق أقدم"}, 20.0)]
    merged, decisions = merge_items(server, device)
    assert merged[0].fields["title"] == "خادم أحدث"
    assert any("من الخادم (أحدث)" in d for d in decisions)


def test_equal_timestamp_conflict_raises():
    server = [Item("a", {"title": "س"}, 10.0)]
    device = [Item("a", {"title": "ر"}, 10.0)]
    with pytest.raises(MergeConflict):
        merge_items(server, device)


def test_equal_timestamp_same_value_ok():
    server = [Item("a", {"title": "نفس"}, 10.0)]
    device = [Item("a", {"title": "نفس"}, 10.0)]
    merged, _ = merge_items(server, device)
    assert merged[0].fields["title"] == "نفس"


def test_read_accumulates():
    server = [Item("a", {}, 10.0, read_locally=False)]
    device = [Item("a", {}, 20.0, read_locally=True)]
    merged, _ = merge_items(server, device)
    assert merged[0].read_locally is True


def test_duplicate_ids_rejected():
    with pytest.raises(ValueError):
        merge_items([Item("a", {}, 1.0), Item("a", {}, 2.0)], [])


def test_empty_merge():
    merged, decisions = merge_items([], [])
    assert merged == [] and decisions == []


def test_summarize():
    items = [
        Item("a", {}, 1.0, read_locally=True),
        Item("b", {}, 2.0, read_locally=False),
        Item("c", {}, 3.0, read_locally=True),
    ]
    assert summarize(items) == {"total": 3, "read": 2, "unread": 1}
