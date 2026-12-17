"""اختبارات luna_quartiles — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_quartiles import (
        boxplot_stats,
        deciles,
        percentile,
        quartile_set,
        rank_of,
)


def test_percentile():
        assert percentile([1, 2, 3, 4], 0) == 1
        assert percentile([1, 2, 3, 4], 100) == 4
        assert abs(percentile([1, 2, 3, 4], 50) - 2.5) < 1e-9


def test_percentile_empty():
        try:
                percentile([], 50)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_quartile_set():
        stats = quartile_set([1, 2, 3, 4, 5])
        assert stats["min"] == 1
        assert stats["median"] == 3
        assert stats["max"] == 5


def test_deciles_count():
        assert len(deciles(range(1, 101))) == 9
        assert abs(deciles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])[4] - 5.5) < 1e-9


def test_rank_of():
        assert rank_of([1, 2, 3, 4], 2) == 37.5
        assert rank_of([1, 2, 3, 4], 1) == 12.5


def test_rank_empty():
        try:
                rank_of([], 1)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_boxplot_stats():
        stats = boxplot_stats([1, 2, 3, 4, 5, 6, 7, 8, 100])
        assert stats["outliers"] == [100]
        assert stats["whisker_low"] == 1
