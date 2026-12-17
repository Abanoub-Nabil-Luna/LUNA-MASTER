"""اختبارات luna_reverse_linked — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_reverse_linked import (
    build_list,
    find_middle,
    reverse_between,
    reverse_k_groups,
    reverse_list,
    to_pylist,
)


def test_reverse():
    head = build_list([1, 2, 3, 4])
    assert to_pylist(reverse_list(head)) == [4, 3, 2, 1]
    assert to_pylist(reverse_list(None)) == []
    single = build_list([7])
    assert to_pylist(reverse_list(single)) == [7]


def test_between():
    head = build_list([1, 2, 3, 4, 5])
    assert to_pylist(reverse_between(head, 2, 4)) == [1, 4, 3, 2, 5]
    head = build_list([1, 2])
    assert to_pylist(reverse_between(head, 1, 2)) == [2, 1]


def test_between_bad():
    head = build_list([1])
    try:
        reverse_between(head, 0, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_k_groups():
    head = build_list([1, 2, 3, 4, 5])
    assert to_pylist(reverse_k_groups(head, 2)) == [2, 1, 4, 3, 5]
    head = build_list([1, 2, 3])
    assert to_pylist(reverse_k_groups(head, 3)) == [3, 2, 1]


def test_middle():
    assert to_pylist([find_middle(build_list([1, 2, 3, 4, 5]))]) == [3]
    assert to_pylist([find_middle(build_list([1, 2, 3, 4]))]) == [2]
    assert find_middle(None) is None


def test_round_trip():
    head = build_list([1, 2, 3])
    twice = reverse_list(reverse_list(head))
    assert to_pylist(twice) == [1, 2, 3]
