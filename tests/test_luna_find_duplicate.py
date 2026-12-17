"""اختبارات luna_find_duplicate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_find_duplicate import (
    all_duplicates,
    find_duplicate_cycle,
    find_duplicate_hash,
    find_duplicate_sum,
    find_duplicate_xor,
)


def test_hash():
    assert find_duplicate_hash([1, 2, 3, 2]) == 2
    assert find_duplicate_hash([1, 1]) == 1
    assert find_duplicate_hash([]) is None
    assert find_duplicate_hash([1, 2, 3]) is None


def test_sum():
    assert find_duplicate_sum([1, 3, 4, 2, 2]) == 2
    assert find_duplicate_sum([3, 1, 3, 4, 2]) == 3
    assert find_duplicate_sum([1, 1]) == 1


def test_xor():
    assert find_duplicate_xor([1, 2, 3, 2]) == 2
    assert find_duplicate_xor([1, 1]) == 1


def test_cycle():
    assert find_duplicate_cycle([1, 3, 4, 2, 2]) == 2
    assert find_duplicate_cycle([3, 1, 3, 4, 2]) == 3
    assert find_duplicate_cycle([1, 1]) == 1


def test_all():
    assert all_duplicates([1, 2, 2, 3, 3, 3]) == [2, 3]
    assert all_duplicates([1, 2]) == []
    assert all_duplicates([]) == []


def test_agreement():
    sample = [4, 1, 3, 2, 4]
    assert find_duplicate_sum(sample) == find_duplicate_hash(sample) == find_duplicate_cycle(sample)
