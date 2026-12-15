# -*- coding: utf-8 -*-
"""اختبارات حلقة التحقق من نتائج وكيل الكمبيوتر — فشل متكرر، تصعيد، إيقاف، تقرير.

بند 3-د: اكتشاف فشل الإجراء، معرفة سببه، تغيير الخطة بعد تكراره، إيقاف المهمة
عندما يستحيل التأكد، وإبلاغ المستخدم بما فشل — كل ذلك بعمليات مزيفة بلا شاشة.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for p in (str(ROOT), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_computer_agent import ComputerAgent  # noqa: E402
from agents.computer_control_facade import ControlLock  # noqa: E402
import luna_gate  # noqa: E402
from modules.foundation.permissions import PermissionManager  # noqa: E402
from modules.integration import ExecutionGate  # noqa: E402


@pytest.fixture(autouse=True)
def _central_gate_with_session_approval():
    """بوابة مركزية مُهيأة بموافقة app_control للجلسة — أفعال الوكيل تعمل فعليًا.

    بلا هذا فكل أصل-وكيل مرفوض fail-closed ولا يصل الفشل إلى السائق أصلًا.
    """
    gate = ExecutionGate(PermissionManager())
    gate.permissions.approvals.grant("app_control", "test session grant", scope="session")
    gate.permissions.approvals.grant("computer_input", "test session grant", scope="session")
    gate.permissions.approvals.grant("computer_screen", "test session grant", scope="session")
    luna_gate.configure(gate)
    yield
    luna_gate.configure(None)


class FakeImage:
    def convert(self, _mode):
        return self

    def copy(self):
        return self

    def thumbnail(self, *_a, **_k):
        return None

    def resize(self, size):
        return FakeImage()

    def tobytes(self):
        return b"fake"

    def save(self, _buf, format=None, quality=None):
        return None


class FakeDriver:
    """سائق بلا شاشة: كل نقر يفشل حتى يُسمح له بالنجاح عبر flag."""

    def __init__(self, fail_clicks: int):
        self.fail_clicks = fail_clicks
        self.clicks = 0

    def size(self):
        return (800, 600)

    def screenshot(self):
        return FakeImage()

    def click(self, x, y, button="left", clicks=1):
        self.clicks += 1
        if self.clicks <= self.fail_clicks:
            raise OSError("لم يُعثر على العنصر: النافذة لم تعد في المقدمة")

    def escape_held(self):
        return False


def _vision_script(script):
    """نموذج رؤية مزيف يعيد الإجراءات بالترتيب ثم يكرر الأخير."""
    calls = {"n": 0}

    def vision(_system, _prompt, _jpeg):
        idx = min(calls["n"], len(script) - 1)
        calls["n"] += 1
        return script[idx]

    return vision


CLICK = '{"thought":"أنقر الزر","action":"click","risk":"low","x":500,"y":300,"target":"الزر"}'
CLICK_ALT = '{"thought":"أنقر موضعًا آخر","action":"click","risk":"low","x":200,"y":150,"target":"مكان آخر"}'
DONE = ('{"thought":"تم","action":"done","risk":"low","summary":"انتهى",'
        '"evidence":"ظهرت رسالة النجاح"}')


def _agent(driver, script, tmp_path, *, control_lock=None, control_lock_timeout=30.0):
    return ComputerAgent(
        driver=driver,
        vision=_vision_script(script),
        confirm=lambda _q: True,
        log_dir=tmp_path,
        max_steps=12,
        max_seconds=60,
        control_lock=control_lock,
        control_lock_timeout=control_lock_timeout,
    )



def test_mutating_computer_action_holds_and_releases_shared_control_lock(tmp_path):
    lock = ControlLock()
    observed = {}

    class LockAwareDriver(FakeDriver):
        def click(self, x, y, button="left", clicks=1):
            observed["owner"] = lock.info()["owner"]
            super().click(x, y, button=button, clicks=clicks)

    driver = LockAwareDriver(fail_clicks=0)
    agent = _agent(driver, [CLICK, DONE], tmp_path, control_lock=lock)
    original_vision = agent.vision

    def lock_aware_vision(*args):
        observed["vision_owner"] = lock.info()["owner"]
        return original_vision(*args)

    agent.vision = lock_aware_vision
    result = agent.run("افتح الإعدادات")

    assert result.startswith("✅")
    assert observed["owner"] == agent.control_owner
    assert observed["vision_owner"] == agent.control_owner
    assert lock.info()["owner"] is None



def test_visual_agent_does_not_capture_or_act_while_another_owner_holds_lock(tmp_path):
    lock = ControlLock()
    lock.acquire("phone-controller", timeout=1.0, ttl=5.0)
    calls = {"screenshots": 0, "vision": 0}

    class CountingDriver(FakeDriver):
        def screenshot(self):
            calls["screenshots"] += 1
            return FakeImage()

    def vision(*_args):
        calls["vision"] += 1
        return DONE

    agent = ComputerAgent(
        driver=CountingDriver(fail_clicks=0),
        vision=vision,
        confirm=lambda _q: True,
        control_lock=lock,
        control_lock_timeout=0.01,
        max_steps=3,
        max_seconds=5,
    )

    result = agent.run("افتح الإعدادات")

    assert result.startswith("⚠️")
    assert calls == {"screenshots": 0, "vision": 0}
    assert lock.info()["owner"] == "phone-controller"
    lock.release("phone-controller")


def test_computer_action_fails_closed_when_shared_control_lock_is_busy(tmp_path):
    lock = ControlLock()
    lock.acquire("other-control-task", timeout=1.0, ttl=5.0)
    driver = FakeDriver(fail_clicks=0)
    agent = _agent(driver, [CLICK], tmp_path, control_lock=lock, control_lock_timeout=0.01)

    result = agent._execute({"action": "click", "x": 500, "y": 300})

    assert result.startswith("refused: another computer-control task")
    assert driver.clicks == 0
    assert lock.info()["owner"] == "other-control-task"
    lock.release("other-control-task")


def test_non_mutating_wait_does_not_hold_shared_control_lock(tmp_path, monkeypatch):
    lock = ControlLock()
    agent = _agent(FakeDriver(fail_clicks=0), [DONE], tmp_path, control_lock=lock)
    monkeypatch.setattr("loky_computer_agent.time.sleep", lambda _seconds: None)

    result = agent._execute({"action": "wait", "seconds": 1})

    assert result == "waited"
    assert lock.info()["owner"] is None

def test_repeated_identical_failure_escalates_then_stops(tmp_path):
    driver = FakeDriver(fail_clicks=99)
    agent = _agent(driver, [CLICK], tmp_path)
    result = agent.run("افتح الإعدادات")
    assert result.startswith("⚠️")
    assert "4 مرات متتالية" in result
    assert agent.last_outcome["status"] == "failed"
    assert agent.last_outcome["exec_errors"] >= 4
    assert agent.last_outcome["last_error_type"] == "OSError"


def test_escalation_directive_enters_history_and_log(tmp_path):
    driver = FakeDriver(fail_clicks=2)
    agent = _agent(driver, [CLICK, CLICK, CLICK_ALT, DONE], tmp_path)
    result = agent.run("افتح الإعدادات")
    assert result.startswith("✅")
    log_text = "\n".join(
        p.read_text(encoding="utf-8") for p in Path(str(tmp_path)).glob("agent_*.jsonl"))
    assert "repeated_action_failure" in log_text
    assert "identical_action_failed_4x" not in log_text


def test_changed_approach_resets_failure_streak(tmp_path):
    driver = FakeDriver(fail_clicks=2)
    agent = _agent(driver, [CLICK, CLICK, CLICK_ALT, DONE], tmp_path)
    result = agent.run("افتح الإعدادات")
    assert result.startswith("✅")
    assert agent.last_outcome["status"] == "completed"
    assert agent.last_outcome["exec_errors"] == 2


def test_success_run_has_no_error_fields_in_outcome(tmp_path):
    driver = FakeDriver(fail_clicks=0)
    agent = _agent(driver, [CLICK, DONE], tmp_path)
    result = agent.run("افتح الإعدادات")
    assert result.startswith("✅")
    assert set(agent.last_outcome) == {"status", "steps", "screen_evidence"}


def test_snapshot_transient_glitch_is_retried(tmp_path, monkeypatch):
    calls = {"n": 0}

    class FlakyDriver(FakeDriver):
        def screenshot(self):
            calls["n"] += 1
            if calls["n"] == 1:
                raise OSError("الشاشة مشغولة")
            return FakeImage()

    agent = _agent(FlakyDriver(0), [DONE], tmp_path)
    monkeypatch.setattr("loky_computer_agent.time.sleep", lambda _s: None)
    result = agent.run("افتح الإعدادات")
    assert result.startswith("✅")
    assert calls["n"] == 2


def test_action_signature_ignores_descriptive_fields():
    a = {"action": "click", "x": 5, "y": 6, "thought": "أفكر", "target": "شيء",
         "risk": "low"}
    b = {"action": "click", "x": 5, "y": 6, "thought": "فكرة مختلفة", "target": "وصف آخر",
         "risk": "high"}
    assert ComputerAgent._action_signature(a) == ComputerAgent._action_signature(b)
    c = dict(a, x=9)
    assert ComputerAgent._action_signature(a) != ComputerAgent._action_signature(c)
