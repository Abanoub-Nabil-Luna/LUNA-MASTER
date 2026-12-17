"""اختبارات luna_percentile — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_percentile import (
    box_stats,
    cumulative_distribution,
    deciles,
    percentile,
    quartiles,
    rank_of,
    trimmed_mean,
    winsorize,
)


def test_percentile_edges():
    data = [10, 20, 30, 40]
    assert percentile(data, 0) == 10
    assert percentile(data, 100) == 40


def test_percentile_linear_middle():
    assert percentile([10, 20, 30, 40], 50) == 25
    assert percentile([10, 20, 30], 25) == 15


def test_percentile_methods():
    data = [10, 20, 30, 40]
    assert percentile(data, 30, "nearest") == 20
    assert percentile(data, 30, "lower") == 10
    assert percentile(data, 30, "higher") == 20
    assert percentile(data, 30, "midpoint") == 15


def test_percentile_invalid():
    try:
        percentile([1], -1)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        percentile([1], 50, "bogus")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_percentile_single_value():
    assert percentile([42], 7) == 42


def test_rank_of_methods():
    data = [10, 20, 20, 30]
    assert rank_of(data, 20, "min") == 50.0
    assert rank_of(data, 20, "max") == 75.0
    assert rank_of(data, 20, "mean") == 62.5


def test_rank_missing_raises():
    try:
        rank_of([1, 2], 9)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_quartiles_and_deciles():
    q1, med, q3 = quartiles([1, 2, 3, 4, 5, 6, 7, 8])
    assert q1 == 2.5
    assert med == 4.5
    assert q3 == 6.5
    d = deciles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    assert len(d) == 9
    assert d[4] == 5.5


def test_box_stats():
    stats = box_stats([1, 2, 3, 4, 5])
    assert stats["min"] == 1
    assert stats["median"] == 3
    assert stats["max"] == 5


def test_winsorize():
    data = [1, 2, 3, 4, 5, 1000]
    clipped = winsorize(data, 10, 90)
    assert max(clipped) < 1000
    assert min(clipped) >= 2


def test_trimmed_mean():
    data = [1, 2, 3, 4, 100]
    assert trimmed_mean(data, 20) == 3.0
    assert trimmed_mean([5], 0) == 5


def test_trimmed_invalid():
    try:
        trimmed_mean([1, 2], 60)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_cumulative_distribution():
    cdf = cumulative_distribution([1, 2, 2, 3])
    mapping = dict(cdf)
    assert mapping[1] == 25.0
    assert mapping[2] == 75.0
    assert mapping[3] == 100.0
