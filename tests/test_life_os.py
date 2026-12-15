# -*- coding: utf-8 -*-
"""اختبارات حياة OS (النظام 31): أهداف وروتين فوق الذاكرة اليومية (22)."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_life_os import FEATURE_ID, LifeOS, LifeOSError  # noqa: E402

TODAY = date(2026, 12, 15)


class FakeMemory:
    """ذاكرة يومية زائفة تحاكي واجهة DailyAdaptiveMemory."""

    def __init__(self):
        self.calls = 0

    def prompt_context(self) -> str:
        self.calls += 1
        return "سياق تجريبي من الذاكرة اليومية"


def _clock():
    return TODAY


def _make(tmp_path, memory=None):
    return LifeOS(tmp_path, memory=memory, clock=_clock)


def test_feature_id_matches_system_31():
    assert FEATURE_ID == "LOKY-031"


def test_add_and_list_goal(tmp_path):
    life = _make(tmp_path)
    goal = life.add_goal("تعلم البيانو", target_date="2026-12-20", priority="high")
    assert goal["status"] == "active"
    assert goal["target_date"] == "2026-12-20"
    listed = life.list_goals()
    assert len(listed) == 1 and listed[0]["title"] == "تعلم البيانو"


def test_empty_goal_title_is_rejected(tmp_path):
    life = _make(tmp_path)
    try:
        life.add_goal("   ")
        raise AssertionError("يجب رفض العنوان الفارغ")
    except LifeOSError:
        pass


def test_invalid_priority_and_date_are_rejected(tmp_path):
    life = _make(tmp_path)
    for kwargs in ({"priority": "urgent"}, {"target_date": "20-12-2026"}):
        try:
            life.add_goal("هدف", **kwargs)
            raise AssertionError(f"يجب رفض {kwargs}")
        except LifeOSError:
            pass


def test_complete_goal_and_honest_listing(tmp_path):
    life = _make(tmp_path)
    goal = life.add_goal("هدف أ")
    life.complete_goal(goal["id"])
    assert life.list_goals() == []
    assert len(life.list_goals(include_done=True)) == 1
    done = life.list_goals(include_done=True)[0]
    assert done["done_on"] == "2026-12-15"


def test_unknown_goal_id_raises(tmp_path):
    life = _make(tmp_path)
    try:
        life.complete_goal("G-nope")
        raise AssertionError("يجب رفض معرّف مجهول")
    except LifeOSError:
        pass


def test_routine_check_and_streak(tmp_path):
    life = _make(tmp_path)
    routine = life.add_routine("قراءة 20 دقيقة")
    life.check_routine(routine["id"], day="2026-12-14")
    assert life.routine_streak(routine["id"]) == 1  # الأمس فقط — اليوم لم يُعلَّم
    life.check_routine(routine["id"])  # اليوم
    assert life.routine_streak(routine["id"]) == 2


def test_unknown_routine_id_raises(tmp_path):
    life = _make(tmp_path)
    try:
        life.check_routine("R-nope")
        raise AssertionError("يجب رفض معرّف مجهول")
    except LifeOSError:
        pass


def test_day_brief_honest_on_empty_state(tmp_path):
    life = _make(tmp_path)
    brief = life.day_brief()
    assert "لا أهداف نشطة بعد" in brief
    assert "لا روتين يومي بعد" in brief


def test_day_brief_reports_overdue_goal(tmp_path):
    life = _make(tmp_path)
    life.add_goal("هدف متأخر", target_date="2026-12-01")
    brief = life.day_brief()
    assert "متأخر" in brief


def test_day_brief_uses_injected_memory(tmp_path):
    memory = FakeMemory()
    life = _make(tmp_path, memory=memory)
    life.day_brief()
    assert memory.calls == 1
    assert "سياق تجريبي من الذاكرة اليومية" in life.day_brief()


def test_persistence_across_instances(tmp_path):
    life = _make(tmp_path)
    life.add_goal("هدف محفوظ")
    life.add_routine("روتين محفوظ")
    reopened = _make(tmp_path)
    assert reopened.list_goals()[0]["title"] == "هدف محفوظ"
    assert reopened.list_routines()[0]["title"] == "روتين محفوظ"


def test_corrupted_file_fails_closed_without_overwriting(tmp_path):
    path = tmp_path / "life_os.json"
    original = "ليس json صالح"
    path.write_text(original, encoding="utf-8")
    try:
        _make(tmp_path)
        raise AssertionError("يجب رفض ملف حياة OS التالف")
    except LifeOSError:
        pass
    assert path.read_text(encoding="utf-8") == original


def test_future_routine_checks_are_rejected(tmp_path):
    life = _make(tmp_path)
    routine = life.add_routine("قراءة")
    try:
        life.check_routine(routine["id"], day="2026-12-16")
        raise AssertionError("لا يجوز تسجيل إنجاز مستقبلي")
    except LifeOSError:
        pass
    assert life.routine_streak(routine["id"]) == 0


def test_life_os_rejects_overlong_text_instead_of_silent_truncation(tmp_path):
    life = _make(tmp_path)
    try:
        life.add_goal("م" * 201)
        raise AssertionError("يجب رفض العنوان الطويل")
    except LifeOSError:
        pass
    assert life.list_goals() == []


def test_failed_persistence_rolls_back_all_life_os_mutations(tmp_path):
    life = _make(tmp_path)
    goal = life.add_goal("هدف قائم")
    routine = life.add_routine("روتين قائم")

    def fail_save():
        raise OSError("simulated disk failure")

    life._save = fail_save
    try:
        life.add_goal("هدف لا يحفظ")
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass
    try:
        life.add_routine("روتين لا يحفظ")
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass
    try:
        life.complete_goal(goal["id"])
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass
    try:
        life.check_routine(routine["id"])
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass

    assert [item["title"] for item in life.list_goals(include_done=True)] == ["هدف قائم"]
    assert life.list_goals()[0]["status"] == "active"
    assert [item["title"] for item in life.list_routines()] == ["روتين قائم"]
    assert life._checks == {}



def test_concurrent_goal_writes_keep_every_record(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    life = _make(tmp_path)
    titles = [f"هدف {index}" for index in range(24)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(life.add_goal, titles))
    rows = life.list_goals(include_done=True)
    assert len(rows) == len(titles)
    assert {item["title"] for item in rows} == set(titles)
    reopened = _make(tmp_path)
    assert len(reopened.list_goals(include_done=True)) == len(titles)



def test_rejects_symlinked_storage_directory(tmp_path):
    import pytest
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "life-link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")
    with pytest.raises(LifeOSError, match="رابطًا رمزيًا"):
        LifeOS(link)



def test_two_life_os_instances_do_not_overwrite_each_others_updates(tmp_path):
    first = _make(tmp_path)
    second = _make(tmp_path)
    first.add_goal("هدف النسخة الأولى")
    second.add_goal("هدف النسخة الثانية")

    assert {item["title"] for item in first.list_goals(include_done=True)} == {
        "هدف النسخة الأولى", "هدف النسخة الثانية"
    }
    assert {item["title"] for item in second.list_goals(include_done=True)} == {
        "هدف النسخة الأولى", "هدف النسخة الثانية"
    }
