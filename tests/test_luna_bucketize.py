"""اختبارات luna_bucketize — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bucketize import (
    age_groups,
    by_bins,
    by_key,
    by_predicate,
    count_by_key,
    largest_bucket,
    quantile_bins,
    sizes,
)


def test_by_bins_basic():
    buckets = by_bins([1, 2, 3, 7, 9], [0, 5, 10])
    assert buckets["0"] == [1, 2, 3]
    assert buckets["1"] == [7, 9]


def test_by_bins_upper_edge_inclusive_last():
    buckets = by_bins([10], [0, 5, 10])
    assert buckets["1"] == [10]


def test_by_bins_out_of_range():
    buckets = by_bins([-1, 11], [0, 5, 10])
    assert buckets["_out"] == [-1, 11]


def test_by_bins_custom_labels():
    buckets = by_bins([1, 6], [0, 5, 10], labels=["low", "high"])
    assert buckets["low"] == [1]
    assert buckets["high"] == [6]


def test_by_bins_invalid_bounds():
    try:
        by_bins([1], [0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_age_groups():
    groups = age_groups([5, 15, 25, 45, 70])
    assert groups["طفل"] == [5]
    assert groups["مراهق"] == [15]
    assert groups["شاب"] == [25]
    assert groups["بالغ"] == [45]
    assert groups["كبير"] == [70]


def test_by_key():
    pairs = [("a", 1), ("b", 2), ("a", 3)]
    assert by_key(pairs) == {"a": [1, 3], "b": [2]}


def test_count_by_key():
    pairs = [("a", 1), ("a", 2), ("b", 3)]
    assert count_by_key(pairs) == {"a": 2, "b": 1}


def test_by_predicate():
    buckets = by_predicate(
        [1, 5, 10, 20],
        [("small", lambda v: v < 5), ("big", lambda v: v >= 10)],
    )
    assert buckets["small"] == [1]
    assert buckets["big"] == [10, 20]
    assert buckets["_other"] == [5]


def test_by_predicate_plain_funcs():
    buckets = by_predicate([2, 12], [lambda v: v < 10, lambda v: v >= 10])
    assert buckets["group0"] == [2]
    assert buckets["group1"] == [12]


def test_quantile_bins_fourths():
    buckets = quantile_bins(list(range(1, 9)), k=4)
    total = sum(len(v) for v in buckets.values())
    assert total == 8
    assert len(buckets) == 4


def test_quantile_bins_invalid_k():
    try:
        quantile_bins([1, 2], k=1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sizes_sorted():
    buckets = {"b": [1, 2], "a": [1]}
    assert sizes(buckets) == {"a": 1, "b": 2}


def test_largest_bucket():
    name, size = largest_bucket({"a": [1], "b": [1, 2, 3]})
    assert name == "b" and size == 3
    assert largest_bucket({}) == (None, 0)
