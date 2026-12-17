"""اختبارات luna_range_expander — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_range_expander import (
    chunks_of_range,
    compress,
    expand_spec,
    intersection,
    missing_in,
    overlaps,
    padded_values,
)


def test_expand_single_and_range():
    assert expand_spec("5") == [5]
    assert expand_spec("1-4") == [1, 2, 3, 4]


def test_expand_mixed():
    assert expand_spec("1,3,5-8") == [1, 3, 5, 6, 7, 8]


def test_expand_with_step():
    assert expand_spec("10-20:5") == [10, 15, 20]
    assert expand_spec("1-10,2") == [1, 3, 5, 7, 9]


def test_expand_invalid():
    for bad in ["", "5-2", "1-10:0", "1-2:3:4", "x"]:
        try:
            expand_spec(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_expand_max_items():
    try:
        expand_spec("1-100000", max_items=100)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_compress():
    assert compress([1, 2, 3, 7, 9, 10]) == "1-3,7,9-10"
    assert compress([]) == ""
    assert compress([5]) == "5"
    assert compress([4, 4, 5]) == "4-5"


def test_compress_roundtrip():
    spec = "2-6,9,12-14"
    assert compress(expand_spec(spec)) == spec


def test_missing_in():
    assert missing_in([1, 2, 5]) == [3, 4]
    assert missing_in([10, 13], start=10, end=15) == [11, 12, 14, 15]
    assert missing_in([]) == []


def test_overlaps():
    assert overlaps("1-5", "5-9") is True
    assert overlaps("1-4", "5-9") is False


def test_intersection():
    assert intersection("1-10", "5-20") == [5, 6, 7, 8, 9, 10]
    assert intersection("1-2", "3-4") == []


def test_chunks():
    assert chunks_of_range(1, 10, 4) == [(1, 4), (5, 8), (9, 10)]
    assert chunks_of_range(1, 3, 5) == [(1, 3)]


def test_chunks_invalid():
    try:
        chunks_of_range(5, 1, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_padded_values():
    assert padded_values([1, 23, 456], 3) == ["001", "023", "456"]
