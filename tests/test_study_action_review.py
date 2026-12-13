# -*- coding: utf-8 -*-
"""اختبارات مراجعة تغييرات الذكاء الاصطناعي بموافقة بشرية (قسم 10.7 من المواصفة).

أي تعديل يقترحه الذكاء الاصطناعي على محتوى الطالب يُسجل معلقًا بمقارنة قبل/بعد
ولا يُطبق إلا بقبول صريح — مع رفض وتراجع، وتراجع محجوب إذا تغيّر المحتوى يدويًا.
المسار الحقيقي مُختبَر عبر موجّه الأوامر والعامل الخلفي (study_harness).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

BIOLOGY = ("الميتوكوندريا مصنع الطاقة في الخلية وتنتج ATP بالتنفس الخلوي. "
           "النواة تحفظ المادة الوراثية وتوجه أنشطة الخلية. " * 3)

IMPROVED = ("ملخص محسّن: الميتوكوندريا تنتج الطاقة (ATP) بالتنفس الخلوي، "
            "والنواة تخزن المادة الوراثية وتدير أنشطة الخلية.")


def _suite_with_note(tmp_path, llm=None):
    suite = StudySuite(tmp_path, llm=llm)
    source = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.make_cornell_notes(source["id"])
    note = suite._rows("notes")[-1]
    return suite, note


# ---------------------------------------------------------------- الاقتراح

def test_propose_creates_pending_action_without_touching_content(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    action = suite.propose_action("note", note["id"], "summary", IMPROVED, rationale="تحسين صياغة")
    assert action["status"] == "pending" and action["before"] == note["summary"]
    stored = suite._rows("notes")[0]
    assert stored["summary"] == note["summary"], "المحتوى لا يُلمس قبل القبول"
    assert len(suite.pending_actions()) == 1


def test_propose_identical_text_refused(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    with pytest.raises(Exception, match="مطابق"):
        suite.propose_action("note", note["id"], "summary", note["summary"])


def test_propose_unknown_target_or_field_refused(tmp_path):
    suite, _ = _suite_with_note(tmp_path)
    with pytest.raises(Exception, match="غير موجود"):
        suite.propose_action("note", "deadbeef0000", "summary", "نص")
    with pytest.raises(Exception, match="غير قابل للتعديل"):
        suite.propose_action("note", "deadbeef0000", "cues", "نص")


def test_propose_empty_text_refused(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    with pytest.raises(Exception, match="فارغ"):
        suite.propose_action("note", note["id"], "summary", "   ")


# ---------------------------------------------------------------- القبول والتراجع

def test_accept_applies_change_and_undo_restores(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)
    suite.accept_action(action["id"])
    assert suite._rows("notes")[0]["summary"] == IMPROVED, "القبول يطبق التغيير فعليًا"
    assert suite.pending_actions() == []
    suite.undo_action(action["id"])
    assert suite._rows("notes")[0]["summary"] == note["summary"], "التراجع يستعيد قبل"


def test_undo_refuses_after_manual_edit_and_does_not_touch_content(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)
    suite.accept_action(action["id"])
    rows = suite._rows("notes")
    rows[0]["summary"] = "عدل الطالب بنفسه"
    suite._save_rows("notes", rows)
    with pytest.raises(Exception, match="تغيّر بعد القبول"):
        suite.undo_action(action["id"])
    assert suite._rows("notes")[0]["summary"] == "عدل الطالب بنفسه", \
        "التراجع المحجوب لا يطمس تعديل الطالب اليدوي"


def test_reject_leaves_content_and_cannot_accept_later(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)
    suite.reject_action(action["id"])
    assert suite._rows("notes")[0]["summary"] == note["summary"]
    with pytest.raises(Exception, match="حُسم مسبقًا"):
        suite.accept_action(action["id"])


def test_undo_only_for_accepted(tmp_path):
    suite, note = _suite_with_note(tmp_path)
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)
    suite.reject_action(action["id"])
    with pytest.raises(Exception, match="فقط للتغييرات المقبولة"):
        suite.undo_action(action["id"])


def test_decide_unknown_id_refused(tmp_path):
    suite, _ = _suite_with_note(tmp_path)
    with pytest.raises(Exception, match="لا يوجد"):
        suite.accept_action("nope00000000")


# ---------------------------------------------------------------- اقتراح النموذج

def test_propose_note_improvement_without_llm_refuses_honestly(tmp_path):
    suite, note = _suite_with_note(tmp_path, llm=None)
    with pytest.raises(Exception, match="يحتاج نموذجًا"):
        suite.propose_note_improvement(note["id"])
    assert suite.pending_actions() == [] and suite._rows("notes")[0]["summary"] == note["summary"]


def test_propose_note_improvement_with_llm_stays_pending(tmp_path):
    def fake_llm(messages, purpose="", max_tokens=0, **kw):
        return "```json\n" + json.dumps({"summary": IMPROVED, "rationale": "ضبط صياغة"},
                                        ensure_ascii=False) + "\n```"

    suite, note = _suite_with_note(tmp_path, llm=fake_llm)
    action = suite.propose_note_improvement(note["id"])
    assert action["status"] == "pending"
    assert suite._rows("notes")[0]["summary"] == note["summary"], \
        "اقتراح الذكاء الاصطناعي لا يُطبق من غير موافقة المستخدم"
    suite.accept_action(action["id"])
    assert suite._rows("notes")[0]["summary"] == IMPROVED


def test_invalid_model_reply_records_nothing(tmp_path):
    suite, note = _suite_with_note(tmp_path, llm=lambda *a, **k: "مش JSON")
    with pytest.raises(Exception, match="صالح"):
        suite.propose_note_improvement(note["id"])
    assert suite.pending_actions() == []


# ---------------------------------------------------------------- المسار الحقيقي

def test_ai_action_commands_reach_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []
    suite = ns["STUDY_SUITE"]
    source = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.make_cornell_notes(source["id"])
    note = suite._rows("notes")[-1]
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("مراجعة اقتراحات الذكاء الاصطناعي")
    assert log["launched"][-1][0] == "ai_actions_review" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "قبل" in text and "بعد" in text and action["id"] in text
    assert "من غير موافقتك" in text

    assert run(f"اقبل التغيير {action['id']}")
    assert log["launched"][-1][0] == "ai_action_accept" and not log["errors"]
    assert suite._rows("notes")[0]["summary"] == IMPROVED

    assert run(f"تراجع عن التغيير {action['id']}")
    assert log["launched"][-1][0] == "ai_action_undo" and not log["errors"]
    assert suite._rows("notes")[0]["summary"] == note["summary"]


def test_ai_action_review_empty_and_reject_via_router_are_honest(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []
    suite = ns["STUDY_SUITE"]
    source = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.make_cornell_notes(source["id"])
    note = suite._rows("notes")[-1]
    action = suite.propose_action("note", note["id"], "summary", IMPROVED)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("مراجعة اقتراحات الذكاء الاصطناعي")
    first_text = str(log["results"][-1][1])

    assert run(f"ارفض التغيير {action['id']}")
    assert log["launched"][-1][0] == "ai_action_reject" and not log["errors"]
    assert "لم يتغير" in str(log["results"][-1][1])
    assert suite._rows("notes")[0]["summary"] == note["summary"]

    assert run("مراجعة اقتراحات الذكاء الاصطناعي")
    assert "مفيش اقتراحات" in str(log["results"][-1][1]) and first_text
