# -*- coding: utf-8 -*-
"""اختبارات سياسات التراجع — pytest محلي خالص."""

import pytest

from modules.core.loky_link_backoff_policies import (
    BackoffError,
    compare_strategies,
    delay_ms,
    recommend,
)


def test_fixed_and_linear():
    assert delay_ms("fixed", 1) == 1000
    assert delay_ms("fixed", 10) == 1000
    assert delay_ms("linear", 1) == 1000
    assert delay_ms("linear", 3) == 3000


def test_exponential_and_fibonacci():
    assert delay_ms("exponential", 1) == 1000
    assert delay_ms("exponential", 3) == 4000
    assert delay_ms("fibonacci", 1) == 1000
    assert delay_ms("fibonacci", 4) == 3000  # فيب(4)=3


def test_cap_and_validation():
    assert delay_ms("exponential", 10, max_ms=5000) == 5000
    with pytest.raises(BackoffError):
        delay_ms("bogus", 1)
    with pytest.raises(BackoffError):
        delay_ms("fixed", 0)
    with pytest.raises(BackoffError):
        delay_ms("fixed", 51)
    with pytest.raises(BackoffError):
        delay_ms("fixed", 1, base_ms=50)
    with pytest.raises(BackoffError):
        delay_ms("fixed", 1, base_ms=2000, max_ms=1000)


def test_compare_and_recommend():
    c = compare_strategies(2)
    assert c["fixed"] == 1000 and c["linear"] == 2000
    assert c["exponential"] == 2000 and c["fibonacci"] == 1000
    assert len(c) == 4
    assert recommend(0.05) == "fixed"
    assert recommend(0.2) == "linear"
    assert recommend(0.5) == "exponential"
    assert recommend(0.9) == "fibonacci"
    with pytest.raises(BackoffError):
        recommend(1.5)
    with pytest.raises(BackoffError):
        recommend(-0.1)
