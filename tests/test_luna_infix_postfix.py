"""اختبارات luna_infix_postfix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_infix_postfix import (
    evaluate,
    evaluate_postfix,
    needs_parentheses,
    to_postfix,
    to_prefix,
    tokenize,
)


def test_tokenize():
    assert tokenize("3 + 4 * x") == ["3", "+", "4", "*", "x"]
    assert tokenize("2.5") == ["2.5"]
    assert tokenize("(a+b)") == ["(", "a", "+", "b", ")"]


def test_tokenize_invalid_char():
    try:
        tokenize("3 $ 4")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_to_postfix_simple():
    assert to_postfix("3 + 4") == ["3", "4", "+"]
    assert to_postfix("3 + 4 * 2") == ["3", "4", "2", "*", "+"]


def test_to_postfix_precedence():
    assert to_postfix("3 * 4 + 2") == ["3", "4", "*", "2", "+"]
    assert to_postfix("2 ^ 3 ^ 2") == ["2", "3", "2", "^", "^"]


def test_to_postfix_parentheses():
    assert to_postfix("(3 + 4) * 2") == ["3", "4", "+", "2", "*"]


def test_to_postfix_unbalanced():
    for bad in ["(3 + 4", "3 + 4)"]:
        try:
            to_postfix(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_to_postfix_empty():
    try:
        to_postfix("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_to_prefix():
    assert to_prefix("3 + 4") == "+ 3 4"
    assert to_prefix("(3 + 4) * 2") == "* + 3 4 2"


def test_evaluate_postfix_numbers():
    assert evaluate_postfix(["3", "4", "+"]) == 7
    assert evaluate_postfix(["3", "4", "2", "*", "+"]) == 11
    assert evaluate_postfix("5 1 2 + 4 * + 3 -") == 14


def test_evaluate_postfix_division():
    assert evaluate_postfix(["7", "2", "/"]) == 3.5
    try:
        evaluate_postfix(["7", "0", "/"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_evaluate_postfix_variables():
    assert evaluate_postfix(["x", "y", "*"], {"x": 6, "y": 7}) == 42


def test_evaluate_postfix_unknown_token():
    try:
        evaluate_postfix(["a", "b", "?"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_evaluate_postfix_leftover():
    try:
        evaluate_postfix(["3", "4"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_evaluate_infix():
    assert evaluate("3 + 4 * 2") == 11
    assert evaluate("(3 + 4) * 2") == 14
    assert evaluate("2 ^ 10") == 1024
    assert evaluate("10 % 3") == 1
    assert evaluate("x + y", {"x": 1, "y": 2}) == 3


def test_needs_parentheses():
    assert needs_parentheses("(a + b") is True
    assert needs_parentheses("a + b)") is True
    assert needs_parentheses("(a + b) * c") is False
