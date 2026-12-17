"""اختبارات luna_bin_numeric — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bin_numeric import (
        bin_edges,
        bin_index,
        bin_values,
        histogram_text,
        labeled_bins,
        quantile_bins,
)


def test_bin_index():
        assert bin_index(0, 0, 10, 5) == 0
        assert bin_index(4.9, 0, 10, 5) == 2
        assert bin_index(10, 0, 10, 5) == 4


def test_bin_index_out():
        try:
                bin_index(11, 0, 10, 5)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_bin_edges():
        assert bin_edges(0, 10, 2) == [0.0, 5.0, 10.0]


def test_bin_values():
        assert bin_values([1, 6, 7], 0, 10, 2) == [1, 2]


def test_labeled_bins():
        labels = ["منخفض", "مرتفع"]
        out = labeled_bins([2, 7], labels, 0, 10)
        assert out == ["منخفض", "مرتفع"]


def test_histogram_text():
        text = histogram_text([1, 1, 6], 0, 10, 2)
        lines = text.splitlines()
        assert lines[0] == "0.0: ##"
        assert lines[1] == "5.0: #"


def test_quantile_bins():
        bins = quantile_bins([1, 2, 3, 4], 2)
        assert bins == [(1.0, 2.0), (3.0, 4.0)]


def test_quantile_bad():
        try:
                quantile_bins([1], 2)
                assert False, "expected ValueError"
        except ValueError:
                pass
