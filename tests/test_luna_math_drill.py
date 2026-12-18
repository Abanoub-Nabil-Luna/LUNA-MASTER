"""اختبارات luna_math_drill — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_math_drill import (
    accuracy,
    check,
    drill_results,
    level_for,
    make_question,
)


def test_make_question():
    assert make_question(2, 3, "+")["answer"] == 5
    assert make_question(10, 4, "-")["answer"] == 6
    assert make_question(3, 4, "*")["answer"] == 12
    assert make_question(9, 2, "//")["answer"] == 4
    try:
        make_question(5, 0, "//")
        assert False
    except ValueError:
        pass
    try:
        make_question(5, 2, "^")
        assert False
    except ValueError:
        pass


def test_check():
    q = make_question(2, 3, "+")
    assert check(q, 5) is True
    assert check(q, 6) is False


def test_drill_results():
    q1 = make_question(2, 3, "+")
    q2 = make_question(4, 2, "*")
    results = drill_results([q1, q2], [5, 7])
    assert results == [True, False]
    try:
        drill_results([q1], [1, 2])
        assert False
    except ValueError:
        pass


def test_accuracy():
    assert accuracy([True, True, False, True]) == 75.0
    try:
        accuracy([])
        assert False
    except ValueError:
        pass


def test_level_for():
    assert level_for(95) == "hard"
    assert level_for(75) == "medium"
    assert level_for(50) == "easy"
    try:
        level_for(150)
        assert False
    except ValueError:
        pass
