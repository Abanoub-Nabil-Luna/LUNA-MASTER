# -*- coding: utf-8 -*-
"""اختبارات المرحلة A — سلامة البيانات والربط الأساسي.

تثبت: ربط المصادر بالدفاتر والمواد، فصل إتقان موضوعين متشابهين في مقررين،
ترحيل سجلات ملف التعلّم القديمة بلا فقد، بطاقات أخطاء مرتبطة بالمادة والمصدر،
وحماية ملفات JSON من الفساد بلا فقد البيانات الأصلية.
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402

SAMPLE_A = "قانون نيوتن الأول: الجسم يبقى ساكنًا أو متحركًا بسرعة ثابتة ما لم تؤثر عليه قوة محصلة. " * 4
SAMPLE_B = "التمثيل الضوئي عملية يصنع النبات بها غذاءه من الماء وثاني أكسيد الكربون. " * 4
EXAM = (date.today() + timedelta(days=10)).isoformat()


def test_import_source_inherits_notebook_subject(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    notebook = suite.create_notebook("دفتر الفيزياء", subject="فيزياء")
    source = suite.import_source("ملزمة القوى", SAMPLE_A, notebook_id=notebook["id"])
    assert source["subject"] == "فيزياء", "الاستيراد إلى دفتر معروف يرث مادة الدفتر"
    assert source["notebook_id"] == notebook["id"]
    explicit = suite.import_source("مذكرة عامة", SAMPLE_B, subject="أحياء",
                                   notebook_id=notebook["id"])
    assert explicit["subject"] == "أحياء", "مادة صريحة من المستخدم تتفوق على الدفتر"


def test_update_source_subject_reclassifies_old_sources(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("ملف قديم", SAMPLE_A)
    assert source["subject"] == "عام"
    updated = suite.update_source_subject(source["id"], "فيزياء")
    assert updated is not None and updated["subject"] == "فيزياء"
    stored = suite.get_source(source["id"])
    assert stored["subject"] == "فيزياء"
    assert suite.update_source_subject("مفقود", "x") is None


def test_learner_profile_separates_same_topic_across_subjects(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_answer("الوراثة", "س1", "independent", True, subject="أحياء", source_id="bio1")
    suite.record_answer("الوراثة", "س1", "independent", False, subject="علم نفس", source_id="psy1")
    topics = {t["subject"]: t for t in suite.learner_profile()["topics"]}
    assert topics["أحياء"]["mastery"] == 100, "إتقان الأحياء لم يتأثر بخطأ علم النفس"
    assert topics["علم نفس"]["mastery"] == 0, "إتقان علم النفس لم يتأثر بصح الأحياء"


def test_learner_profile_migration_marks_old_records_untagged(tmp_path):
    root = tmp_path / "study_data"
    root.mkdir(parents=True)
    legacy = [{"topic": "التكامل", "attempts": 2, "independent_attempts": 1,
               "independent_correct": 1, "hinted_attempts": 0, "hinted_correct": 0,
               "revealed_seen": 0, "errors": [], "updated_at": ""}]
    (root / "learner_profile.json").write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
    suite = StudySuite(tmp_path, llm=None)
    rows = suite._rows("learner_profile")
    assert rows[0].get("subject") == "", "السجلات القديمة تصبح غير مصنفة لا مادة مزيفة"
    suite.record_answer("التكامل", "س", "independent", True, subject="رياضيات")
    entries = {(e["subject"], e["topic"]) for e in suite._rows("learner_profile")}
    assert ("", "التكامل") in entries and ("رياضيات", "التكامل") in entries, \
        "السجل القديم غير المصنف لا يُدمج في سجل المادة الجديدة"
    math_topic = next(t for t in suite.learner_profile()["topics"] if t["subject"] == "رياضيات")
    assert math_topic["raw_attempts"], "سجل المحاولات الخام محفوظ"


def test_quiz_error_card_stays_in_its_subject(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path, llm=None)
    physics = suite.import_source("فيزياء", SAMPLE_A, subject="فيزياء")
    biology = suite.import_source("أحياء", SAMPLE_B, subject="أحياء")
    quiz = suite.generate_quiz(physics["id"], count=6, question_types=["true_false"])
    suite.grade_quiz(quiz["id"], ["x"] * len(quiz["questions"]))
    error_cards = [c for c in suite.list_flashcards() if c.get("kind") == "error"]
    assert error_cards, "خطأ الاختبار ولّد بطاقة مراجعة مستحقة"
    assert all(c.get("subject") == "فيزياء" for c in error_cards), \
        "بطاقات الأخطاء تحمل مادة اختبارها"
    assert all(c.get("source_id") == physics["id"] for c in error_cards), \
        "بطاقات الأخطاء مرتبطة بمعرّف مصدرها"
    duplicate = suite.record_error_flashcard("فيزياء", error_cards[0]["question"], "إجابة",
                                             source_id=physics["id"], subject="فيزياء")
    assert duplicate["id"] == error_cards[0]["id"], "لا بطاقات مكررة لنفس الخطأ"
    suite.create_study_plan("أحياء", ["الوراثة"], EXAM, 30)
    suite.create_study_plan("فيزياء", ["القوى"], EXAM, 30)
    phys_profile = [t for t in suite.learner_profile()["topics"] if t["subject"] == "فيزياء"]
    assert phys_profile and phys_profile[0]["mastery"] == 0, "خطأ الفيزياء محسوب في الفيزياء"
    bio_cards = [c for c in suite.list_flashcards() if c.get("subject") == "أحياء"]
    assert not bio_cards, "خطأ الفيزياء لا يلوّث بطاقات الأحياء"
    bio_row = suite.exam_readiness("أحياء")[0]
    assert bio_row["components"]["mastery"] is None, "إجابات الفيزياء لا تدخل جاهزية الأحياء"
    assert bio_row["components"]["cards"] is None, "بطاقات خطأ الفيزياء لا تدخل جاهزية الأحياء"


def test_corrupt_json_is_quarantined_and_never_lost(tmp_path):
    root = tmp_path / "study_data"
    root.mkdir(parents=True)
    precious = [{"id": "old1", "name": "مادة مهمة", "text": "x" * 30}]
    truncated = json.dumps(precious, ensure_ascii=False)[:-2] + "{{تلف"
    (root / "sources.json").write_text(truncated, encoding="utf-8")
    suite = StudySuite(tmp_path, llm=None)
    assert suite._rows("sources") == [], "القراءة المتسامحة تعيد قائمة فارغة"
    quarantined = list(root.glob("sources.json.corrupt-*"))
    assert quarantined, "الملف التالف نُقل إلى الحجر الصحي"
    assert "مادة مهمة" in quarantined[0].read_text(encoding="utf-8"), \
        "محتوى الملف التالف محفوظ كاملًا"
    assert suite._rows("sources") == []
    suite.import_source("جديد", SAMPLE_A, subject="فيزياء")
    assert "مادة مهمة" in quarantined[0].read_text(encoding="utf-8"), \
        "الحفظ التالي لم يُدمر النسخة المحجورة"
    assert len(suite._rows("sources")) == 1
    health = suite.data_health()
    assert any("sources" in name for name in health["corrupt_files"])


def test_backup_created_and_restorable(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.import_source("أول", SAMPLE_A, subject="فيزياء")   # نسخة 1: الحالة الفارغة قبلها
    suite._backup_at.clear()
    suite.import_source("ثاني", SAMPLE_B, subject="أحياء")   # نسخة 2: [أول]
    suite._backup_at.clear()
    suite.import_source("ثالث", SAMPLE_A, subject="كيمياء")  # نسخة 3: [أول، ثاني]
    backups = suite.data_health()["backups"].get("sources", [])
    assert len(backups) >= 3, "نسخ احتياطية دورية لملف المصادر"
    second = next(s for s in suite.list_sources() if s["name"] == "ثاني")
    assert suite.remove_source(second["id"]) and suite.get_source(second["id"]) is None
    assert suite.restore_backup("sources", backups[-1]), "الاستعادة من النسخة الاحتياطية تعمل"
    names = [s["name"] for s in suite.list_sources()]
    assert "أول" in names and "ثاني" in names, "الاستعادة رجعت المصادر قبل الحذف"
