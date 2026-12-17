"""اختبارات luna_contains_duplicate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_contains_duplicate import (
    contains_all,
    contains_duplicate,
    contains_nearby_duplicate,
    count_duplicates,
    has_any_common,
)


def test_duplicate():
    assert contains_duplicate([1, 2, 3, 1]) is True
    assert contains_duplicate([1, 2, 3, 4]) is False
    assert contains_duplicate([]) is False


def test_nearby():
    assert contains_nearby_duplicate([1, 2, 3, 1], 3) is True
    assert contains_nearby_duplicate([1, 0, 1, 1], 1) is True
    assert contains_nearby_duplicate([1, 2, 3, 1, 2, 3], 2) is False
    assert contains_nearby_duplicate([], 5) is False


def test_nearby_bad():
    try:
        contains_nearby_duplicate([1], -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_contains_all():
    assert contains_all([1, 2, 3], [1, 3]) is True
    assert contains_all([1, 2], [4]) is False
    assert contains_all([], []) is True


def test_common():
    assert has_any_common([1, 2], [2, 3]) is True
    assert has_any_common([1], [2]) is False


def test_count():
    assert count_duplicates([1, 1, 2, 2, 2, 3]) == 2
    assert count_duplicates([1, 2, 3]) == 0
    assert count_duplicates([]) == 0
