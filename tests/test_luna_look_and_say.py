"""اختبارات luna_look_and_say — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_look_and_say import (
    classic,
    contains_digit,
    count_digit_in_term,
    digit_growth_estimate,
    next_term,
    no_fours_conjecture_check,
    sequence,
    term_at,
)


def test_next_term():
    assert next_term("1") == "11"
    assert next_term("11") == "21"
    assert next_term("21") == "1211"
    assert next_term("1211") == "111221"


def test_next_term_bad():
    for bad in ["", "abc", "1a"]:
        try:
            next_term(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_classic():
    assert classic(5) == ["1", "11", "21", "1211", "111221"]
    assert classic(0) == []


def test_sequence_start():
    assert sequence("3", 3) == ["3", "13", "1113"]


def test_term_at():
    assert term_at(0) == "1"
    assert term_at(4) == "111221"


def test_term_at_negative():
    try:
        term_at(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_digit_growth():
    lengths = digit_growth_estimate(5)
    assert lengths == [1, 2, 2, 4, 6]


def test_contains_digit():
    assert contains_digit("1211", "2") is True
    assert contains_digit("111", "2") is False


def test_contains_digit_bad():
    try:
        contains_digit("1", "12")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_count_digit():
    assert count_digit_in_term("111221", "1") == 4
    assert count_digit_in_term("111221", "2") == 2


def test_no_fours():
    assert no_fours_conjecture_check(10) is True
