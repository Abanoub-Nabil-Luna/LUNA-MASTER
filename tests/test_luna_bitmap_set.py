"""اختبارات luna_bitmap_set — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bitmap_set import (
    BitmapSet,
    bit_count,
    next_power_of_two,
)


def test_add_contains():
    bm = BitmapSet(31)
    bm.add(0)
    bm.add(5)
    bm.add(31)
    assert 0 in bm
    assert 5 in bm
    assert 31 in bm
    assert 6 not in bm


def test_discard_and_len():
    bm = BitmapSet(15)
    bm.add(3)
    bm.add(9)
    assert len(bm) == 2
    bm.discard(3)
    assert len(bm) == 1
    assert 3 not in bm


def test_to_list():
    bm = BitmapSet(10)
    bm.add(2)
    bm.add(7)
    assert bm.to_list() == [2, 7]


def test_union_intersection():
    a = BitmapSet(9)
    b = BitmapSet(9)
    a.add(1)
    a.add(2)
    b.add(2)
    b.add(3)
    assert a.union(b).to_list() == [1, 2, 3]
    assert a.intersection(b).to_list() == [2]


def test_range_error():
    bm = BitmapSet(5)
    try:
        bm.add(6)
        assert False
    except ValueError:
        pass


def test_bit_helpers():
    assert bit_count(0) == 0
    assert bit_count(7) == 3
    assert next_power_of_two(5) == 8
    assert next_power_of_two(8) == 8
    assert next_power_of_two(0) == 1
