# -*- coding: utf-8 -*-
"""اختبارات بحث الرسائل — pytest محلي خالص."""

from modules.core.loky_link_message_search import (
    count_matches,
    highlight,
    search_messages,
)


def _msgs():
    return [
        {"id": 1, "text": "مرحبًا بكم في التطبيق"},
        {"id": 2, "text": "Hello World"},
        {"id": 3, "text": "مرحبًا مجددًا"},
        {"id": 4, "text": ""},
    ]


def test_all_terms_required():
    res = search_messages(_msgs(), "مرحبًا بكم")
    assert [r["id"] for r in res] == [1]


def test_casefold_latin():
    res = search_messages(_msgs(), "hello world")
    assert [r["id"] for r in res] == [2]
    res2 = search_messages(_msgs(), "HELLO")
    assert [r["id"] for r in res2] == [2]


def test_empty_and_limit():
    assert search_messages(_msgs(), "") == []
    assert search_messages(_msgs(), "مرحبًا", limit=0) == []
    res = search_messages(_msgs(), "مرحبًا", limit=1)
    assert len(res) == 1


def test_highlight_marks_first_occurrence():
    out = highlight("مرحبًا بكم مرحبًا", "مرحبًا")
    assert out == "[مرحبًا] بكم مرحبًا"
    assert highlight("", "x") is None
    assert highlight("نص", "") is None
    assert highlight("نص", "غير موجود") is None


def test_count_matches():
    assert count_matches(_msgs(), "مرحبًا") == 2
    assert count_matches(_msgs(), "") == 0
