"""اختبارات luna_backoff_jitter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_backoff_jitter import (
    backoff_sequence,
    decorrelated_jitter,
    equal_jitter,
    exponential_delay,
    full_jitter,
    jittered_sequence,
    retry_plan,
    should_retry,
)


def test_exponential_growth():
    seq = backoff_sequence(5, base=1, factor=2)
    assert seq == [1.0, 2.0, 4.0, 8.0, 16.0]


def test_exponential_capped():
    assert exponential_delay(10, base=1, factor=2, max_delay=5) == 5.0


def test_exponential_first_attempt_base():
    assert exponential_delay(1, base=0.5) == 0.5


def test_exponential_bad_attempt():
    try:
        exponential_delay(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_full_jitter_bounds():
    for _ in range(20):
        d = full_jitter(4.0)
        assert 0 <= d <= 4.0


def test_equal_jitter_midpoint():
    for _ in range(20):
        d = equal_jitter(4.0)
        assert 2.0 <= d <= 4.0


def test_jitter_negative_rejected():
    for fn in (full_jitter, equal_jitter):
        try:
            fn(-1)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_decorrelated_bounds():
    d = decorrelated_jitter(prev_delay=2.0, base=1.0, cap=6.0)
    assert 1.0 <= d <= 6.0


def test_jittered_sequence_deterministic():
    a = jittered_sequence(4, seed=7)
    b = jittered_sequence(4, seed=7)
    assert a == b
    assert all(d >= 0 for d in a)


def test_jittered_sequence_mode_invalid():
    try:
        jittered_sequence(3, mode="chaos")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_should_retry():
    assert should_retry(1, 3) is True
    assert should_retry(3, 3) is False


def test_should_retry_invalid():
    try:
        should_retry(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_retry_plan_totals():
    plan = retry_plan(3, base=1, factor=2)
    assert plan["delays"] == [1.0, 2.0, 4.0]
    assert plan["cumulative"] == [1.0, 3.0, 7.0]


def test_retry_plan_min_attempts():
    try:
        retry_plan(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
