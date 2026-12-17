"""اختبارات luna_stats_basic — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stats_basic import (
    iqr,
    mean,
    median,
    min_max,
    mode,
    outliers_iqr,
    quantile,
    range_of,
    stdev,
    summarize,
    variance,
    z_scores,
)


def test_mean():
    assert mean([1, 2, 3, 4]) == 2.5
    assert mean([5]) == 5
    try:
        mean([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_median_odd_even():
    assert median([3, 1, 2]) == 2
    assert median([4, 1, 3, 2]) == 2.5
    assert median([10]) == 10


def test_mode_single_and_tie():
    assert mode([1, 2, 2, 3]) == 2
    assert mode([2, 1, 1, 2]) == 1
    assert mode([7]) == 7


def test_variance_population_vs_sample():
    data = [2, 4, 4, 4, 5, 5, 7, 9]
    assert variance(data) == 4.0
    assert abs(variance(data, sample=True) - 32.0 / 7.0) < 1e-9


def test_stdev_matches_variance_sqrt():
    data = [1, 2, 3, 4, 5]
    assert abs(stdev(data) - variance(data) ** 0.5) < 1e-12


def test_min_max_range():
    assert min_max([3, -1, 7]) == (-1, 7)
    assert range_of([3, -1, 7]) == 8


def test_quantile_edges_and_middle():
    data = [1, 2, 3, 4]
    assert quantile(data, 0) == 1
    assert quantile(data, 1) == 4
    assert quantile(data, 0.5) == 2.5
    assert quantile([10, 20, 30], 0.25) == 15


def test_quantile_invalid_q():
    try:
        quantile([1], 1.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_iqr():
    data = list(range(1, 9))
    assert iqr(data) == 3.0


def test_z_scores_standardized():
    zs = z_scores([1, 2, 3])
    assert abs(sum(zs)) < 1e-9
    assert zs[0] < 0 < zs[2]


def test_z_scores_zero_stdev_raises():
    try:
        z_scores([5, 5, 5])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_outliers_iqr():
    data = [1, 2, 3, 4, 5, 100]
    assert outliers_iqr(data) == [100]
    assert outliers_iqr([1, 2, 3, 4, 5]) == []


def test_summarize_keys():
    summary = summarize([1, 2, 2, 3, 4])
    for key in ["n", "mean", "median", "mode", "min", "max", "range", "variance", "stdev", "q1", "q3", "iqr"]:
        assert key in summary
    assert summary["n"] == 5
    assert summary["min"] == 1
    assert summary["max"] == 4
