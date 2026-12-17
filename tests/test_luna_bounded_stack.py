"""اختبارات المكدس المحدود: فائض صريح، ترتيب طلع، وعدادات."""

import pytest

from modules.core.luna_bounded_stack import (
    BoundedStack,
    StackError,
    render_stack,
)


def test_capacity_validation():
    with pytest.raises(StackError) as err:
        BoundedStack(0)
    assert err.value.code == "capacity_invalid"
    with pytest.raises(StackError) as wrong_type:
        BoundedStack("كبير")  # type: ignore[arg-type]
    assert wrong_type.value.code == "capacity_invalid"


def test_push_rejects_at_capacity_with_counter():
    stack = BoundedStack(capacity=2)
    assert stack.push("أ") is True
    assert stack.push("ب") is True
    assert stack.push("ج") is False
    assert len(stack) == 2
    assert stack.metrics.rejected == 1


def test_pop_peek_and_drain_order():
    stack = BoundedStack(capacity=5)
    stack.push(1)
    stack.push(2)
    stack.push(3)
    assert stack.peek() == 3
    assert stack.pop() == 3
    assert stack.drain() == (2, 1)
    assert stack.pop() is None
    assert stack.peek() is None
    assert stack.metrics.popped == 3


def test_items_top_first_preserves_stack():
    stack = BoundedStack(capacity=3)
    stack.push("أسفل")
    stack.push("أعلى")
    assert stack.items_top_first() == ("أعلى", "أسفل")
    assert len(stack) == 2          # العرض لا يزيل


def test_render_stack_deterministic_arabic():
    stack = BoundedStack(capacity=3)
    stack.push("واحد")
    stack.push("اثنان")
    once = render_stack(stack)
    assert once == render_stack(stack)
    assert once.startswith("المكدس — عناصر: 2/3 | دفع: 2 | طلع: 0 | رفض: 0")
    assert "- 1: 'اثنان'" in once
    assert "- 2: 'واحد'" in once
    with pytest.raises(StackError):
        render_stack("nope")  # type: ignore[arg-type]
