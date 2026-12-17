# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لفهرس الرسائل المثبتة."""
import pytest

from modules.core.loky_link_message_pin import MessagePinIndex


def test_order_newest_first_and_repin():
    idx = MessagePinIndex()
    idx.pin("c1", "m1", "أولى", 100)
    idx.pin("c1", "m2", "ثانية", 200)
    idx.pin("c1", "m1", "أولى", 300)
    assert [p.message_id for p in idx.pinned("c1")] == ["m1", "m2"]


def test_cap_evicts_oldest():
    idx = MessagePinIndex(max_per_conversation=2)
    idx.pin("c1", "m1", "أ", 1)
    idx.pin("c1", "m2", "ب", 2)
    ev = idx.pin("c1", "m3", "ج", 3)
    assert ev is not None and ev.message_id == "m1"
    assert idx.is_pinned("c1", "m3")
    assert not idx.is_pinned("c1", "m1")


def test_snippet_flattens_and_caps():
    idx = MessagePinIndex(snippet_cap=15)
    p = idx.pin("c1", "m1", "نص  بأسطر\nوزائدة   ومسافات، وطويل جدًا للاقتصاد", 0)
    assert p is not None
    assert len(p.snippet) <= 15
    assert p.snippet.endswith("…")
    assert "\n" not in p.snippet


def test_unpin_and_clear():
    idx = MessagePinIndex()
    idx.pin("c1", "m1", "أ", 0)
    idx.pin("c1", "m2", "ب", 0)
    assert idx.unpin("c1", "m1") is True
    assert idx.unpin("c1", "m1") is False
    assert idx.clear("c1") == 1
    assert idx.pinned("c1") == []
    assert idx.total() == 0


def test_separate_conversations():
    idx = MessagePinIndex()
    idx.pin("c1", "m1", "أ", 0)
    idx.pin("c2", "m2", "ب", 0)
    assert len(idx.pinned("c1")) == 1
    assert len(idx.pinned("c2")) == 1
    assert idx.total() == 2


def test_validation():
    idx = MessagePinIndex()
    with pytest.raises(ValueError):
        idx.pin("", "m", "نص", 0)
    with pytest.raises(ValueError):
        idx.pin("c", "m", "نص", -1)
    with pytest.raises(ValueError):
        MessagePinIndex(max_per_conversation=0)
    with pytest.raises(ValueError):
        MessagePinIndex(snippet_cap=5)
