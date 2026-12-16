"""اختبارات طبقة تحليل المجموعات (النظام 16): وصف، مدرجات، ارتباطات، مقارنات."""

import pytest

from modules.core.luna_group_analysis import (
    clean_numeric,
    compare_groups,
    describe,
    histogram,
    iqr_outliers,
    pearson,
    percentile,
    spearman,
)


def test_clean_numeric_rejects_bools_and_non_numerics():
    with pytest.raises(ValueError):
        clean_numeric([1, 2, True])
    with pytest.raises(ValueError):
        clean_numeric([1, "2"])
    with pytest.raises(ValueError):
        clean_numeric([1, None])
    with pytest.raises(ValueError):
        clean_numeric([float("nan")])
    with pytest.raises(ValueError):
        clean_numeric([float("inf")])


def test_clean_numeric_accepts_ints_and_floats():
    assert clean_numeric([1, 2.5, -3]) == [1.0, 2.5, -3.0]


def test_points_bound_is_enforced():
    with pytest.raises(ValueError):
        clean_numeric([0.0] * 100_001)


def test_percentile_basics():
    assert percentile([], 50) is None
    assert percentile([5.0], 50) == 5.0
    assert percentile([1, 2, 3, 4, 5], 25) == 2.0
    assert percentile([1, 2, 3, 4, 5], 75) == 4.0
    assert percentile([10, 20], 25) == 12.5
    with pytest.raises(ValueError):
        percentile([1], -1)


def test_describe_known_dataset():
    stats = describe([2, 4, 4, 4, 5, 5, 7, 9])
    assert stats["n"] == 8
    assert stats["mean"] == 5.0
    assert stats["min"] == 2 and stats["max"] == 9
    assert stats["stdev"] == pytest.approx(2.1381, abs=1e-3)
    assert stats["q1"] == 4.0
    assert stats["q3"] == 5.5
    assert stats["iqr"] == 1.5


def test_describe_empty_and_single():
    assert describe([]) == {"n": 0}
    single = describe([7])
    assert single["n"] == 1 and single["stdev"] is None


def test_iqr_outliers_planted_extreme():
    result = iqr_outliers([1, 2, 3, 4, 5, 6, 7, 8, 9, 100])
    assert result["high"] == [100]
    assert result["low"] == []
    assert result["note"] == "ok"


def test_iqr_outliers_needs_four_points():
    result = iqr_outliers([1, 2, 999])
    assert result["note"] == "need_at_least_4_points"


def test_histogram_counts_sum_to_n_and_last_bin_closes():
    result = histogram([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], bins=5)
    assert sum(result["counts"]) == 10
    assert result["n"] == 10
    assert len(result["edges"]) == 6
    assert result["edges"][0] == 1 and result["edges"][-1] == 10
    assert result["counts"][-1] == 2


def test_histogram_degenerate_range():
    result = histogram([5, 5, 5])
    assert result["edges"] == [5, 5]
    assert result["counts"] == [3]


def test_histogram_bounds_and_types():
    with pytest.raises(ValueError):
        histogram([1], bins=0)
    with pytest.raises(ValueError):
        histogram([1], bins=201)
    with pytest.raises(ValueError):
        histogram([1], bins=True)


def test_pearson_perfect_anti_and_zero():
    xs = [1, 2, 3, 4, 5]
    assert pearson(xs, [2, 4, 6, 8, 10]) == pytest.approx(1.0)
    assert pearson(xs, [10, 8, 6, 4, 2]) == pytest.approx(-1.0)
    assert pearson(xs, [1, 2, 1, 2, 1]) == pytest.approx(0.0)


def test_pearson_zero_variance_returns_none():
    assert pearson([1, 1, 1], [1, 2, 3]) is None


def test_pearson_length_mismatch_raises():
    with pytest.raises(ValueError):
        pearson([1, 2], [1, 2, 3])


def test_spearman_handles_ties_and_constant():
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [1, 2, 3, 5]) == pytest.approx(1.0)
    assert spearman([2, 2, 2, 2], [1, 2, 3, 4]) is None


def test_compare_groups_known_values():
    result = compare_groups([8, 9, 10, 11, 12], [2, 3, 4, 5, 6])
    assert result["mean_a"] == 10.0 and result["mean_b"] == 4.0
    assert result["diff"] == 6.0
    assert result["welch_t"] == pytest.approx(6.0, abs=1e-4)
    assert result["cohens_d"] == pytest.approx(3.7947, abs=1e-3)
    assert "no_p_values" in result["note"]


def test_compare_groups_requires_non_empty():
    with pytest.raises(ValueError):
        compare_groups([], [1])
    with pytest.raises(ValueError):
        compare_groups([1], [])


def test_compare_groups_single_member_groups_have_none_stats():
    result = compare_groups([5], [7])
    assert result["stdev_a"] is None
    assert result["welch_t"] is None
    assert result["cohens_d"] is None
    assert result["diff"] == -2.0

