"""اختبارات luna_bitset — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bitset import Bitset, bit_masks, popcount


def test_set_get():
    bs = Bitset(10)
    bs.set(3)
    assert bs.get(3) is True
    assert bs.get(2) is False


def test_clear():
    bs = Bitset.from_string("1010")
    bs.clear(2)
    assert bs.to_string()[:4] == "1000"


def test_set_out_of_range():
    bs = Bitset(4)
    for bad in [-1, 4, 100]:
        try:
            bs.set(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_get_out_of_range():
    bs = Bitset(4)
    try:
        bs.get(4)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_string_invalid():
    try:
        Bitset.from_string("10a1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_int():
    bs = Bitset.from_int(5, 8)
    assert bs.to_string() == "00000101"


def test_from_int_too_big():
    try:
        Bitset.from_int(256, 8)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_flip_all_and_single():
    bs = Bitset.from_string("1100")
    bs.flip(0)
    assert bs.to_string()[:4] == "0100"
    bs.flip()
    assert bs.to_string()[:4] == "1011"


def test_count_any_none():
    assert Bitset(8).count() == 0
    bs = Bitset.from_string("100101")
    assert bs.count() == 3
    assert bs.any() is True
    assert Bitset(8).none() is True


def test_to_indices():
    assert Bitset.from_string("100101").to_indices() == [0, 3, 5]


def test_logic_ops():
    a = Bitset.from_string("1100")
    b = Bitset.from_string("1010")
    assert a.and_(b).to_string()[:4] == "1000"
    assert a.or_(b).to_string()[:4] == "1110"
    assert a.xor_(b).to_string()[:4] == "0110"
    assert a.not_().to_string()[:4] == "0011"


def test_logic_size_mismatch():
    try:
        Bitset(4).and_(Bitset(8))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_equality():
    assert Bitset.from_string("10") == Bitset.from_string("10")
    assert Bitset.from_string("10") != Bitset.from_string("01")


def test_popcount():
    assert popcount(0) == 0
    assert popcount(7) == 3
    assert popcount(255) == 8


def test_popcount_negative():
    try:
        popcount(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bit_masks():
    assert bit_masks(["a", "b", "c"]) == 0b111
