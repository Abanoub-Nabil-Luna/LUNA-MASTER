"""اختبارات luna_stack_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stack_ops import (
    Stack,
    balanced_brackets,
    evaluate_postfix,
    infix_to_postfix,
    min_stack_class,
    next_greater_elements,
    undo_redo_stack,
)


def test_stack_push_pop():
    s = Stack()
    s.push(1)
    s.push(2)
    assert s.pop() == 2
    assert s.pop() == 1


def test_stack_underflow():
    try:
        Stack().pop()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_stack_peek_empty():
    assert Stack().peek() is None


def test_stack_limit():
    s = Stack(limit=1)
    s.push("x")
    try:
        s.push("y")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_stack_size_clear():
    s = Stack()
    s.push(1)
    s.push(2)
    assert s.size() == 2
    s.clear()
    assert s.is_empty() is True


def test_balanced_brackets():
    assert balanced_brackets("(a[b]{c})") is True
    assert balanced_brackets("(a[b}") is False
    assert balanced_brackets(")(") is False
    assert balanced_brackets("") is True


def test_postfix_eval():
    assert evaluate_postfix("3 4 +") == 7
    assert evaluate_postfix("2 3 * 4 +") == 10
    assert evaluate_postfix("10 2 /") == 5.0
    assert evaluate_postfix("2 3 ^") == 8


def test_postfix_errors():
    for bad in ["", "+", "1 +", "1 0 /"]:
        try:
            evaluate_postfix(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_infix_to_postfix():
    assert infix_to_postfix("3 + 4 * 2") == "3 4 2 * +"
    assert infix_to_postfix("( 3 + 4 ) * 2") == "3 4 + 2 *"
    assert infix_to_postfix("a - b - c") == "a b - c -"


def test_infix_unbalanced():
    for bad in ["( 1 + 2", "1 + 2 )"]:
        try:
            infix_to_postfix(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_next_greater():
    assert next_greater_elements([4, 5, 2, 25]) == [5, 25, 25, None]
    assert next_greater_elements([1]) == [None]


def test_min_stack():
    MinStack = min_stack_class()
    ms = MinStack()
    ms.push(5)
    ms.push(2)
    ms.push(7)
    assert ms.min() == 2
    assert ms.pop() == 7
    assert ms.min() == 2
    ms.pop()
    assert ms.min() == 5


def test_undo_redo():
    UndoRedo = undo_redo_stack()
    editor = UndoRedo()
    editor.apply("v1")
    editor.apply("v2")
    assert editor.state() == "v2"
    assert editor.undo() == "v1"
    assert editor.redo() == "v2"
    editor.apply("v3")
    assert editor.redo() == "v3"
