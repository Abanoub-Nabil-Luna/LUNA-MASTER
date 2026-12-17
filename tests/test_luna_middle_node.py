"""اختبارات luna_middle_node — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_middle_node import (
    build,
    collect,
    length_of,
    middle_value,
    nth_from_end,
    remove_nth_from_end,
)


def test_middle():
    assert middle_value(build([1, 2, 3, 4, 5])) == 3
    assert middle_value(build([1, 2, 3, 4])) == 3
    assert middle_value(build([7])) == 7
    assert middle_value(None) is None


def test_nth():
    assert nth_from_end(build([1, 2, 3]), 1).value == 3
    assert nth_from_end(build([1, 2, 3]), 3).value == 1
    assert nth_from_end(build([1]), 5) is None


def test_remove():
    head = build([1, 2, 3, 4, 5])
    assert collect(remove_nth_from_end(head, 2)) == [1, 2, 3, 5]
    head = build([1])
    assert collect(remove_nth_from_end(head, 1)) == []
    head = build([1, 2])
    assert collect(remove_nth_from_end(head, 2)) == [2]


def test_remove_bad():
    try:
        remove_nth_from_end(build([1]), 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_length():
    assert length_of(build([1, 2, 3])) == 3
    assert length_of(None) == 0


def test_round_trip():
    values = [9, 8, 7]
    assert collect(build(values)) == values
