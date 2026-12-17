"""اختبارات luna_cycle_start — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycle_start import (
    break_cycle,
    cycle_length,
    cycle_start,
    has_cycle,
    make_cyclic,
)


def test_no_cycle():
    head = make_cyclic([1, 2, 3], 99) if False else None
    from modules.core.luna_cycle_start import Node
    tail = Node(3)
    head = Node(1, Node(2, tail))
    assert has_cycle(head) is False
    assert cycle_start(head) is None
    assert cycle_length(head) == 0


def test_cycle_basic():
    head = make_cyclic([1, 2, 3, 4], 1)
    assert has_cycle(head) is True
    assert cycle_start(head).value == 2
    assert cycle_length(head) == 3


def test_self_loop():
    head = make_cyclic([7], 0)
    assert has_cycle(head) is True
    assert cycle_start(head).value == 7
    assert cycle_length(head) == 1


def test_break():
    head = make_cyclic([1, 2, 3], 0)
    fixed = break_cycle(head)
    assert has_cycle(fixed) is False
    node = fixed
    values = []
    while node:
        values.append(node.value)
        node = node.next
    assert values == [1, 2, 3]
    assert break_cycle(make_cyclic([1], 99) if False else None) is None


def test_empty():
    assert has_cycle(None) is False
    assert cycle_start(None) is None
