# -*- coding: utf-8 -*-
"""اختبارات مؤشر الكتابة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_typing_indicator import (
    TypingIndicator,
    TypingIndicatorError,
)


def test_start_stop():
    t = TypingIndicator(ttl_ms=5000)
    assert t.start("c1", 0) is True
    assert t.start("c1", 100) is False  # نشط أصلًا
    assert t.is_typing("c1", 100) is True
    assert t.stop("c1") is True
    assert t.stop("c1") is False
    assert t.is_typing("c1", 200) is False


def test_auto_expiry():
    t = TypingIndicator(ttl_ms=5000)
    t.start("c1", 0)
    assert t.is_typing("c1", 4_999) is True
    assert t.is_typing("c1", 5_000) is False  # انتهت المهلة
    assert t.remaining_ms("c1", 4_999) == 1
    assert t.remaining_ms("ghost", 0) is None


def test_validation_and_limits():
    t = TypingIndicator()
    with pytest.raises(TypingIndicatorError):
        t.start("", 0)
    with pytest.raises(TypingIndicatorError):
        t.start("x" * 65, 0)
    with pytest.raises(TypingIndicatorError):
        TypingIndicator(ttl_ms=500)
    t2 = TypingIndicator(ttl_ms=1000)
    for i in range(100):
        t2.start("c" + str(i), i)
    with pytest.raises(TypingIndicatorError):
        t2.start("c100", 1000)


def test_counts():
    t = TypingIndicator(ttl_ms=1000)
    t.start("a", 0)
    t.start("b", 0)
    assert t.active_count(500) == 2
    assert t.active_count(2000) == 0
