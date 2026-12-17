"""اختبارات luna_jaccard — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_jaccard import (
    containment,
    dice_coefficient,
    jaccard_distance,
    jaccard_index,
    overlap_coefficient,
    similarity_percent,
    weighted_jaccard,
)


def test_jaccard_index():
    assert jaccard_index({1, 2, 3}, {2, 3, 4}) == 0.5
    assert jaccard_index({1}, {1}) == 1.0
    assert jaccard_index({1}, {2}) == 0.0


def test_jaccard_empty():
    assert jaccard_index(set(), set()) == 1.0


def test_jaccard_distance():
    assert jaccard_distance({1, 2}, {2, 3}) == 0.5


def test_overlap():
    assert overlap_coefficient({1, 2, 3}, {2, 3}) == 1.0
    assert overlap_coefficient(set(), {1}) == 0.0


def test_dice():
    assert dice_coefficient({1, 2}, {2, 3}) == 2 * 1 / 4
    assert dice_coefficient(set(), set()) == 1.0


def test_containment():
    assert containment({1, 2}, {1, 2, 3}) is True
    assert containment({4}, {1, 2, 3}) is False


def test_weighted_jaccard():
    a = {"x": 2, "y": 1}
    b = {"x": 1, "y": 1, "z": 3}
    assert abs(weighted_jaccard(a, b) - 3 / 7) < 1e-9


def test_weighted_empty():
    assert weighted_jaccard({}, {}) == 1.0


def test_similarity_percent():
    assert similarity_percent({1, 2}, {2, 3}) == 33.33
