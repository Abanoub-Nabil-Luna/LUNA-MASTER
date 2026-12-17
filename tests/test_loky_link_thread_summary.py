# -*- coding: utf-8 -*-
"""اختبارات ملخص المحادثة (pytest)."""

import pytest

from modules.core.loky_link_thread_summary import RawMessage, sort_threads, summarize_thread


def test_empty_returns_none():
    assert summarize_thread([]) is None


def test_basic_summary():
    msgs = [
        RawMessage("أ", "مرحبا", 100.0),
        RawMessage("ب", "أهلا", 200.0, read=False),
        RawMessage("أ", "كيف الحال", 300.0, read=False),
    ]
    s = summarize_thread(msgs)
    assert s is not None
    assert s.last_text == "كيف الحال"
    assert s.last_mine is False
    assert s.unread_count == 2  # رسائل الطرف الآخر غير المقروءة فقط
    assert s.participants == ("أ", "ب")
    assert s.span_seconds == 200.0


def test_my_unread_not_counted():
    msgs = [RawMessage("أنا", "رسالتي", 100.0, read=False, mine=True)]
    s = summarize_thread(msgs)
    assert s is not None and s.unread_count == 0


def test_preview_truncated():
    long = "س" * 120
    s = summarize_thread([RawMessage("أ", long, 0.0)])
    assert s is not None
    assert len(s.last_text) == 81 and s.last_text.endswith("…")


def test_invalid_messages_dropped():
    msgs = [RawMessage("", "بلا مرسل", 0.0), RawMessage("أ", "", 1.0), RawMessage("أ", "سليم", 2.0)]
    s = summarize_thread(msgs)
    assert s is not None and s.last_text == "سليم" and s.participants == ("أ",)


def test_out_of_order_sorted():
    msgs = [RawMessage("أ", "الأحدث", 300.0), RawMessage("ب", "الأقدم", 100.0)]
    s = summarize_thread(msgs)
    assert s is not None and s.last_text == "الأحدث" and s.span_seconds == 200.0


def test_cap_enforced():
    with pytest.raises(ValueError):
        summarize_thread([RawMessage("أ", "نص", float(i)) for i in range(5_001)])


def test_sort_threads_unread_first():
    a = summarize_thread([RawMessage("أ", "نص", 100.0)])
    b = summarize_thread([RawMessage("ب", "نص", 50.0, read=False)])
    c = summarize_thread([RawMessage("ج", "نص", 200.0)])
    assert a is not None and b is not None and c is not None
    out = sort_threads([("a", a), ("b", b), ("c", c)])
    assert out == ["b", "c", "a"]
    # بلا أولوية غير المقروء: ترتيب زمني
    out2 = sort_threads([("a", a), ("b", b), ("c", c)], unread_first=False)
    assert out2 == ["c", "a", "b"]
