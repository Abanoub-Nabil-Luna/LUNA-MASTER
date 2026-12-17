"""اختبارات luna_grid_index — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_grid_index import (
    build_index,
    chebyshev,
    col_items,
    count_filled,
    flood_region,
    from_matrix,
    in_bounds,
    lookup,
    manhattan,
    neighbors,
    row_items,
    to_matrix,
    validate_point,
    within_radius,
)


def test_in_bounds():
    assert in_bounds((0, 0), 3, 3) is True
    assert in_bounds((2, 2), 3, 3) is True
    assert in_bounds((3, 0), 3, 3) is False
    assert in_bounds((-1, 1), 3, 3) is False


def test_validate_point():
    assert validate_point((1, 1), 3, 3) == (1, 1)
    try:
        validate_point((5, 0), 3, 3)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        validate_point((1,), 3, 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_neighbors_four():
    out = neighbors((1, 1), 3, 3)
    assert sorted(out) == [(0, 1), (1, 0), (1, 2), (2, 1)]


def test_neighbors_corner():
    out = neighbors((0, 0), 3, 3)
    assert sorted(out) == [(0, 1), (1, 0)]


def test_neighbors_diagonal():
    out = neighbors((1, 1), 3, 3, diagonal=True)
    assert len(out) == 8


def test_distances():
    assert manhattan((0, 0), (3, 4)) == 7
    assert chebyshev((0, 0), (3, 4)) == 4


def test_build_and_lookup():
    index = build_index([((0, 0), "a"), ((2, 2), "b")], 3, 3)
    assert lookup(index, (0, 0)) == "a"
    assert lookup(index, (1, 1), default="x") == "x"


def test_build_index_out_of_bounds():
    try:
        build_index([((9, 9), "z")], 3, 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_row_and_col_items():
    index = build_index([((0, 1), "x"), ((0, 0), "y"), ((1, 1), "z")], 3, 3)
    assert row_items(index, 0) == [((0, 0), "y"), ((0, 1), "x")]
    assert col_items(index, 1) == [((0, 1), "x"), ((1, 1), "z")]


def test_within_radius():
    index = build_index([((0, 0), "a"), ((1, 0), "b"), ((5, 5), "c")], 6, 6)
    near = within_radius(index, (0, 0), 1)
    assert ((0, 0) not in [p for p, _ in near])
    assert ((1, 0), "b") in near


def test_matrix_roundtrip():
    index = build_index([((0, 1), 5), ((1, 2), 7)], 2, 3)
    matrix = to_matrix(index, 2, 3)
    assert matrix[0][1] == 5 and matrix[1][2] == 7
    assert from_matrix(matrix) == index


def test_count_filled():
    index = build_index([((0, 0), 1), ((1, 1), 2)], 2, 2)
    assert count_filled(index, 2, 2) == 2


def test_flood_region():
    index = build_index([
        ((0, 0), 1), ((0, 1), 1), ((1, 0), 1),
        ((2, 2), 1),
    ], 3, 3)
    region = flood_region(index, (0, 0), 3, 3)
    assert region == [(0, 0), (0, 1), (1, 0)]
    isolated = flood_region(index, (2, 2), 3, 3)
    assert isolated == [(2, 2)]
