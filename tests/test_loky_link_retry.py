# -*- coding: utf-8 -*-
"""اختبارات جدولة إعادة المحاولة (pytest)."""

import pytest

from modules.core.loky_link_retry import RetryScheduler, _deterministic_noise


def test_exponential_with_cap():
    s = RetryScheduler(base_seconds=30, max_attempts=10, max_delay=600)
    t1 = s.schedule("a", 0.0)
    assert t1 is not None and 30 <= t1 <= 37.5
    t2 = s.schedule("a", t1)
    assert t2 is not None and 60 <= t2 - t1 <= 75.1
    # عند الفشل الخامس: 30*16=480، السادس 960 يقص لـ600
    t5 = 0.0
    for _ in range(3):
        t5 = s.schedule("a", t5)
    t6 = s.schedule("a", t5)
    assert t6 is not None and t6 - t5 <= 600 * 1.26


def test_deterministic_noise_range():
    for key in ["a", "b", "item-123", "x" * 50]:
        n = _deterministic_noise(key)
        assert 0.0 <= n <= 0.25
    assert _deterministic_noise("a") == _deterministic_noise("a")


def test_abandon_after_max():
    s = RetryScheduler(base_seconds=10, max_attempts=3)
    t = 0.0
    assert s.schedule("a", t) is not None
    t = s.schedule("a", t)
    assert t is not None
    assert s.schedule("a", t) is None  # المحاولة الثالثة فشلت: إهدار
    assert s.abandoned() == ["a"]
    assert s.pending_count() == 0
    assert s.attempts_of("a") == 0


def test_success_removes():
    s = RetryScheduler()
    s.schedule("a", 0.0)
    assert s.succeed("a") is True
    assert s.succeed("a") is False
    assert s.attempts_of("a") == 0


def test_due_filter():
    s = RetryScheduler(base_seconds=100, max_attempts=10)
    s.schedule("a", 0.0)   # مستحق ~100
    s.schedule("b", 50.0)  # مستحق ~150
    due50 = s.due(100.0)
    assert "a" in due50 and "b" not in due50
    due200 = s.due(200.0)
    assert set(due200) == {"a", "b"}


def test_validation():
    with pytest.raises(ValueError):
        RetryScheduler(base_seconds=0)
    with pytest.raises(ValueError):
        RetryScheduler(max_attempts=0)
    with pytest.raises(ValueError):
        RetryScheduler(base_seconds=100, max_delay=50)
    with pytest.raises(ValueError):
        RetryScheduler().schedule("", 0.0)


def test_reset():
    s = RetryScheduler()
    s.schedule("a", 0.0)
    s.schedule("b", 0.0)
    s.schedule("b", 1.0)
    s.schedule("b", 2.0)  # يُهجر
    s.reset()
    assert s.pending_count() == 0 and s.abandoned() == []
