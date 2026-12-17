# -*- coding: utf-8 -*-
"""اختبارات حد المعدل (pytest)."""

import pytest

from modules.core.loky_link_rate_limit import SlidingRateLimiter


def test_allows_within_limit():
    lim = SlidingRateLimiter(max_hits=3, window_seconds=10, block_seconds=5)
    for i in range(3):
        ok, retry = lim.allow("dev1", now=float(i))
        assert ok and retry == 0.0
    ok, retry = lim.allow("dev1", now=3.0)
    assert not ok
    assert retry == 5.0


def test_window_slides():
    lim = SlidingRateLimiter(max_hits=2, window_seconds=10, block_seconds=0)
    assert lim.allow("k", now=0.0)[0]
    assert lim.allow("k", now=1.0)[0]
    assert not lim.allow("k", now=2.0)[0]
    # النافذة انزلقت: الطلبات القديمة خرجت
    assert lim.allow("k", now=11.0)[0]
    assert lim.hits_in_window("k", now=11.0) == 1


def test_block_until_expiry():
    lim = SlidingRateLimiter(max_hits=1, window_seconds=10, block_seconds=20)
    lim.allow("k", now=0.0)
    ok, retry = lim.allow("k", now=1.0)
    assert not ok and retry == 19.0
    ok, retry = lim.allow("k", now=25.0)
    assert ok and retry == 0.0


def test_keys_independent():
    lim = SlidingRateLimiter(max_hits=1, window_seconds=10, block_seconds=10)
    assert lim.allow("a", now=0.0)[0]
    assert not lim.allow("a", now=1.0)[0]
    assert lim.allow("b", now=1.0)[0]


def test_empty_key_rejected():
    lim = SlidingRateLimiter()
    with pytest.raises(ValueError):
        lim.allow("")


def test_invalid_config():
    with pytest.raises(ValueError):
        SlidingRateLimiter(max_hits=0)
    with pytest.raises(ValueError):
        SlidingRateLimiter(window_seconds=0)
    with pytest.raises(ValueError):
        SlidingRateLimiter(block_seconds=-1)


def test_reset_and_count():
    lim = SlidingRateLimiter(max_hits=5, window_seconds=10, block_seconds=0)
    lim.allow("k", now=0.0)
    lim.allow("k", now=1.0)
    assert lim.hits_in_window("k", now=2.0) == 2
    assert lim.reset("k") is True
    assert lim.reset("k") is False
    assert lim.hits_in_window("k", now=2.0) == 0
    assert lim.active_keys() == 0
