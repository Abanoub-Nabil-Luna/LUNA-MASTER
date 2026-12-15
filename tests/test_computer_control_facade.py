from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "agents"))

from computer_control_facade import (  # noqa: E402
    ComputerControlFacade,
    ControlLock,
    ControlLockTimeout,
    FacadeError,
    default_engines,
)


class FakeEngine:
    def __init__(self, result=None, error=False, on_execute=None):
        self.result = result if result is not None else {"ok": True, "detail": "تم"}
        self.error = error
        self.on_execute = on_execute
        self.calls = []

    def execute(self, action):
        self.calls.append(action)
        if self.on_execute is not None:
            self.on_execute(action)
        if self.error:
            raise RuntimeError("engine down")
        return dict(self.result)


def make_facade(engine, capabilities):
    facade = ComputerControlFacade(engines={})
    facade.register_engine("native", engine, capabilities)
    return facade


def test_lock_is_exclusive_and_reentrant_for_same_owner():
    lock = ControlLock()
    lock.acquire("a", timeout=1.0, ttl=5.0)
    assert lock.info()["owner"] == "a"
    assert lock.acquire("a", timeout=1.0) is True  # إعادة دخول بنفس المالك
    with pytest.raises(ControlLockTimeout):
        lock.acquire("b", timeout=0.2)
    assert lock.release("b") is False
    assert lock.release("a") is True
    assert lock.info()["owner"] is None


def test_lock_expiry_frees_stalled_owner():
    lock = ControlLock()
    lock.acquire("agent-stuck", timeout=1.0, ttl=0.2)
    time.sleep(0.35)
    lock.acquire("next-agent", timeout=1.0, ttl=5.0)
    assert lock.info()["owner"] == "next-agent"


def test_priority_serving_after_release():
    lock = ControlLock()
    order = []
    lock.acquire("low", timeout=1.0, ttl=5.0)
    acquired = threading.Event()

    def high_waiter():
        lock.acquire("high", priority=10, timeout=5.0, ttl=5.0)
        order.append("high")
        acquired.set()

    def low_waiter():
        time.sleep(0.05)
        lock.acquire("low2", priority=0, timeout=5.0, ttl=5.0)
        order.append("low2")

    t_high = threading.Thread(target=high_waiter)
    t_low = threading.Thread(target=low_waiter)
    t_high.start()
    t_low.start()
    time.sleep(0.15)
    lock.release("low")
    assert acquired.wait(timeout=5.0)
    t_high.join(timeout=5.0)
    lock.release("high")
    t_low.join(timeout=5.0)
    lock.release("low2")
    assert order[0] == "high"


def test_facade_rejects_without_registered_engine():
    facade = ComputerControlFacade(engines={})
    with pytest.raises(FacadeError):
        facade.execute({"kind": "click", "x": 1, "y": 2})


def test_read_actions_do_not_hold_input_lock():
    seen = {}

    def on_execute(action):
        seen["owner"] = facade.lock.info()["owner"]

    engine = FakeEngine({"ok": True, "detail": "نص"}, on_execute=on_execute)
    facade = make_facade(engine, {"read"})
    report = facade.execute({"kind": "read"})
    assert report["ok"] is True and report["verified"] is None
    assert seen["owner"] is None  # القراءة لا تحجز قفل الإدخال


def test_input_action_holds_and_releases_shared_lock():
    seen = {}

    def on_execute(action):
        seen["owner"] = facade.lock.info()["owner"]

    engine = FakeEngine({"ok": True, "detail": "كُتب"}, on_execute=on_execute)
    facade = make_facade(engine, {"type"})
    report = facade.execute({"kind": "type", "text": "مرحبا"},
                            owner="agent-1", verify=lambda r: True)
    assert report["ok"] is True and report["verified"] is True
    assert seen["owner"] == "agent-1"
    assert facade.lock.info()["owner"] is None  # تحرير بعد النجاح


def test_failed_verification_retries_then_reports_honestly():
    checks = {"n": 0}

    def verify(result):
        checks["n"] += 1
        return False  # الحالة المطلوبة لم تحدث

    engine = FakeEngine({"ok": True, "detail": "أُرسل الأمر فقط"})
    facade = make_facade(engine, {"click"})
    report = facade.execute({"kind": "click", "x": 5, "y": 5},
                            owner="agent-2", verify=verify, max_attempts=2)
    assert report["ok"] is True
    assert report["verified"] is False
    assert report["attempts"] == 2 and checks["n"] == 2
    assert facade.lock.info()["owner"] is None  # تحرير بعد الفشل أيضًا


def test_engine_failure_releases_lock_and_reports():
    engine = FakeEngine(error=True)
    facade = make_facade(engine, {"type"})
    report = facade.execute({"kind": "type", "text": "x"}, owner="agent-3",
                            verify=lambda r: True)
    assert report["ok"] is False
    assert report["error"] == "RuntimeError"
    assert facade.lock.info()["owner"] is None


def test_missing_verifier_is_reported_not_claimed():
    engine = FakeEngine({"ok": True, "detail": "أُرسل"})
    facade = make_facade(engine, {"type"})
    report = facade.execute({"kind": "type", "text": "x"}, owner="agent-4")
    assert report["ok"] is True
    assert report["verified"] is None
    assert report["note"] == "unverified_no_verifier"


def test_default_engines_returns_registry_dict():
    assert isinstance(default_engines(), dict)


def test_default_native_engine_advertises_only_implemented_kinds():
    native = default_engines().get("native")
    if native is None:
        pytest.skip("Windows native engine is unavailable on this platform")
    assert set(native["capabilities"]) == {
        "send_keys", "invoke", "set_text", "focus", "window", "read"
    }
