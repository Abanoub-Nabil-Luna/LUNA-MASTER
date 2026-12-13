# -*- coding: utf-8 -*-
"""اختبارات ملفات تعريف مناهج الثانوية العامة (LOKY-170).

كتالوج مسارات صف ثالث ثانوي (علمي علوم / علمي رياضة / أدبي) بمواده
ووحداته، تخزين شعبة الطالب، تغذية برومت المعلّم، ملء الخطط من وحدات
المادة، ووصول أوامر «إعداد المنهج» و«منهجي» عبر الموجّه الحقيقي.
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402
import loky_curriculum as curriculum  # noqa: E402
from loky_study_suite import StudySuite, StudySuiteError  # noqa: E402
from loky_study_prompt import build_study_system  # noqa: E402

EXAM = (date.today() + timedelta(days=30)).isoformat()


def test_catalog_covers_the_three_tracks_with_common_subjects():
    assert curriculum.list_tracks() == ["علمي علوم", "علمي رياضة", "أدبي"]
    sci = curriculum.track_subjects("علمي علوم")
    assert {"الفيزياء", "الكيمياء", "الأحياء", "الجيولوجيا"} <= set(sci)
    math_track = curriculum.track_subjects("علمي رياضة")
    assert "الرياضيات" in math_track and "التفاضل وتطبيقاته" in math_track["الرياضيات"]
    literary = curriculum.track_subjects("أدبي")
    assert {"التاريخ", "الجغرافيا", "الفلسفة والمنطق", "علم النفس والاجتماع"} <= set(literary)
    for track in curriculum.list_tracks():
        subjects = curriculum.track_subjects(track)
        assert {"اللغة العربية", "اللغة الإنجليزية", "اللغة الأجنبية الثانية"} <= set(subjects)
        for name, topics in subjects.items():
            assert topics, f"مادة بلا وحدات: {track} / {name}"


def test_resolve_track_accepts_arabic_variants():
    assert curriculum.resolve_track("علمي علوم") == "علمي علوم"
    assert curriculum.resolve_track("علمى علوم") == "علمي علوم"
    assert curriculum.resolve_track("علمي") == "علمي علوم"
    assert curriculum.resolve_track("علمي رياضة") == "علمي رياضة"
    assert curriculum.resolve_track("رياضة") == "علمي رياضة"
    assert curriculum.resolve_track("ادبي") == "أدبي"
    assert curriculum.resolve_track("أدبي") == "أدبي"
    assert curriculum.resolve_track("حاجة تانية") == ""
    assert curriculum.track_summary("أدبي").startswith("مسار أدبي")


def test_set_curriculum_persists_and_rejects_unknown(tmp_path):
    suite = StudySuite(tmp_path)
    assert suite.curriculum() is None
    assert suite.curriculum_topics("الفيزياء") == []
    with pytest.raises(StudySuiteError) as exc:
        suite.set_curriculum("شعبة وهمية")
    assert "علمي علوم" in str(exc.value)
    row = suite.set_curriculum("علمى علوم")
    assert row["track"] == "علمي علوم"
    assert suite.curriculum()["track"] == "علمي علوم"
    topics = suite.curriculum_topics("فيزياء")
    assert "الحركة الموجية" in topics


def test_plan_auto_fills_topics_from_curriculum(tmp_path):
    suite = StudySuite(tmp_path)
    suite.set_curriculum("علمي علوم")
    plan = suite.create_study_plan("الفيزياء", [], EXAM, 45)
    assert plan["topics"], "الخطة تتملأ من وحدات مادة الطالب في شعبته"
    assert "الحركة الموجية" in plan["topics"]
    with pytest.raises(ValueError):
        suite.create_study_plan("مادة مش في المنهج", [], EXAM, 45)


def test_tutor_prompt_includes_saved_curriculum(tmp_path):
    suite = StudySuite(tmp_path)
    assert suite.curriculum_prompt_line() == ""
    suite.set_curriculum("علمي علوم")
    line = suite.curriculum_prompt_line()
    assert "علمي علوم" in line and "الفيزياء" in line
    system = build_study_system("", "", [], curriculum=line)
    assert "منهج الطالب المحفوظ" in system and "علمي علوم" in system
    plain = build_study_system("", "", [])
    assert "منهج الطالب المحفوظ" not in plain


def test_curriculum_commands_reach_the_real_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    assert ns["handle_media_study_command"]("إعداد المنهج: علمي علوم")
    assert log["launched"][-1][0] == "curriculum_set"
    assert log["results"], log["errors"]
    text = str(log["results"][-1][1])
    assert "علمي علوم" in text and "الأحياء" in text

    log["launched"].clear(); log["results"].clear()
    assert ns["handle_media_study_command"]("منهجي")
    assert log["launched"][-1][0] == "curriculum_show"
    assert "مسار علمي علوم" in str(log["results"][-1][1])


def test_curriculum_show_without_setup_is_honest(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    assert ns["handle_media_study_command"]("المنهج")
    assert "ما حددتش شعبتك" in str(log["results"][-1][1])
