"""اختبارات luna_queue_via_stacks — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_queue_via_stacks import (
    QueueViaStacks,
    StackViaQueues,
    queue_order_check,
)


def test_fifo():
    queue = QueueViaStacks()
    queue.enqueue(1)
    queue.enqueue(2)
    queue.enqueue(3)
    assert queue.dequeue() == 1
    assert queue.peek() == 2
    assert queue.dequeue() == 2
    assert len(queue) == 1


def test_interleaved():
    queue = QueueViaStacks()
    queue.enqueue(1)
    assert queue.dequeue() == 1
    queue.enqueue(2)
    queue.enqueue(3)
    assert queue.dequeue() == 2
    assert queue.dequeue() == 3


def test_empty_queue():
    queue = QueueViaStacks()
    assert queue.peek() is None
    try:
        queue.dequeue()
        assert False
    except IndexError:
        pass


def test_stack_lifo():
    stack = StackViaQueues()
    stack.push(1)
    stack.push(2)
    stack.push(3)
    assert stack.pop() == 3
    assert stack.top() == 2
    assert len(stack) == 2


def test_order_check():
    out = queue_order_check([("in", "a"), ("in", "b"), ("out",), ("out",)])
    assert out == ["a", "b"]

