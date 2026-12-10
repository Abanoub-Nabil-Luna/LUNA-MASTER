# -*- coding: utf-8 -*-
"""اختبارات LOKY-121 — إدارة الحوار حسب الموقف."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_dialogue_context as ldc  # noqa: E402


def test_feature_identity():
    assert "LOKY-121" in (ldc.__doc__ or "")


def test_urgent_mode_short_by_rule():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.URGENT)
    assert m.target_length(s) == ldc.SHORT


def test_relaxed_mode_detailed_by_rule():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.RELAXED)
    assert m.target_length(s) == ldc.DETAILED


def test_notifications_force_urgent():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.FOCUSED, unread_notifications=5)
    assert m.resolve_mode(s) == ldc.URGENT
    s2 = ldc.DialogueSituation(mode=ldc.FOCUSED, unread_notifications=2)
    assert m.resolve_mode(s2) == ldc.FOCUSED


def test_unknown_mode_rejected():
    m = ldc.SituationalDialogueManager()
    try:
        m.resolve_mode(ldc.DialogueSituation(mode="وضع_شبح"))
        assert False
    except ValueError:
        pass


def test_detailed_deferred_in_urgent():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.URGENT)
    p = m.plan_response(s, requested=ldc.DETAILED)
    assert p["target_length"] == ldc.SHORT
    assert any("مؤجل" in d for d in p["deferred"])


def test_not_interruptible_shortens_and_defers():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.FOCUSED, interruptible=False)
    p = m.plan_response(s)
    assert p["target_length"] == ldc.SHORT
    assert any("غير قابل للمقاطعة" in d for d in p["deferred"])


def test_night_defers_notifications():
    m = ldc.SituationalDialogueManager()
    s = ldc.DialogueSituation(mode=ldc.NIGHT, unread_notifications=1)
    p = m.plan_response(s)
    assert any("الصباح" in d for d in p["deferred"])
    assert p["target_length"] == ldc.SHORT


def test_history_and_summary():
    m = ldc.SituationalDialogueManager()
    m.plan_response(ldc.DialogueSituation(mode=ldc.FOCUSED))
    m.plan_response(ldc.DialogueSituation(mode=ldc.FOCUSED))
    m.plan_response(ldc.DialogueSituation(mode=ldc.URGENT))
    assert m.summary() == {ldc.FOCUSED: 2, ldc.URGENT: 1}
    assert len(m.history()) == 3
