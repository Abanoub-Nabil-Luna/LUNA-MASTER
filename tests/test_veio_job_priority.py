# -*- coding: utf-8 -*-
"""اختبارات طوابير أولويات مهام الوكلاء — الأولوية الأعلى تعمل أولًا، والتعادل FIFO."""
from __future__ import annotations

import time

import pytest

from modules.core.core_foundation.veio_background_jobs import (
    AgentJobError,
    AgentJobRegistry,
)


def test_higher_priority_runs_first_under_contention():
    registry = AgentJobRegistry(max_workers=1, max_jobs=50, max_concurrent_per_owner=10)
    order: list[str] = []
    try:
        for priority, tag in ((0, 'low'), (9, 'high'), (5, 'mid'), (9, 'high2')):
            registry.start('probe', f'job {tag}', 'tester',
                           lambda handle, stop, t=tag: (time.sleep(0.05), order.append(t)),
                           priority=priority)
        registry.wait('tester', list(registry._jobs)[-1], timeout_ms=15_000)
        deadline = time.monotonic() + 10
        while len(order) < 4 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert order[0] == 'low', 'first submitted job (already dequeued) must run first'
        assert order[1:] == ['high', 'high2', 'mid'], f'priority order broken: {order}'
    finally:
        registry.close()


def test_equal_priority_keeps_fifo_order():
    registry = AgentJobRegistry(max_workers=1, max_jobs=50, max_concurrent_per_owner=10)
    order: list[str] = []
    try:
        for i in range(4):
            registry.start('probe', f'job {i}', 'tester',
                           lambda handle, stop, n=i: (time.sleep(0.02), order.append(n)),
                           priority=3)
        deadline = time.monotonic() + 10
        while len(order) < 4 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert order == [0, 1, 2, 3], f'FIFO broken at equal priority: {order}'
    finally:
        registry.close()


def test_priority_clamped_to_valid_range():
    registry = AgentJobRegistry(max_workers=1, max_jobs=50, max_concurrent_per_owner=5)
    try:
        job_id = registry.start('probe', 'clamp high', 'tester',
                                lambda handle, stop: None, priority=99)
        assert registry._jobs[job_id].priority == 9
        job_id = registry.start('probe', 'clamp low', 'tester',
                                lambda handle, stop: None, priority=-7)
        assert registry._jobs[job_id].priority == 0
    finally:
        registry.close()


def test_cancel_before_start_still_works_with_priority_queue():
    registry = AgentJobRegistry(max_workers=1, max_jobs=50, max_concurrent_per_owner=10)
    ran: list[str] = []
    try:
        first = registry.start('probe', 'blocker', 'tester',
                               lambda handle, stop: time.sleep(0.4))
        second = registry.start('probe', 'queued', 'tester',
                                lambda handle, stop: ran.append('ran'))
        outcome = registry.kill('tester', second)
        assert outcome['outcome'] == 'cancelled-before-start'
        registry.wait('tester', first, timeout_ms=10_000)
        assert ran == [], 'cancelled queued job must never run'
    finally:
        registry.close()


def test_default_priority_unchanged_for_existing_callers():
    registry = AgentJobRegistry(max_workers=1, max_jobs=50, max_concurrent_per_owner=5)
    try:
        job_id = registry.start('probe', 'no priority arg', 'tester',
                                lambda handle, stop: None)
        assert registry._jobs[job_id].priority == 0
    finally:
        registry.close()
