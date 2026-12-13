# -*- coding: utf-8 -*-
"""اختبارات مختبر البرمجة المعزول (قسم 10.4 من المواصفة).

كود الطالب يُنفَّذ في عملية بايثون منفصلة بالوضع المعزول -I، بمهلة قتل
صارمة وحدود rlimit على لينكس، والميزة معطلة افتراضيًا ولا تعمل إلا بتفعيل
صريح يعلن حدود الأمان الحقيقية. المسار الحقيقي عبر موجّه الأوامر والعامل
الخلفي (study_harness).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402


@pytest.fixture
def lab(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    return suite, suite.code_lab()


# ---------------------------------------------------------------- القفل الافتراضي والتفعيل

def test_disabled_by_default_and_refuses_execution(lab):
    suite, lab_obj = lab
    assert suite.code_lab_status()["enabled"] is False
    with pytest.raises(Exception, match="معطل"):
        lab_obj.run_submission("ex1", "print('مرحلًا بالبرمجة')")


def test_enable_declares_real_limits_and_disable_stops(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    status = suite.code_lab_status()
    assert status["enabled"] is True
    assert "منفصلة" in status["limits"] and "مهلة" in status["limits"], \
        "رسالة الحدود تعلن العزل الفعلي المفروض لا ادعاءات"
    suite.code_lab_set_enabled(False)
    with pytest.raises(Exception, match="معطل"):
        suite.code_lab_submit("ex1", "print('x')")


def test_exercise_listing_hides_expected_output(lab):
    suite, lab_obj = lab
    for exercise in suite.code_lab_exercise():
        assert "expected_output" not in exercise and not exercise["starter"] or True
        assert "expected_output" not in exercise, "المخرجات المطلوبة لا تظهر في القائمة"
    shown = suite.code_lab_exercise("ex1")
    assert shown["prompt"] and "expected_output" not in shown


def test_unknown_exercise_refused(lab):
    suite, lab_obj = lab
    with pytest.raises(Exception, match="غير معروف"):
        suite.code_lab_exercise("ex99")


# ---------------------------------------------------------------- التنفيذ الفعلي

def _submit(lab_obj, ex_id, code):
    return lab_obj.run_submission(ex_id, code, timeout_seconds=6)


def test_correct_solution_passes_real_subprocess(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex1", "print('مرحلًا بالبرمجة')")
    assert outcome["passed"] is True and outcome["timed_out"] is False
    assert outcome["grading"].startswith("ميكانيكي")
    recorded = [s for s in lab_obj._state()["submissions"] if s["passed"]]
    assert recorded, "المحاولة الناجحة مسجلة محليًا"


def test_wrong_output_fails_with_expected_shown(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex2", "print(100)")
    assert outcome["passed"] is False
    assert outcome["expected_output"] == "5050"


def test_runtime_error_reported_honestly(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex2", "1 / 0")
    assert outcome["passed"] is False and "ZeroDivisionError" in outcome["stderr"]


def test_syntax_error_reported_honestly(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex1", "print(")
    assert outcome["passed"] is False and "SyntaxError" in outcome["stderr"]


def test_infinite_loop_killed_by_timeout(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex1", "while True:\n    pass", )
    assert outcome["timed_out"] is True and outcome["passed"] is False


def test_blank_and_oversized_code_refused(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    with pytest.raises(Exception, match="فارغ"):
        _submit(lab_obj, "ex1", "   ")
    with pytest.raises(Exception, match="الحد المسموح"):
        _submit(lab_obj, "ex1", "x = 1\n" * 3000)


def test_runs_leave_no_script_files_behind(lab):
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    _submit(lab_obj, "ex1", "print('مرحلًا بالبرمجة')")
    assert list(lab_obj.runs_dir.glob("*.py")) == [], "سكربت الطالب المؤقت يُحذف بعد التشغيل"


def test_posix_enforces_memory_limit(lab):
    if sys.platform == "win32":
        pytest.skip("حدود rlimit على لينكس فقط — ويندوز معلن في رسالة الحدود")
    suite, lab_obj = lab
    suite.code_lab_set_enabled(True)
    outcome = _submit(lab_obj, "ex1", "x = bytearray(600 * 1024 * 1024)\nprint('تم')")
    assert outcome["passed"] is False and outcome["timed_out"] is False, \
        "تجاوز حد الذاكرة (256MB) يُسقط الحل بلا تعليق"


# ---------------------------------------------------------------- المسار الحقيقي

def test_code_lab_commands_reach_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []
    suite = ns["STUDY_SUITE"]

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("مختبر البرمجة")
    assert log["launched"][-1][0] == "code_lab_status" and not log["errors"]
    assert "معطل" in str(log["results"][-1][1])

    assert run("تفعيل مختبر البرمجة")
    assert log["launched"][-1][0] == "code_lab_enable" and not log["errors"]
    assert suite.code_lab_status()["enabled"] is True
    assert "حدود الأمان" in str(log["results"][-1][1])

    assert run("تمرين 1")
    assert log["launched"][-1][0] == "code_lab_exercise" and not log["errors"]
    assert "حل التمرين 1" in str(log["results"][-1][1])

    assert run("حل التمرين 1: print('مرحلًا بالبرمجة')")
    assert log["launched"][-1][0] == "code_lab_submit" and not log["errors"]
    assert "صحيحة" in str(log["results"][-1][1])

    assert run("أوقف مختبر البرمجة")
    assert log["launched"][-1][0] == "code_lab_disable" and not log["errors"]
    assert suite.code_lab_status()["enabled"] is False
