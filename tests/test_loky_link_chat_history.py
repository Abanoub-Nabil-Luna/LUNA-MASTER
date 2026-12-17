# -*- coding: utf-8 -*-
"""اختبارات تقسيم سجل المحادثات — pytest محلي خالص."""

from modules.core.loky_link_chat_history import ChatHistoryPager


def _msgs(n):
    return [{"id": i, "ts": i * 10, "text": "م" + str(i)} for i in range(n)]


def test_pages_ordered():
    p = ChatHistoryPager(_msgs(120), 50)
    first = p.page(0)
    assert first["pages"] == 3
    assert first["total"] == 120
    assert first["items"][0]["id"] == 0
    assert first["has_prev"] is False
    assert first["has_next"] is True


def test_navigation():
    p = ChatHistoryPager(_msgs(120), 50)
    second = p.next()
    assert second["page"] == 1
    assert second["items"][0]["id"] == 50
    last = p.next()
    assert last["page"] == 2
    assert last["has_next"] is False
    assert p.next() is None
    back = p.prev()
    assert back["page"] == 1


def test_page_size_clamped():
    p = ChatHistoryPager(_msgs(10), 500)
    assert p.page_size == 200
    p2 = ChatHistoryPager(_msgs(10), 0)
    assert p2.page_size == 50
    p3 = ChatHistoryPager([], 10)
    assert p3.pages == 1
    assert p3.page()["items"] == []


def test_jump_to_message():
    p = ChatHistoryPager(_msgs(120), 50)
    page = p.jump_to_message(77)
    assert page["page"] == 1
    assert any(m["id"] == 77 for m in page["items"])
    missing = p.jump_to_message("ghost")
    assert missing["page"] == 0


def test_out_of_range_clamped():
    p = ChatHistoryPager(_msgs(60), 50)
    assert p.page(99)["page"] == 1
    assert p.page(-5)["page"] == 0
