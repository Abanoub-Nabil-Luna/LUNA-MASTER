"""اختبارات luna_list_chunk — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_list_chunk import (
    batch_process,
    chunk,
    chunk_exact,
    drop,
    drop_while,
    flatten_one_level,
    interleave,
    pairwise,
    rotate,
    split_at,
    take,
    take_while,
    window,
)


def test_chunk():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([], 3) == []
    assert chunk([1], 5) == [[1]]


def test_chunk_bad_size():
    try:
        chunk([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_chunk_exact():
    out = chunk_exact([1, 2, 3, 4], 2)
    assert out == [[1, 2], [3, 4]]
    out2 = chunk_exact([1, 2, 3], 2)
    assert out2 == [[1, 2], [3]]


def test_window():
    assert window([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]
    assert window([1, 2, 3], 3) == [[1, 2, 3]]
    assert window([1, 2], 3) == []


def test_window_step():
    assert window([1, 2, 3, 4, 5], 2, step=2) == [[1, 2], [3, 4]]


def test_pairwise():
    assert pairwise([1, 2, 3]) == [[1, 2], [2, 3]]
    assert pairwise([1]) == []


def test_rotate():
    assert rotate([1, 2, 3, 4], 1) == [4, 1, 2, 3]
    assert rotate([1, 2, 3], 0) == [1, 2, 3]
    assert rotate([1, 2, 3], 4) == [3, 1, 2]
    assert rotate([1, 2, 3], -1) == [2, 3, 1]
    assert rotate([], 3) == []


def test_interleave():
    assert interleave([1, 2], ["a", "b"]) == [1, "a", 2, "b"]
    assert interleave([1, 2, 3], ["a"]) == [1, "a", 2, 3]
    assert interleave() == []


def test_split_at():
    assert split_at([1, 2, 3], 1) == ([1], [2, 3])
    assert split_at([1, 2], 0) == ([], [1, 2])


def test_split_at_bad():
    try:
        split_at([1], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_take_drop():
    assert take([1, 2, 3], 2) == [1, 2]
    assert drop([1, 2, 3], 1) == [2, 3]
    assert take([1], 5) == [1]
    assert drop([1], 5) == []


def test_take_while():
    assert take_while([2, 4, 5, 6], lambda x: x % 2 == 0) == [2, 4]
    assert take_while([1], lambda x: x % 2 == 0) == []


def test_drop_while():
    assert drop_while([2, 4, 5, 6], lambda x: x % 2 == 0) == [5, 6]
    assert drop_while([1, 2], lambda x: x % 2 == 0) == [1, 2]


def test_flatten_one_level():
    assert flatten_one_level([[1, 2], [3], 4]) == [1, 2, 3, 4]


def test_batch_process():
    out = batch_process([1, 2, 3, 4], 2, sum)
    assert out == [3, 7]
