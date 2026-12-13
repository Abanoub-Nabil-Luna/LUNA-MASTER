"""Persona-profile memory policy on DailyAdaptiveMemory (بند 12 — صلاحيات الذاكرة).

The persona profile is the single allowlist for what LUNA's daily memory may
keep. Ungranted kinds are never written; retention only expires items created
after the policy became active; activating a policy never modifies existing
data.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import loky_daily_memory as module
from loky_daily_memory import DailyAdaptiveMemory

_REAL_NOW = module._now


class _Clock:
    def __init__(self, start: datetime):
        self.value = start

    def __call__(self) -> datetime:
        return self.value


def test_without_policy_memory_behaves_as_before(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    memory.add_preference("أحب الإجابات المختصرة")
    memory.observe_message("مش كده قصدي، كنت أقصد الاختصار")
    raw = memory.path.read_text(encoding="utf-8")
    assert "أحب الإجابات المختصرة" in raw
    assert '"corrections": 1' in raw
    assert memory.policy_snapshot()["grants"] is None


def test_policy_activation_never_touches_existing_data(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    memory.add_preference("تفضيل قديم محفوظ قبل الربط")
    before = memory.path.read_bytes()
    snapshot = memory.set_policy(frozenset({"preferences", "corrections"}),
                                 {"preferences": "until_deleted", "corrections": "until_deleted"})
    assert snapshot["grants"] == ["corrections", "preferences"]
    assert memory.path.read_bytes() == before
    assert "تفضيل قديم محفوظ قبل الربط" in memory.preferences_text()


def test_ungranted_kinds_are_refused_without_writing(tmp_path):
    memory = DailyAdaptiveMemory(tmp_path)
    memory.observe_message("رسالة عادية")
    before = memory.path.read_bytes()
    memory.set_policy(frozenset({"corrections"}))
    result = memory.add_preference("تفضيل غير مصرّح به")
    assert "غير مصرّح" in result
    assert memory.path.read_bytes() == before
    memory.set_policy(frozenset({"preferences"}))
    memory.observe_message("مش كده قصدي، كنت أقصد التفاصيل")
    raw = memory.path.read_text(encoding="utf-8")
    assert '"messages": 2' in raw
    assert '"corrections": 0' in raw


def test_retention_expires_only_post_policy_preferences(tmp_path):
    clock = _Clock(datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc))
    module._now = clock
    try:
        memory = DailyAdaptiveMemory(tmp_path)
        memory.add_preference("تفضيل قديم قبل التنشيط")
        clock.value += timedelta(days=2)
        memory.set_policy(frozenset({"preferences"}), {"preferences": "days:3"})
        clock.value += timedelta(days=5)
        memory.add_preference("تفضيل جديد بعد التنشيط")
        assert "تفضيل قديم قبل التنشيط" in memory.preferences_text()
        assert "تفضيل جديد بعد التنشيط" in memory.preferences_text()
        clock.value += timedelta(days=4)
        memory.add_preference("تفضيل أحدث")
        text = memory.preferences_text()
        assert "تفضيل قديم قبل التنشيط" in text
        assert "تفضيل جديد بعد التنشيط" not in text
        assert "تفضيل أحدث" in text
    finally:
        module._now = _REAL_NOW
