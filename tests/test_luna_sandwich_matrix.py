"""اختبارات luna_sandwich_matrix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sandwich_matrix import (
    breadless_options,
    double_check,
    needs_veggie,
    stack_calories,
    stack_verdict,
)


def test_stack_calories():
    out = stack_calories(["bread", "tuna"])
    assert out == 260
    assert stack_calories([]) == 0
    try:
        stack_calories(["bacon"])
        assert False
    except KeyError:
        pass


def test_needs_veggie():
    assert needs_veggie(["bread", "tuna"]) is True
    assert needs_veggie(["bread", "lettuce", "tuna"]) is False
    assert needs_veggie([]) is True


def test_stack_verdict():
    assert stack_verdict(["bread", "hummus"]) == "light"
    assert stack_verdict(["bread", "tuna", "cheese"]) == "moderate"
    assert stack_verdict(["bread", "cheese", "mayo", "tuna"]) == "heavy"


def test_breadless_options():
    options = breadless_options()
    assert "bread" not in options
    assert "cheese" in options and "lettuce" in options
    assert options == sorted(options)


def test_double_check():
    assert double_check(["bread", "cheese", "bread"]) is True
    assert double_check(["bread", "cheese"]) is False
    assert double_check([]) is False
