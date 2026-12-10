# -*- coding: utf-8 -*-
"""اختبارات LOKY-084 — مدير جلسات العمل (بوقت محقون)."""
from __future__ import annotations
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_work_sessions as lws  # noqa: E402

T0 = datetime(2026, 12, 10, 9, 0, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self, start):
        self.t = start

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t = self.t + timedelta(seconds=seconds)


def test_feature_identity():
    assert "LOKY-084" in (lws.__doc__ or "")


def test_full_session_duration():
    c = Clock(T0)
    m = lws.WorkSessionManager(now=c)
    assert m.start("مذاكرة رياضيات")["status"] == "ok"
    c.advance(1500)
    out = m.stop()
    assert out["status"] == "ok" and out["session"]["seconds"] == 1500.0
    assert m.total_seconds() == 1500.0


def test_pause_resume_excludes_paused_time():
    c = Clock(T0)
    m = lws.WorkSessionManager(now=c)
    m.start("عمل")
    c.advance(600)
    m.pause()
    c.advance(300)  # وقت الإيقاف المؤقت لا يُحتسب
    m.resume()
    c.advance(600)
    out = m.stop()
    assert out["session"]["seconds"] == 1200.0


def test_double_start_is_rejected():
    m = lws.WorkSessionManager(now=Clock(T0))
    m.start("أولى")
    assert m.start("ثانية")["status"] == "error_already_active"


def test_stop_without_session_is_honest():
    assert lws.WorkSessionManager(now=Clock(T0)).stop()["status"] == "error_no_active_session"
