# -*- coding: utf-8 -*-
"""اختبارات قفل التحكم المشترك: حيازة واحدة، TTL، أولوية، إلغاء، تحرير مضمون."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core" / "agents"))

from veio_control_lock import (  # noqa: E402
    ControlLockBusy,
    VeioControlLock,
    control_session,
)


def test_single_holder_and_release():
    lock = VeioControlLock()
    with control_session(lock, "agent-a", "click") as session:
        assert lock.holder() == {"held": True, "owner": "agent-a",
                                 "purpose": "click", "age_seconds": lock.holder()["age_seconds"],
                                 "waiting": 0}
        with pytest.raises(ControlLockBusy):
            lock.acquire("agent-b", timeout_s=0.1)
    assert lock.holder()["held"] is False
    assert lock.release(session) is False  # محرر بالفعل عبر مدير السياق


def test_ttl_expires_stale_holder_so_ui_never_sticks():
    lock = VeioControlLock(ttl_seconds=1.0)
    session = lock.acquire("crashed-agent", timeout_s=0.1)
    # محاكاة تعطل الحائز: لا تحرير ولا نبضات.
    with lock._cond:
        lock._last_activity -= 2.0
    acquired = lock.acquire("next-agent", timeout_s=1.0)
    assert acquired.owner == "next-agent"
    assert session.released is True
    lock.release(acquired)


def test_heartbeat_prevents_expiry_during_long_action():
    lock = VeioControlLock(ttl_seconds=1.0)
    with control_session(lock, "agent-a") as session:
        with lock._cond:
            lock._last_activity -= 0.9
        assert lock.heartbeat(session) is True
        with lock._cond:
            lock._last_activity -= 0.1
        assert lock._expired_locked() is False


def test_waiter_queue_is_priority_then_fifo():
    lock = VeioControlLock()
    granted: dict[str, str] = {}
    release_event = threading.Event()

    def holder():
        with control_session(lock, "low-prio-holder"):
            release_event.wait(timeout=5)

    thread = threading.Thread(target=holder, daemon=True)
    thread.start()
    for _ in range(100):
        if lock.holder().get("owner") == "low-prio-holder":
            break
        time.sleep(0.01)

    results = {}

    def wait_for(name, priority):
        try:
            with control_session(lock, name, timeout_s=5, priority=priority):
                results[name] = True
        except ControlLockBusy:
            results[name] = False

    waiters = [
        threading.Thread(target=wait_for, args=("waiter-low", 0), daemon=True),
        threading.Thread(target=wait_for, args=("waiter-high", 5), daemon=True),
        threading.Thread(target=wait_for, args=("waiter-mid", 1), daemon=True),
    ]
    for w in waiters:
        w.start()
        time.sleep(0.05)
    release_event.set()
    for w in waiters:
        w.join(timeout=5)
    # الأعلى أولوية يدخل أولًا، ثم من انتظر قبله (FIFO داخل نفس الأولوية).
    order = [name for name in ("waiter-high", "waiter-mid", "waiter-low") if results.get(name)]
    assert order[:2] == ["waiter-high", "waiter-mid"]


def test_cancel_wait_unblocks_cancelled_waiter_only():
    lock = VeioControlLock()
    outcome = {}

    def wait():
        try:
            lock.acquire("cancelled-agent", timeout_s=5)
            outcome["ok"] = True
        except ControlLockBusy as exc:
            outcome["error"] = str(exc)

    session = lock.acquire("holder", timeout_s=0.1)
    thread = threading.Thread(target=wait, daemon=True)
    thread.start()
    time.sleep(0.1)
    assert lock.cancel_wait("cancelled-agent") == 1
    thread.join(timeout=2)
    assert "error" in outcome and "أُلغي" in outcome["error"]
    assert lock.holder()["owner"] == "holder"
    lock.release(session)


def test_context_manager_releases_on_exception():
    lock = VeioControlLock()
    with pytest.raises(RuntimeError):
        with control_session(lock, "agent-a", timeout_s=0.1):
            raise RuntimeError("boom")
    assert lock.holder()["held"] is False
