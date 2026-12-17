"""اختبارات luna_ugly_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ugly_number import (
    is_ugly,
    nth_ugly,
    super_ugly_numbers,
    ugly_count_up_to,
    ugly_numbers,
)


def test_is_ugly():
    assert is_ugly(1) is True
    assert is_ugly(6) is True
    assert is_ugly(8) is True
    assert is_ugly(14) is False
    assert is_ugly(0) is False
    assert is_ugly(-6) is False
    assert is_ugly(30) is True


def test_ugly_numbers():
    assert ugly_numbers(10) == [1, 2, 3, 4, 5, 6, 8, 9, 10, 12]
    assert ugly_numbers(0) == []
    assert ugly_numbers(1) == [1]


def test_nth():
    assert nth_ugly(1) == 1
    assert nth_ugly(7) == 8
    assert nth_ugly(10) == 12


def test_super():
    assert super_ugly_numbers(5, [2, 3, 5]) == [1, 2, 3, 4, 5]
    assert super_ugly_numbers(4, [2, 7]) == [1, 2, 4, 7]
    assert super_ugly_numbers(0, [2]) == []


def test_count():
    assert ugly_count_up_to(10) == 9
    assert ugly_count_up_to(0) == 0
    assert ugly_count_up_to(1) == 1


def test_bad():
    try:
        nth_ugly(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
