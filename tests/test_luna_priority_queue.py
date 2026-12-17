"""اختبارات طابور الأولوية المستقر: تعادل صارم، سقف، وعدادات."""

import pytest

from modules.core.luna_priority_queue import (
    PriorityQueueError,
    QueueItem,
    StablePriorityQueue,
    render_queue,
)


# -- الإدخال ------------------------------------------------------------------

def test_push_validation_codes():
    queue = StablePriorityQueue(capacity=2)
    with pytest.raises(PriorityQueueError) as bad_priority:
        queue.push("urgent", "حمولة")
    assert bad_priority.value.code == "priority_invalid"
    with pytest.raises(PriorityQueueError) as empty_payload:
        queue.push("high", "   ")
    assert empty_payload.value.code == "payload_invalid"
    with pytest.raises(PriorityQueueError) as long_payload:
        queue.push("high", "س" * 2001)
    assert long_payload.value.code == "payload_invalid"
    with pytest.raises(PriorityQueueError) as bad_capacity:
        StablePriorityQueue(capacity=0)
    assert bad_capacity.value.code == "capacity_invalid"


def test_capacity_rejects_with_honest_counter():
    queue = StablePriorityQueue(capacity=2)
    assert queue.push("normal", "أول") is True
    assert queue.push("normal", "ثانٍ") is True
    assert queue.push("normal", "ثالث") is False
    snapshot = queue.metrics_snapshot()
    assert snapshot["rejected"] == 1 and snapshot["pending"] == 2


# -- الترتيب ------------------------------------------------------------------

def test_high_first_then_insertion_order_within_priority():
    queue = StablePriorityQueue()
    queue.push("normal", "عادي-أول")
    queue.push("high", "عاجل-لاحق")
    queue.push("normal", "عادي-ثانٍ")
    queue.push("low", "متأخر")
    first = queue.pop()
    assert first is not None and first.payload == "عاجل-لاحق"
    second = queue.pop()
    assert second is not None and second.payload == "عادي-أول"    # تعادل: الأقدم
    third = queue.pop()
    assert third is not None and third.payload == "عادي-ثانٍ"
    fourth = queue.pop()
    assert fourth is not None and fourth.payload == "متأخر"
    assert queue.pop() is None


def test_pending_shows_expected_order_without_mutating():
    queue = StablePriorityQueue()
    queue.push("low", "خلف")
    queue.push("high", "أمام")
    pending = queue.pending()
    assert [item.payload for item in pending] == ["أمام", "خلف"]
    assert len(queue) == 2          # peek/pending لا يخرجان
    assert queue.peek() is not None and queue.peek().payload == "أمام"


def test_sort_key_uses_lexicon_order():
    high = QueueItem(priority="high", payload="ع", arrival=5)
    normal = QueueItem(priority="normal", payload="ع", arrival=0)
    low = QueueItem(priority="low", payload="ع", arrival=0)
    assert high.sort_key < normal.sort_key < low.sort_key


# -- العدادات والعرض -----------------------------------------------------------

def test_metrics_snapshot_accurate():
    queue = StablePriorityQueue(capacity=3)
    queue.push("high", "أ")
    queue.push("low", "ب")
    queue.pop()
    queue.pop()
    snapshot = queue.metrics_snapshot()
    assert snapshot == {"pushed": 2, "popped": 2, "rejected": 0, "pending": 0}


def test_render_queue_deterministic_arabic():
    queue = StablePriorityQueue()
    queue.push("normal", "مهمة عادية")
    queue.push("high", "مهمة عاجلة")
    once = render_queue(queue)
    assert once == render_queue(queue)
    assert once.startswith("طابور الأولوية — معلق: 2 | دخول: 2 | خروج: 0 | رفض: 0")
    assert "- [high] مهمة عاجلة" in once
    assert "- [normal] مهمة عادية" in once
    with pytest.raises(PriorityQueueError):
        render_queue("nope")  # type: ignore[arg-type]
