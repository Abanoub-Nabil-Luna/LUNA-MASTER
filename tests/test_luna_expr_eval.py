"""اختبارات luna_expr_eval — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_expr_eval import (
    available_constants,
    available_functions,
    evaluate,
    evaluate_int,
    is_safe_expression,
)


def test_arithmetic():
    assert evaluate("3 + 4 * 2") == 11
    assert evaluate("(3 + 4) * 2") == 14
    assert evaluate("10 / 4") == 2.5
    assert evaluate("10 % 3") == 1
    assert evaluate("2 ^ 10") == 1024


def test_unary_minus():
    assert evaluate("-5 + 3") == -2
    assert evaluate("2 * -3") == -6


def test_variables():
    assert evaluate("x * y + 1", {"x": 6, "y": 7}) == 43


def test_constants():
    assert abs(evaluate("pi") - 3.14159) < 0.001
    assert evaluate("e") > 2.7
    assert "pi" in available_constants()


def test_functions():
    assert evaluate("sqrt(16)") == 4.0
    assert evaluate("max(3, 9)") == 9
    assert evaluate("min(3, 9, 1)") == 1
    assert evaluate("abs(-7)") == 7
    assert evaluate("floor(2.9)") == 2


def test_nested_calls():
    assert evaluate("max(1, min(5, 3))") == 3


def test_division_by_zero():
    try:
        evaluate("1 / 0")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unknown_identifier():
    try:
        evaluate("ghost + 1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unbalanced_parentheses():
    for bad in ["(1 + 2", "1 + 2)"]:
        try:
            evaluate(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_empty_expression():
    try:
        evaluate("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_trailing_garbage():
    try:
        evaluate("3 + 4 )")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_evaluate_int():
    assert evaluate_int("7 // 2 + 1") == 4
    try:
        evaluate_int("7 / 2")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_available_functions():
    funcs = available_functions()
    assert "sqrt" in funcs and "min" in funcs


def test_is_safe():
    assert is_safe_expression("3 + x * 2") is True
    assert is_safe_expression("__import__('os')") is False
    assert is_safe_expression("eval(x)") is False
    assert is_safe_expression("") is False


def test_float_results():
    assert evaluate("1.5 + 1.5") == 3.0
