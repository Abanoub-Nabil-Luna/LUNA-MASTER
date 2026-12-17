# -*- coding: utf-8 -*-
"""اختبارات طابور أولويات الوكلاء — الترتيب، الإلغاء التعاوني، وواجهة الحالة."""
from __future__ import annotations

import pytest

from modules.core.agents.agent_priority_queue import (AgentPriorityQueue,
                                                      PriorityQueueError)


def test_priority_order_with_fifo_within_level():
    queue = AgentPriorityQueue()
    queue.enqueue('a-low', 9)
    queue.enqueue('b-high', 1)
    queue.enqueue('c-high', 1)
    queue.enqueue('d-mid', 5)
    assert queue.pending_ids() == ['b-high', 'c-high', 'd-mid', 'a-low']
    assert [queue.dequeue()[0] for _ in range(4)] == [
        'b-high', 'c-high', 'd-mid', 'a-low']
    assert queue.dequeue() is None


def test_enqueue_rejects_duplicate_invalid_and_full():
    queue = AgentPriorityQueue(max_size=2)
    queue.enqueue('one', 1)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('one', 1)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('bad priority', 0)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('bad priority', 10)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('', 5)
    queue.enqueue('two', 9)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('three', 5)  # امتلاء صريح لا إسقاط صامت
    assert queue.contains('one') and queue.contains('two')
    assert not queue.contains('three')


def test_cooperative_cancel_skips_on_dequeue():
    queue = AgentPriorityQueue()
    queue.enqueue('keep', 5)
    queue.enqueue('drop', 1)
    assert queue.cancel('drop') is True
    assert queue.is_cancelled('drop')
    request_id, level, _payload = queue.dequeue()
    assert request_id == 'keep' and level == 5
    assert queue.dequeue() is None
    # إلغاء معرف غير موجود: صريح لا صامت.
    assert queue.cancel('never-existed') is False


def test_cancel_only_applies_to_pending_or_marked_requests():
    """عقد الإلغاء: يوسم المنتظر ويتخطاه عند السحب. المنسحب بلا وسم سابق
    ليس للطابور — إلغاء الجاري مسؤولية مسار التنفيذ (DurableRunner عبر المنسق)."""
    queue = AgentPriorityQueue()
    queue.enqueue('victim', 1)
    queue.enqueue('plain', 2)
    assert queue.cancel('never-existed') is False
    assert queue.cancel('victim') is True       # وسم وهو منتظر
    assert queue.dequeue()[0] == 'plain'        # الموسوم يتخطى عند السحب
    assert queue.dequeue() is None              # لا يعاد الموسوم
    queue2 = AgentPriorityQueue()
    queue2.enqueue('held', 1)
    queue2.dequeue()
    assert queue2.cancel('held') is False       # منسحب بلا وسم سابق


def test_contains_and_pending_ids_do_not_mutate_queue():
    queue = AgentPriorityQueue()
    queue.enqueue('a', 2)
    queue.enqueue('b', 1)
    assert queue.pending_ids() == ['b', 'a']
    assert queue.contains('a')
    assert queue.depth() == 2
    assert queue.stats() == {'depth': 2, 'max_size': 200, 'cancelled_total': 0}


def test_payload_roundtrip_through_queue():
    queue = AgentPriorityQueue()
    queue.enqueue('with-payload', 3, payload={'goal': 'x'})
    _rid, _level, payload = queue.dequeue()
    assert payload == {'goal': 'x'}
