# -*- coding: utf-8 -*-
"""اختبارات طابور الأولويات والإلغاء التعاوني — نظام #3.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from modules.core.agents.agent_priority_queue import (  # noqa: E402
    AgentPriorityQueue,
    PriorityQueueError,
)


def test_higher_priority_dequeues_first_with_fifo_ties():
    queue = AgentPriorityQueue()
    queue.enqueue('low', 5, 'a')
    queue.enqueue('high1', 1, 'b')
    queue.enqueue('high2', 1, 'c')
    queue.enqueue('mid', 3, 'd')
    order = [queue.dequeue()[0] for _ in range(4)]
    assert order == ['high1', 'high2', 'mid', 'low']
    assert queue.dequeue() is None


def test_enqueue_rejects_invalid_and_duplicates():
    queue = AgentPriorityQueue()
    with pytest.raises(PriorityQueueError):
        queue.enqueue('', 3)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('x', 0)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('x', 10)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('x', 'عالية')
    queue.enqueue('x', 3)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('x', 4)


def test_full_queue_fails_closed_not_silent_drop():
    queue = AgentPriorityQueue(max_size=2)
    queue.enqueue('a', 1)
    queue.enqueue('b', 2)
    with pytest.raises(PriorityQueueError):
        queue.enqueue('c', 3)
    assert queue.depth() == 2


def test_cooperative_cancel_skips_pending():
    queue = AgentPriorityQueue()
    queue.enqueue('a', 1, 'first')
    queue.enqueue('b', 2, 'second')
    assert queue.cancel('a') is True
    assert queue.is_cancelled('a') is True
    pulled = queue.dequeue()
    assert pulled[0] == 'b'  # الموسوم تخطّاه السحب
    assert queue.stats()["cancelled_total"] == 1


def test_cancel_after_dequeue_is_cooperative_flag():
    queue = AgentPriorityQueue()
    queue.enqueue('job', 1, 'work')
    rid, _level, payload = queue.dequeue()
    assert payload == 'work'
    assert queue.cancel(rid) is True  # وسومة للعامل — لا مقاطعة قسرية
    assert queue.is_cancelled(rid) is True
    with pytest.raises(PriorityQueueError):
        queue.enqueue(rid, 2)  # إعادة إدخال ملغى ترفض


def test_cancel_unknown_returns_false_and_validates():
    queue = AgentPriorityQueue()
    assert queue.cancel('ghost') is False
    with pytest.raises(PriorityQueueError):
        queue.cancel('')


def test_stats_tracks_depth_and_cancellations():
    queue = AgentPriorityQueue(max_size=5)
    queue.enqueue('a', 2)
    queue.enqueue('b', 2)
    queue.enqueue('c', 1)
    queue.cancel('b')
    assert queue.stats() == {'depth': 3, 'max_size': 5, 'cancelled_total': 1}
    assert queue.dequeue()[0] == 'c'
    assert queue.depth() == 1