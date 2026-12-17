"""اختبارات luna_queue_two_stacks — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_queue_two_stacks import (
    QueueTwoStacks,
    StackTwoQueues,
    queue_trace,
    valid_queue_order,
)


def test_queue_fifo():
    queue = QueueTwoStacks()
    queue.enqueue(1)
    queue.enqueue(2)
    queue.enqueue(3)
    assert queue.dequeue() == 1
    queue.enqueue(4)
    assert queue.dequeue() == 2
    assert queue.dequeue() == 3
    assert queue.dequeue() == 4
    assert len(queue) == 0


def test_queue_peek():
    queue = QueueTwoStacks()
    queue.enqueue(9)
    assert queue.peek() == 9
    assert queue.dequeue() == 9


def test_queue_empty():
    queue = QueueTwoStacks()
    try:
        queue.dequeue()
        assert False, "expected IndexError"
    except IndexError:
        pass
    try:
        queue.peek()
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_stack_two_queues():
    stack = StackTwoQueues()
    stack.push(1)
    stack.push(2)
    assert stack.pop() == 2
    assert stack.pop() == 1
    assert len(stack) == 0


def test_trace():
    assert queue_trace(["enqueue:5", "peek", "dequeue"]) == [5, 5]


def test_trace_bad():
    try:
        queue_trace(["nope"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_valid_order():
    assert valid_queue_order([1, 2, 3], [1, 2, 3]) is True
    assert valid_queue_order([1, 2, 3], [3, 2, 1]) is False
    assert valid_queue_order([], []) is True
