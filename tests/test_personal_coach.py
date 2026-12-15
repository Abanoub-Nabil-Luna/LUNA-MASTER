# -*- coding: utf-8 -*-
"""اختبارات المدرّب الشخصي (النظام 44): مهارات فوق حياة OS (31)."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_life_os import LifeOS  # noqa: E402
from features.loky_personal_coach import FEATURE_ID, CoachError, SkillCoach  # noqa: E402

TODAY = date(2026, 12, 15)


def _clock():
    return TODAY


def _make(tmp_path):
    life = LifeOS(tmp_path, clock=_clock)
    return life, SkillCoach(tmp_path, life, clock=_clock)


def test_feature_id_matches_system_44():
    assert FEATURE_ID == "LOKY-044"


def test_coach_requires_life_os(tmp_path):
    try:
        SkillCoach(tmp_path, None)
        raise AssertionError("يجب رفض مدرّب بلا حياة OS")
    except CoachError:
        pass


def test_add_skill_default_and_validation(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("عزف الجيتار")
    assert skill["weekly_target"] == 3 and skill["routine_id"] is None
    for bad in (0, 8, True, "3"):
        try:
            coach.add_skill("مهارة", weekly_target=bad)
            raise AssertionError(f"يجب رفض هدف أسبوعي {bad!r}")
        except CoachError:
            pass


def test_log_practice_and_unknown_skill(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("رسم")
    session = coach.log_practice(skill["id"], 45, note="منظر طبيعي")
    assert session["minutes"] == 45 and session["day"] == "2026-12-15"
    try:
        coach.log_practice("S-nope", 30)
        raise AssertionError("يجب رفض مهارة مجهولة")
    except CoachError:
        pass
    try:
        coach.log_practice(skill["id"], 0)
        raise AssertionError("يجب رفض مدة غير صالحة")
    except CoachError:
        pass


def test_weekly_report_counts_and_honest_shortfall(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("برمجة", weekly_target=3)
    for minutes in (30, 20):
        coach.log_practice(skill["id"], minutes)
    report = coach.weekly_report()
    item = report["skills"][0]
    assert item["sessions"] == 2 and item["minutes"] == 50
    assert item["met"] is False  # نقص جلسة — يُقال بصدق


def test_weekly_report_met_when_target_reached(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("قراءة", weekly_target=2)
    coach.log_practice(skill["id"], 15)
    coach.log_practice(skill["id"], 25)
    assert coach.weekly_report()["skills"][0]["met"] is True


def test_report_text_mentions_shortfall(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("سباحة", weekly_target=4)
    coach.log_practice(skill["id"], 40)
    text = coach.report_text()
    assert "نقص: 3 جلسة" in text
    assert "40 دقيقة" in text


def test_report_text_honest_when_no_skills(tmp_path):
    _, coach = _make(tmp_path)
    assert "لا مهارات مسجلة بعد" in coach.report_text()


def test_attach_routine_creates_once_in_life_os(tmp_path):
    life, coach = _make(tmp_path)
    skill = coach.add_skill("مذاكرة إنجليزي")
    first = coach.attach_routine(skill["id"])
    assert first["created"] is True
    again = coach.attach_routine(skill["id"])
    assert again["created"] is False and again["routine_id"] == first["routine_id"]
    routines = life.list_routines()
    assert len(routines) == 1
    assert routines[0]["title"] == "تدريب: مذاكرة إنجليزي"


def test_persistence_across_instances(tmp_path):
    life, coach = _make(tmp_path)
    skill = coach.add_skill("خط عربي")
    coach.log_practice(skill["id"], 20)
    reopened = SkillCoach(tmp_path, life, clock=_clock)
    assert reopened.list_skills()[0]["name"] == "خط عربي"
    assert reopened.weekly_report()["skills"][0]["sessions"] == 1


def test_corrupt_coach_store_fails_closed_without_overwriting(tmp_path):
    life, coach = _make(tmp_path)
    path = tmp_path / "skill_coach.json"
    original = "broken coach data"
    path.write_text(original, encoding="utf-8")
    try:
        SkillCoach(tmp_path, life, clock=_clock)
        raise AssertionError("يجب رفض ملف المدرّب التالف")
    except CoachError:
        pass
    assert path.read_text(encoding="utf-8") == original


def test_coach_rejects_long_names_and_notes_without_truncating(tmp_path):
    _, coach = _make(tmp_path)
    try:
        coach.add_skill("م" * 121)
        raise AssertionError("يجب رفض الاسم الطويل")
    except CoachError:
        pass
    skill = coach.add_skill("تصميم")
    try:
        coach.log_practice(skill["id"], 20, note="م" * 201)
        raise AssertionError("يجب رفض الملاحظة الطويلة")
    except CoachError:
        pass
    assert coach.weekly_report()["skills"][0]["sessions"] == 0


def test_failed_persistence_rolls_back_skill_and_practice_mutations(tmp_path):
    _, coach = _make(tmp_path)
    skill = coach.add_skill("مهارة قائمة")

    def fail_save():
        raise OSError("simulated disk failure")

    coach._save = fail_save
    try:
        coach.add_skill("مهارة لا تحفظ")
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass
    try:
        coach.log_practice(skill["id"], 30)
        raise AssertionError("يجب أن يفشل الحفظ")
    except OSError:
        pass

    assert [item["name"] for item in coach.list_skills()] == ["مهارة قائمة"]
    assert coach.weekly_report()["skills"][0]["sessions"] == 0



def test_failed_coach_save_removes_the_new_life_os_routine(tmp_path):
    life, coach = _make(tmp_path)
    skill = coach.add_skill("مهارة")
    def fail_save():
        raise OSError("simulated coach store failure")
    coach._save = fail_save
    try:
        coach.attach_routine(skill["id"])
        raise AssertionError("يجب أن يفشل حفظ رابط الروتين")
    except OSError:
        pass
    assert coach.list_skills()[0]["routine_id"] is None
    assert life.list_routines() == []



def test_concurrent_practice_writes_keep_every_session(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    _, coach = _make(tmp_path)
    skill = coach.add_skill("تدريب متزامن")
    minutes = list(range(1, 25))
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda value: coach.log_practice(skill["id"], value), minutes))
    report = coach.weekly_report()
    assert report["skills"][0]["sessions"] == len(minutes)
    assert report["skills"][0]["minutes"] == sum(minutes)



def test_rejects_symlinked_storage_directory(tmp_path):
    import pytest
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "coach-link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")
    with pytest.raises(CoachError, match="رابطًا رمزيًا"):
        SkillCoach(link, LifeOS(tmp_path / "life"))



def test_two_coach_instances_preserve_each_others_skills_and_sessions(tmp_path):
    life = LifeOS(tmp_path / "life", clock=_clock)
    first = SkillCoach(tmp_path / "coach", life, clock=_clock)
    second = SkillCoach(tmp_path / "coach", life, clock=_clock)

    first_skill = first.add_skill("مهارة النسخة الأولى")
    second_skill = second.add_skill("مهارة النسخة الثانية")
    first.log_practice(first_skill["id"], 20)
    second.log_practice(second_skill["id"], 35)

    report = first.weekly_report()
    assert {item["name"] for item in report["skills"]} == {
        "مهارة النسخة الأولى", "مهارة النسخة الثانية"
    }
    assert sum(item["sessions"] for item in report["skills"]) == 2
    assert sum(item["minutes"] for item in report["skills"]) == 55
