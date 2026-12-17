"""اختبارات luna_histogram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_histogram import (
    auto_bounds,
    build,
    cumulative,
    density,
    histogram,
    mode_bin,
    ranges,
    render_ascii,
    total_count,
)


def test_auto_bounds():
    bounds = auto_bounds([0, 10], bins=5)
    assert len(bounds) == 6
    assert bounds[0] == 0
    assert bounds[-1] == 10


def test_auto_bounds_degenerate():
    bounds = auto_bounds([5, 5, 5], bins=2)
    assert bounds[0] < 5 < bounds[-1]


def test_auto_bounds_invalid_bins():
    try:
        auto_bounds([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_histogram_counts():
    counts = histogram([1, 2, 2.9, 3.5, 8], [0, 2, 4, 6, 8, 10])
    assert counts == [1, 2, 1, 0, 1]


def test_histogram_upper_edge_inclusive():
    counts = histogram([10], [0, 5, 10])
    assert counts == [0, 1]


def test_histogram_out_of_range_dropped():
    counts = histogram([-5, 50], [0, 5, 10])
    assert counts == [0, 0]


def test_histogram_bad_bounds():
    try:
        histogram([1], [5, 0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_build_and_totals():
    result = build([1, 1, 2, 3], bins=2)
    assert total_count(result) == 4
    assert len(result["counts"]) == 2


def test_ranges():
    assert ranges([0, 1, 2]) == [(0, 1), (1, 2)]


def test_density_sums_to_one():
    result = build([1, 2, 3, 4], bins=2)
    dens = density(result)
    assert abs(sum(dens) - 1.0) < 1e-9


def test_density_empty():
    result = {"bounds": [0, 1], "counts": [0]}
    assert density(result) == [0.0]


def test_mode_bin():
    result = build([1, 1, 1, 9, 9], bins=2)
    assert mode_bin(result) == 0


def test_mode_bin_empty():
    assert mode_bin({"counts": [0, 0]}) == -1


def test_render_ascii_shape():
    result = build([1, 1, 2, 2, 3, 3], bins=3)
    art = render_ascii(result, height=3)
    lines = art.splitlines()
    assert len(lines) == 4
    assert "#" in lines[0]


def test_cumulative():
    result = {"bounds": [0, 1, 2, 3], "counts": [1, 2, 3]}
    assert cumulative(result) == [1, 3, 6]
