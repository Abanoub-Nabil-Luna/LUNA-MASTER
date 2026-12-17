# -*- coding: utf-8 -*-
"""اختبارات خطة الدفعات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_batch_plan import (
    BatchPlanError,
    batch_of,
    build_batches,
    total_items,
)


def _items(n):
    return [{"id": i, "priority": "normal", "ts": i} for i in range(n)]


def test_basic_batching():
    bs = build_batches(_items(45), 20)
    assert [b["count"] for b in bs] == [20, 20, 5]
    assert bs[0]["batch_id"] == "b0000"
    assert bs[2]["ids"] == [40, 41, 42, 43, 44]


def test_priority_ordering():
    items = [
        {"id": "a", "priority": "low", "ts": 1},
        {"id": "b", "priority": "urgent", "ts": 9},
        {"id": "c", "priority": "normal", "ts": 5},
        {"id": "d", "priority": "weird", "ts": 2},  # يعامل normal
    ]
    bs = build_batches(items, 10)
    assert bs[0]["ids"] == ["b", "c", "d", "a"]


def test_validation():
    with pytest.raises(BatchPlanError):
        build_batches([{"priority": "normal"}])  # بلا معرف
    with pytest.raises(BatchPlanError):
        build_batches(_items(3), 0)
    with pytest.raises(BatchPlanError):
        build_batches(_items(3), 101)
    assert build_batches([], 20) == []


def test_lookup_and_total():
    bs = build_batches(_items(45), 20)
    assert batch_of(bs, 25) == "b0001"
    assert batch_of(bs, 999) == ""
    assert total_items(bs) == 45
