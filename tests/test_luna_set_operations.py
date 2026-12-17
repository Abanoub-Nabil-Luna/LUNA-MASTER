"""اختبارات luna_set_operations — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_set_operations import (
        difference_report,
        intersection_all,
        is_disjoint_family,
        jaccard_like,
        power_set,
        symmetric_difference,
        union_all,
)


def test_union_all():
        assert union_all([{1, 2}, {2, 3}]) == {1, 2, 3}
        assert union_all([]) == set()


def test_intersection_all():
        assert intersection_all([{1, 2, 3}, {2, 3, 4}, {3, 2}]) == {2, 3}
        assert intersection_all([]) == set()


def test_symmetric_difference():
        assert symmetric_difference({1, 2, 3}, {2, 3, 4}) == {1, 4}


def test_difference_report():
        report = difference_report({1, 2}, {2, 3})
        assert report == {"only_a": [1], "only_b": [3], "common": [2]}


def test_jaccard_like():
        assert jaccard_like({1, 2}, {2, 3}) == 1 / 3
        assert jaccard_like(set(), set()) == 1.0


def test_power_set():
        subsets = power_set([1, 2])
        assert len(subsets) == 4
        assert [1, 2] in subsets


def test_power_set_max():
        assert len(power_set([1, 2, 3], max_size=1)) == 4


def test_disjoint_family():
        assert is_disjoint_family([{1}, {2}, {3}]) is True
        assert is_disjoint_family([{1}, {2}, {2, 3}]) is False
