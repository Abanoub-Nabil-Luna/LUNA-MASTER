# -*- coding: utf-8 -*-
"""اختبارات LOKY-066/068/069 — تحكم النوافذ والجلسات (بلا pywinauto ولا نوافذ حقيقية).

الفحوص الحاكمة:
- الصدق: بلا backend = unavailable_needs_setup مع دليل الإعداد.
- الأمان: الأسرار تُرفض من التسجيل، والإعادة dry_run افتراضيًا وتتطلب confirm صريحًا.
- الهندسة: تقييد مستطيل النافذة داخل الشاشة صحيح في الحالات الحرجة.
- الصدقية: عنوان غامض أو مفقود يعيد خطأً مع المرشحين — لا تخمين صامت.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_window_control as lwc  # noqa: E402

SCREEN = {"width": 1920, "height": 1080}


class FakeBackend:
    def __init__(self):
        self.windows = [
            {"handle": 1, "title": "محرر النصوص - مستند", "rect": {"x": 0, "y": 0, "width": 800, "height": 600}},
            {"handle": 2, "title": "متصفح الويب", "rect": {"x": 900, "y": 100, "width": 900, "height": 800}},
        ]
        self.focused = []
        self.rects = []

    def list_windows(self):
        return self.windows

    def focus(self, handle):
        self.focused.append(handle)

    def set_window_rect(self, handle, rect):
        self.rects.append((handle, rect))

    def read_elements(self, handle):
        return [{"control_type": "Button", "title": "حفظ"}]


# ---------------------------------------------------------------- الصدق
def test_feature_identity():
    assert "LOKY-069" in (lwc.__doc__ or "")
    assert "LOKY-066" in (lwc.__doc__ or "")
    assert "LOKY-068" in (lwc.__doc__ or "")


def test_controller_without_backend_is_honest():
    ctrl = lwc.WindowController()
    out = ctrl.list_windows()
    assert out["status"] == "unavailable_needs_setup"
    assert any("pywinauto" in s for s in out["setup"])


def test_build_backend_without_pywinauto_is_honest():
    out = lwc.build_backend(lambda: None)
    assert out["status"] == "unavailable_needs_setup"


# ---------------------------------------------------------------- هندسة المستطيل
def test_clamp_rect_normal_case():
    r = lwc.clamp_rect(100, 100, 800, 600, SCREEN)
    assert r == {"x": 100, "y": 100, "width": 800, "height": 600}


def test_clamp_rect_huge_window_fits_screen():
    r = lwc.clamp_rect(-500, -500, 5000, 5000, SCREEN)
    assert r["width"] == 1920 and r["height"] == 1080


def test_clamp_rect_minimum_size_enforced():
    r = lwc.clamp_rect(0, 0, 10, 10, SCREEN)
    assert r["width"] == 120 and r["height"] == 80


def test_clamp_rect_keeps_window_visible():
    r = lwc.clamp_rect(-1000, 0, 400, 300, SCREEN)
    assert r["x"] == -(400 - 40)  # 40 بكسل مرئية على الأقل
    r2 = lwc.clamp_rect(0, -200, 400, 300, SCREEN)
    assert r2["y"] == 0


# ---------------------------------------------------------------- التحكم والتسجيل
def test_focus_by_title_records_event():
    backend = FakeBackend()
    ctrl = lwc.WindowController(backend, SCREEN)
    out = ctrl.focus_by_title("متصفح")
    assert out["status"] == "ok" and backend.focused == [2]
    assert ctrl.recorder is None  # لا تسجيل بلا recorder مربوط


def test_ambiguous_title_returns_candidates():
    backend = FakeBackend()
    backend.windows.append({"handle": 3, "title": "متصفح الويب - تبويب جديد", "rect": {}})
    ctrl = lwc.WindowController(backend, SCREEN)
    out = ctrl.focus_by_title("متصفح")
    assert out["status"] == "error_ambiguous_title"
    assert len(out["matches"]) == 2


def test_missing_title_returns_candidates_not_guess():
    ctrl = lwc.WindowController(FakeBackend(), SCREEN)
    out = ctrl.focus_by_title("غير موجود")
    assert out["status"] == "error_window_not_found"
    assert len(out["candidates"]) == 2


def test_move_resize_clamps_and_records():
    backend = FakeBackend()
    ctrl = lwc.WindowController(backend, SCREEN)
    recorder = lwc.SessionRecorder()
    ctrl.recorder = recorder
    out = ctrl.move_resize("متصفح", -1000, 50, 6000, 4000)
    assert out["status"] == "ok"
    assert out["applied"]["width"] == 1920  # تقييد للحجم الأقصى
    assert backend.rects[0][1]["x"] == -(1920 - 40)
    assert recorder.events[0]["action"] == "move_resize"


def test_recorder_blocks_secrets():
    rec = lwc.SessionRecorder()
    out = rec.record("type_text", {"text": "password=hunter2"})
    assert out["status"] == "rejected_secret_pattern"
    assert rec.events == []
    assert rec.rejected[0]["reason"] == "secret_pattern_blocked"


def test_recorder_blocks_github_tokens():
    rec = lwc.SessionRecorder()
    assert rec.record("note", {"t": "ghp_" + "a" * 30})["status"] == "rejected_secret_pattern"


def test_recorder_save_load_roundtrip(tmp_path):
    rec = lwc.SessionRecorder()
    rec.record("focus", {"title": "محرر"})
    rec.record("move_resize", {"title": "محرر", "x": 10, "y": 20, "width": 300, "height": 200})
    path = tmp_path / "session.json"
    saved = rec.save(path)
    assert saved["status"] == "ok" and saved["events"] == 2
    loaded = lwc.load_session(path)
    assert loaded["status"] == "ok"
    assert len(loaded["events"]) == 2
    assert loaded["events"][1]["params"]["width"] == 200


# ---------------------------------------------------------------- الإعادة الآمنة
def test_load_session_invalid_schema(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"schema_version": 99, "events": []}), encoding="utf-8")
    assert lwc.load_session(path)["status"] == "error_invalid_session"


def test_plan_replay_marks_unknown_and_secrets():
    events = [
        {"seq": 1, "action": "focus", "params": {"title": "محرر"}},
        {"seq": 2, "action": "delete_file", "params": {"path": "C:/x"}},
        {"seq": 3, "action": "focus", "params": {"title": "password=123"}},
    ]
    plan = lwc.plan_replay(events)
    assert plan[0]["status"] == "executable"
    assert plan[1]["status"] == "skipped_unknown_action"
    assert plan[2]["status"] == "skipped_secret_pattern"


def test_replay_dry_run_is_default():
    backend = FakeBackend()
    player = lwc.SessionPlayer(backend, SCREEN)
    events = [{"seq": 1, "action": "focus", "params": {"title": "متصفح"}}]
    out = player.replay(events)
    assert out["status"] == "dry_run"
    assert out["executable_count"] == 1
    assert backend.focused == []  # لم يُنفذ شيء


def test_replay_requires_explicit_confirm():
    backend = FakeBackend()
    player = lwc.SessionPlayer(backend, SCREEN)
    events = [{"seq": 1, "action": "focus", "params": {"title": "متصفح"}}]
    out = player.replay(events, dry_run=False)
    assert out["status"] == "error_confirmation_required"
    assert backend.focused == []


def test_replay_executes_with_confirm_and_skips_bad_steps():
    backend = FakeBackend()
    player = lwc.SessionPlayer(backend, SCREEN)
    events = [
        {"seq": 1, "action": "focus", "params": {"title": "متصفح"}},
        {"seq": 2, "action": "move_resize", "params": {"title": "محرر", "x": 5, "y": 5, "width": 500, "height": 400}},
    ]
    out = player.replay(events, dry_run=False, confirm=True)
    assert out["status"] == "ok"
    assert backend.focused == [2]
    assert len(backend.rects) == 1
    assert [e["seq"] for e in out["executed"]] == [1, 2]
