"""اختبارات luna_min_stack — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_stack import (
    MinStack,
    hist_prev_smaller,
    max_stack_apply,
    stack_balance_check,
)


def test_push_min():
    stack = MinStack()
    stack.push(3)
    stack.push(1)
    stack.push(2)
    assert stack.get_min() == 1
    assert stack.top() == 2
    assert len(stack) == 3


def test_pop_updates_min():
    stack = MinStack()
    stack.push(5)
    stack.push(1)
    stack.pop()
    assert stack.get_min() == 5


def test_empty():
    stack = MinStack()
    assert stack.get_min() is None
    assert stack.top() is None
    try:
        stack.pop()
        assert False
    except IndexError:
        pass


def test_duplicate_min():
    stack = MinStack()
    stack.push(2)
    stack.push(2)
    stack.pop()
    assert stack.get_min() == 2


def test_apply_ops():
    shots = max_stack_apply(0, [("push", 4), ("push", 2), ("min", None), ("pop", None), ("min", None)])
    assert shots == [2, 4]


def test_balance():
    assert stack_balance_check("()[]{}") is True
    assert stack_balance_check("(]") is False
    assert stack_balance_check("([)]") is False
    assert stack_balance_check("") is True


def test_prev_smaller():
    assert hist_prev_smaller([2, 1, 3]) == [-1, -1, 1]
    assert hist_prev_smaller([5, 4, 3]) == [-1, -1, -1]
