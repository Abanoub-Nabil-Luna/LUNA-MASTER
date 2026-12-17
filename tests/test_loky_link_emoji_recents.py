# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لسجل الإيموجي الحديثة."""
import pytest

from modules.core.loky_link_emoji_recents import EmojiRecentsLedger


def test_order_and_cap():
    e = EmojiRecentsLedger(recents_cap=3)
    e.on_picked("😀")
    e.on_picked("❤️")
    e.on_picked("😂")
    e.on_picked("😀")
    assert e.recents() == ["😀", "😂", "❤️"]
    e.on_picked("🙏")
    assert e.recents() == ["🙏", "😀", "😂"]


def test_usage_counter():
    e = EmojiRecentsLedger()
    e.on_picked("😀")
    e.on_picked("😀")
    e.on_picked("❤️")
    assert e.usage_of("😀") == 2
    assert e.usage_of("❤️") == 1
    assert e.usage_of("😡") == 0


def test_invalid_emoji_rejected():
    e = EmojiRecentsLedger(max_len=4)
    with pytest.raises(ValueError):
        e.on_picked("   ")
    with pytest.raises(ValueError):
        e.on_picked("طويلة جدًا هنا")


def test_minus_recents():
    e = EmojiRecentsLedger()
    e.on_picked("😀")
    assert e.full_set_minus_recents(["😀", "😢", "😡"]) == ["😢", "😡"]
    assert e.full_set_minus_recents([]) == []


def test_clear_returns_count():
    e = EmojiRecentsLedger()
    e.on_picked("😀")
    e.on_picked("❤️")
    assert e.clear() == 2
    assert e.recents() == []


def test_validation():
    with pytest.raises(ValueError):
        EmojiRecentsLedger(recents_cap=0)
    with pytest.raises(ValueError):
        EmojiRecentsLedger(recents_cap=99)
    with pytest.raises(ValueError):
        EmojiRecentsLedger(max_len=0)
