"""اختبارات luna_majority_element — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_majority_element import (
    is_majority,
    majority_element_general,
    majority_element_hash,
    majority_element_vote,
    top_k_frequent,
)


def test_majority_hash():
    assert majority_element_hash([3, 2, 3]) == 3
    assert majority_element_hash([2, 2, 1, 1, 1, 2, 2]) == 2
    assert majority_element_hash([1, 2, 3]) is None
    assert majority_element_hash([]) is None


def test_majority_vote():
    assert majority_element_vote([3, 2, 3]) == 3
    assert majority_element_vote([1, 2, 3]) is None
    assert majority_element_vote(["a", "a", "b"]) == "a"


def test_agreement():
    samples = [[1, 1, 2], [5], [4, 4, 4, 1], [1, 2]]
    for sample in samples:
        assert majority_element_hash(list(sample)) == majority_element_vote(list(sample))


def test_top_k():
    assert top_k_frequent([1, 1, 1, 2, 2, 3], 2) == [1, 2]
    assert top_k_frequent([1], 1) == [1]
    assert top_k_frequent([], 3) == []


def test_is_majority():
    assert is_majority([1, 1, 2], 1) is True
    assert is_majority([1, 1, 2], 2) is False


def test_general():
    assert majority_element_general([1, 1, 2, 3], threshold=2) == [1]
    assert majority_element_general([1, 2, 3, 4], threshold=4) == []


def test_bad():
    try:
        top_k_frequent([1], -1)
        assert False, "expected ValueError"
    except ValueError:
        pass
