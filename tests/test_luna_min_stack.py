"""اختبارات luna_min_stack — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_stack import MaxStack, MinStack, min_stack_trace


def test_min_stack():
    stack = MinStack()
    stack.push(5)
    stack.push(3)
    stack.push(7)
    assert stack.get_min() == 3
    assert stack.pop() == 7
    assert stack.get_min() == 3
    assert stack.pop() == 3
    assert stack.get_min() == 5
    assert len(stack) == 1


def test_min_stack_empty():
    stack = MinStack()
    try:
        stack.get_min()
        assert False, "expected IndexError"
    except IndexError:
        pass
    try:
        stack.pop()
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_min_duplicates():
    stack = MinStack()
    stack.push(2)
    stack.push(2)
    stack.pop()
    assert stack.get_min() == 2


def test_max_stack():
    stack = MaxStack()
    stack.push(1)
    stack.push(5)
    stack.push(2)
    assert stack.get_max() == 5
    stack.pop()
    assert stack.get_max() == 5
    stack.pop()
    assert stack.get_max() == 1


def test_trace():
    assert min_stack_trace(["push:4", "push:2", "min", "pop", "min"]) == [2, 4]


def test_trace_bad():
    try:
        min_stack_trace(["bogus"])
        assert False, "expected ValueError"
    except ValueError:
        pass
