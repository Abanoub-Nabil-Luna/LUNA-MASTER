"""اختبارات luna_stack_via_queues — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stack_via_queues import (
    StackTwoQueues,
    balanced_after_pops,
    is_valid_pop_order,
    min_stack_trace,
)


def test_lifo():
    stack = StackTwoQueues()
    stack.push(1)
    stack.push(2)
    stack.push(3)
    assert stack.pop() == 3
    assert stack.top() == 2
    assert len(stack) == 2


def test_empty():
    stack = StackTwoQueues()
    assert stack.top() is None
    try:
        stack.pop()
        assert False
    except IndexError:
        pass


def test_pop_order():
    assert is_valid_pop_order([1, 2, 3], [2, 3, 1]) is True
    assert is_valid_pop_order([1, 2, 3], [3, 1, 2]) is False


def test_trace():
    snapshots = min_stack_trace([("push", 1), ("top", None), ("push", 2), ("top", None), ("pop", None), ("top", None)])
    assert snapshots == [1, 2, 1]


def test_trace_error():
    try:
        min_stack_trace([("pop", None)])
        assert False
    except IndexError:
        pass


def test_balanced_after_pops():
    assert balanced_after_pops("()", []) is True
    assert balanced_after_pops("())", [2]) is True
    assert balanced_after_pops("(()", []) is False
