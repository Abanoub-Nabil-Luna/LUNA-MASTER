"""اختبارات luna_set_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_set_ops import (
    dice_coefficient,
    disjoint,
    is_subset,
    jaccard,
    multi_intersection,
    multi_union,
    multiset_add,
    multiset_difference,
    multiset_equal,
    multiset_intersection,
    multiset_union,
    overlap_coefficient,
    powerset,
    set_difference_all,
    set_similarity_matrix,
)


def test_jaccard():
    assert jaccard({1, 2, 3}, {2, 3, 4}) == 0.5
    assert jaccard(set(), set()) == 1.0
    assert jaccard({1}, {2}) == 0.0


def test_overlap():
    assert overlap_coefficient({1, 2, 3}, {2, 3}) == 1.0
    assert overlap_coefficient(set(), {1}) == 0.0


def test_dice():
    assert dice_coefficient({1, 2, 3}, {2, 3, 4}) == 0.5
    assert dice_coefficient(set(), set()) == 1.0


def test_set_difference_all():
    got = set_difference_all([[1, 2], [2, 3], [3, 4]])
    assert got == [1, 4]


def test_multi_union_intersection():
    assert multi_union([{1, 2}, {2, 3}]) == {1, 2, 3}
    assert multi_intersection([{1, 2, 3}, {2, 3, 4}]) == {2, 3}
    assert multi_intersection([]) == set()


def test_powerset():
    got = powerset([1, 2, 3])
    assert len(got) == 8
    assert [] in got
    assert [1, 2, 3] in got


def test_powerset_max_size():
    got = powerset([1, 2, 3], max_size=1)
    assert all(len(s) <= 1 for s in got)


def test_powerset_too_large():
    try:
        powerset(list(range(25)))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_subset():
    assert is_subset({1, 2}, {1, 2, 3}) is True
    assert is_subset({1, 5}, {1, 2, 3}) is False
    assert is_subset({1, 2}, {1, 2}, proper=True) is False
    assert is_subset({1}, {1, 2}, proper=True) is True


def test_disjoint():
    assert disjoint({1}, {2}) is True
    assert disjoint({1}, {1}) is False


def test_multiset_add():
    bag = multiset_add({"a": 1}, "a")
    assert bag == {"a": 2}
    bag = multiset_add({"a": 1}, "a", count=-1)
    assert bag == {}


def test_multiset_difference():
    assert multiset_difference({"a": 3, "b": 1}, {"a": 2}) == {"a": 1, "b": 1}
    assert multiset_difference({"a": 1}, {"a": 5}) == {}


def test_multiset_intersection():
    assert multiset_intersection({"a": 3}, {"a": 1}) == {"a": 1}


def test_multiset_union():
    assert multiset_union({"a": 1}, {"a": 3, "b": 1}) == {"a": 3, "b": 1}


def test_multiset_equal():
    assert multiset_equal({"a": 1, "b": 2}, {"b": 2, "a": 1}) is True
    assert multiset_equal({"a": 1}, {"a": 2}) is False


def test_similarity_matrix():
    matrix = set_similarity_matrix([{1, 2}, {2, 3}, {2}])
    assert matrix[0][0] == 1.0
    assert matrix[0][1] == 0.2
    assert matrix[1][0] == 0.2


def test_similarity_matrix_bad_metric():
    try:
        set_similarity_matrix([{1}], metric="cosine")
        assert False, "expected ValueError"
    except ValueError:
        pass
