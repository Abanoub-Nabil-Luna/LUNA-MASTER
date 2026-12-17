"""اختبارات luna_rpn_eval — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rpn_eval import evaluate, evaluate_value, is_valid, max_stack_depth, to_infix


def test_basic_arithmetic():
    assert evaluate_value("3 4 +") == 7
    assert evaluate_value("10 2 -") == 8
    assert evaluate_value("6 7 *") == 42
    assert evaluate_value("7 2 /") == 3.5


def test_compound():
    value, steps = evaluate("5 1 2 + 4 * + 3 -")
    assert value == 14
    assert steps == 11


def test_variables():
    assert evaluate_value("x y *", {"x": 6, "y": 7}) == 42


def test_unary_ops():
    assert evaluate_value("5 neg") == -5
    assert evaluate_value("9 sqrt") == 3.0
    assert evaluate_value("-3 abs") == 3


def test_min_max_floor():
    assert evaluate_value("3 9 max") == 9
    assert evaluate_value("3 9 min") == 3
    assert evaluate_value("2.7 floor") == 2


def test_division_by_zero():
    try:
        evaluate_value("1 0 /")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_stack_underflow():
    try:
        evaluate_value("1 +")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_leftover_operands():
    try:
        evaluate_value("1 2")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unknown_token():
    try:
        evaluate_value("1 2 foo")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_floats():
    assert evaluate_value("2.5 0.5 +") == 3.0


def test_is_valid():
    assert is_valid("3 4 +") is True
    assert is_valid("3 +") is False
    assert is_valid("3 4 ?") is False


def test_to_infix():
    assert to_infix("3 4 +") == "(3 + 4)"
    assert to_infix("3 4 2 * +") == "(3 + (4 * 2))"


def test_to_infix_unary():
    assert to_infix("5 neg") == "neg(5)"


def test_to_infix_malformed():
    try:
        to_infix("1 2")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_max_stack_depth():
    assert max_stack_depth("3 4 +") == 2
    assert max_stack_depth("1 2 3 + +") == 3
    assert max_stack_depth("5 neg") == 1
