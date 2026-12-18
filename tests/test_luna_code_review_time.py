"""اختبارات luna_code_review_time — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_code_review_time import (
    review_cost,
    review_minutes,
    reviewers_needed,
    size_label,
    split_review,
)


def test_review_minutes():
    assert review_minutes(100) == 5.0
    assert review_minutes(250) == 12.5
    assert review_minutes(0) == 0.0
    try:
        review_minutes(-10)
        assert False
    except ValueError:
        pass


def test_reviewers_needed():
    assert reviewers_needed(1200, 1) == 1
    assert reviewers_needed(100, 5) == 1
    try:
        reviewers_needed(100, 0)
        assert False
    except ValueError:
        pass


def test_size_label():
    assert size_label(50) == "small"
    assert size_label(100) == "small"
    assert size_label(400) == "medium"
    assert size_label(900) == "large"
    assert size_label(2000) == "huge"
    try:
        size_label(-1)
        assert False
    except ValueError:
        pass


def test_review_cost():
    assert review_cost(120, 60) == 6.0
    assert review_cost(0, 60) == 0.0


def test_split_review():
    assert split_review(105, 3) == [35, 35, 35]
    assert split_review(10, 3) == [4, 3, 3]
    assert split_review(0, 2) == [0, 0]
    try:
        split_review(10, 0)
        assert False
    except ValueError:
        pass
