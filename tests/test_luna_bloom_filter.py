"""اختبارات luna_bloom_filter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bloom_filter import BloomFilter, optimal_params, false_positive_estimate


def test_add_and_might_contain():
    bf = BloomFilter(100, 0.01)
    bf.add("apple")
    bf.add("banana")
    assert bf.might_contain("apple") is True
    assert bf.might_contain("banana") is True


def test_definitely_not_for_missing():
    bf = BloomFilter(1000, 0.001)
    bf.add("x")
    bf.add("y")
    assert bf.definitely_not("zzzz-not-added") is True


def test_len_counts_adds():
    bf = BloomFilter(100, 0.05)
    bf.add("a")
    bf.add("a")
    bf.add("b")
    assert len(bf) == 3


def test_capacity_validation():
    for bad_capacity in [0, -5]:
        try:
            BloomFilter(bad_capacity)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_error_rate_validation():
    for bad_rate in [0, 1, 1.5]:
        try:
            BloomFilter(10, bad_rate)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_current_error_rate_empty():
    bf = BloomFilter(100, 0.01)
    assert bf.current_error_rate() == 0.0


def test_current_error_rate_grows():
    bf = BloomFilter(50, 0.05)
    for i in range(50):
        bf.add("item-" + str(i))
    assert bf.current_error_rate() > 0.0
    assert bf.current_error_rate() < 0.5


def test_estimated_fill():
    bf = BloomFilter(1000, 0.01)
    bf.add("only-one")
    assert 0 < bf.estimated_fill() < 0.1


def test_optimal_params():
    m, k = optimal_params(1000, 0.01)
    assert m > 1000
    assert k >= 1


def test_optimal_params_invalid():
    for args in [(0, 0.01), (100, 1.0), (100, 0)]:
        try:
            optimal_params(*args)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_false_positive_estimate_bounded():
    bf = BloomFilter(2000, 0.01)
    for i in range(1000):
        bf.add("known-" + str(i))
    probes = ["unknown-" + str(i) for i in range(200)]
    rate = false_positive_estimate(bf, probes)
    assert rate < 0.15


def test_no_false_negatives():
    bf = BloomFilter(500, 0.02)
    items = ["w" + str(i) for i in range(100)]
    for w in items:
        bf.add(w)
    assert all(bf.might_contain(w) for w in items)
