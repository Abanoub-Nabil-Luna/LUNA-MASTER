# -*- coding: utf-8 -*-
"""تكامل قفل التحكم المشترك مع الوكيل البصري وأدوات الشاشة.

يغطي: كل إجراء فيزيائي في ComputerAgent يمر بالقفل، وتصادم وكيلين على
نفس الماوس يُرفض fail-closed، والتحرير يتم حتى عند فشل الإجراء.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for path in (CORE, CORE / "agents", CORE / "core_foundation"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from loky_computer_agent import ComputerAgent  # noqa: E402
from veio_control_lock import (  # noqa: E402
    ControlLockBusy,
    VeioControlLock,
    control_session,
)


class FakeDriver:
    def size(self):
        return (1000, 800)

    def move(self, x, y):
        self.calls.append(("move", x, y))

    def click(self, x, y, button="left", clicks=1):
        self.calls.append(("click", x, y, button, clicks))

    def type_text(self, text):
        self.calls.append(("type", text))


def make_agent(lock):
    agent = ComputerAgent.__new__(ComputerAgent)
    agent.log_path = None
    agent.driver = FakeDriver()
    agent.driver.calls = []
    agent.control_lock = lock
    agent.control_lock_timeout = 0.3
    agent._gate_input = lambda act: None  # بوابة الصلاحيات تُختبر في ملفاتها؛ هنا نختبر القفل فقط
    return agent


def test_every_physical_action_acquires_and_releases_shared_lock():
    lock = VeioControlLock()
    agent = make_agent(lock)
    agent._execute({"action": "click", "x": 500, "y": 500})
    agent._execute({"action": "type", "text": "مرحبا"})
    assert lock.holder()["held"] is False
    assert agent.driver.calls[0][0] == "click"
    assert agent.driver.calls[1][0] == "type"


def test_busy_lock_blocks_physical_action_fail_closed():
    lock = VeioControlLock()
    agent = make_agent(lock)
    with control_session(lock, "other-agent", timeout_s=0.1):
        with pytest.raises(ControlLockBusy):
            agent._execute({"action": "click", "x": 500, "y": 500})
        # رُفض الإجراء قبل أي حركة فعلية للماوس، والحائز الأصلي ما زال محتفظًا.
        assert agent.driver.calls == []
        assert lock.holder()["held"] is True


def test_agent_action_releases_lock_when_driver_fails():
    lock = VeioControlLock()
    agent = make_agent(lock)

    def broken_click(x, y, button="left", clicks=1):
        raise RuntimeError("driver exploded")

    agent.driver.click = broken_click
    with pytest.raises(RuntimeError):
        agent._execute({"action": "click", "x": 10, "y": 10})
    assert lock.holder()["held"] is False
