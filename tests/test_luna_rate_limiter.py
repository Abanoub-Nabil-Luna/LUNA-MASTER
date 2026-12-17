"""اختبارات luna_rate_limiter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rate_limiter import FixedWindowLimiter, TokenBucket


def test_fixed_window_allows_limit():
    limiter = FixedWindowLimiter(3, 60, now=0)
    assert limiter.allow("k") is True
    assert limiter.allow("k") is True
    assert limiter.allow("k") is True
    assert limiter.allow("k") is False


def test_fixed_window_separate_keys():
    limiter = FixedWindowLimiter(1, 60, now=0)
    assert limiter.allow("a") is True
    assert limiter.allow("b") is True
    assert limiter.allow("a") is False


def test_fixed_window_window_rollover():
    limiter = FixedWindowLimiter(2, 10, now=0)
    assert limiter.allow("k") is True
    assert limiter.allow("k") is True
    assert limiter.allow("k") is False
    assert limiter.allow("k", now=15) is True


def test_fixed_window_backwards_time():
    limiter = FixedWindowLimiter(2, 10, now=50)
    try:
        limiter.allow("k", now=10)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_fixed_window_remaining_and_usage():
    limiter = FixedWindowLimiter(5, 60, now=0)
    limiter.allow("k")
    limiter.allow("k")
    assert limiter.usage("k") == 2
    assert limiter.remaining("k") == 3


def test_fixed_window_reset():
    limiter = FixedWindowLimiter(1, 60, now=0)
    limiter.allow("k")
    assert limiter.allow("k") is False
    limiter.reset_key("k")
    assert limiter.allow("k") is True


def test_fixed_window_reset_all():
    limiter = FixedWindowLimiter(1, 60, now=0)
    limiter.allow("a")
    limiter.allow("b")
    limiter.reset_all()
    assert limiter.usage("a") == 0
    assert limiter.usage("b") == 0


def test_fixed_window_bad_config():
    for args in ((0, 60), (3, 0)):
        try:
            FixedWindowLimiter(*args)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_token_bucket_initial_full():
    bucket = TokenBucket(10, 1, now=0)
    for _ in range(10):
        assert bucket.try_consume() is True
    assert bucket.try_consume() is False


def test_token_bucket_refill():
    bucket = TokenBucket(2, 1, now=0)
    bucket.try_consume(2)
    assert bucket.try_consume(now=0.5) is False
    assert bucket.try_consume(now=2) is True


def test_token_bucket_capacity_cap():
    bucket = TokenBucket(3, 10, now=0)
    bucket.try_consume(3)
    bucket.try_consume(0.1, now=100)
    assert bucket.available() <= 3


def test_token_bucket_partial():
    bucket = TokenBucket(5, 1, now=0)
    assert bucket.try_consume(2.5) is True
    assert bucket.available() == 2.5


def test_token_bucket_time_to_fill():
    bucket = TokenBucket(4, 2, now=0)
    bucket.try_consume(4)
    assert bucket.time_to_fill() == 2.0


def test_token_bucket_bad_amount():
    try:
        TokenBucket(1, 1).try_consume(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_token_bucket_bad_config():
    try:
        TokenBucket(0, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass
