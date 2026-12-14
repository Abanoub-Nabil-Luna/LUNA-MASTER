"""End-to-end checks that every option in the 📚 study menu really works.

These do not look at button labels: they push each menu command through the real
command router and worker code of main.py (headless, no PySide6), then verify the
produced content, the files on disk and the saved study data.
"""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402
import loky_study_local as local  # noqa: E402

AR = """البناء الضوئي هو العملية التي تحول بها النباتات الخضراء الطاقة الضوئية إلى طاقة كيميائية. يمتص الكلوروفيل الضوء بينما يستخدم النبات ثاني أكسيد الكربون والماء لإنتاج الجلوكوز والأكسجين.

الميتوكوندريا تطلق الطاقة القابلة للاستخدام من خلال التنفس الخلوي. أما النواة فهي تخزن المعلومات الوراثية للخلية.

قانون نيوتن الثاني يربط القوة بالكتلة والتسارع: F = m × a. حيث F القوة و m الكتلة و a التسارع. يطبق القانون عندما تكون الكتلة ثابتة.

الدالة هي علاقة تربط كل عنصر في المجال بعنصر واحد فقط في المدى. المعادلة التفاضلية تربط دالة بمشتقاتها."""

ID = r"[a-f0-9]{12}"

from datetime import date, timedelta  # noqa: E402
SOON = (date.today() + timedelta(days=30)).isoformat()


def links(text):
    from urllib.parse import unquote
    paths = []
    # Capture links embedded as [[LOKY_LINK|label|file:///...]].
    for raw in re.findall(r"file://(.*?)\]\]", text):
        decoded = unquote(raw)
        # file:///C:/... contains one URI slash before the Windows drive.
        if sys.platform == "win32" and re.match(r"^/[A-Za-z]:/", decoded):
            decoded = decoded[1:]
        paths.append(Path(decoded))
    return paths


@pytest.fixture
def app(tmp_path):
    ns, log = h.load(tmp_path)
    doc = tmp_path / "bio.txt"
    doc.write_text(AR, encoding="utf-8")
    ns["attachments_ref"]()[:] = [{"name": "bio.txt", "path": str(doc), "content": AR, "kind": "text"}]

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        consumed = ns["handle_media_study_command"](command)
        return consumed, log

    return ns, log, run, tmp_path


def result_text(log):
    assert not log["errors"], log["errors"]
    assert log["results"], "no result produced"
    return log["results"][-1][1]


# --------------------------------------------------------------------------- menu coverage
DIALOG_PROMPTS = {
    "__source_question__": "اسأل من الملف: ما وظيفة الكلوروفيل؟",
    "__compare__": "قارن بين مفهومين: الميتوكوندريا | النواة",
    "__notebook_create__": "دفتر دراسة: أحياء",
    "__search_notes__": "ابحث في ملاحظاتي عن الطاقة",
    "__search_tutor__": "ابحث في جلسات المعلّم عن القوة",
    "__pack_export__": "صدّر حزمة دراسية عام",
    "__handwriting__": "صفحات الكتابة اليدوية",
    "__search_handwriting__": "ابحث في كتاباتي: الطاقة",
    "__graph_link__": "اربط: الجبر قبل التفاضل",
    "__plan__": f"خطة مذاكرة: أحياء | البناء الضوئي، النواة | {SOON} | 60",
}
EXPECTED_MODE = {
    "لخص الملف": "study_summary", "ملاحظات كورنيل": "notes", "اعمل دليل مذاكرة": "study_guide",
    "اعمل قاموس مصطلحات": "glossary", "اعمل ورقة قوانين": "formula_sheet", "اعمل خريطة ذهنية": "mind_map",
    "اعمل عرض شرائح": "slides", "اعمل اختبار تشخيصي": "exam", "اعمل امتحان متنوع 15 سؤال": "exam",
    "اعمل امتحان سريع 5 سؤال": "exam", "اعمل بطاقات مراجعة 20": "flashcards", "راجع بطاقاتي": "review_due",
    "اعمل درس علاجي": "adaptive_lesson", "ابدأ التعلم الموجه": "guided_start", "اعرض دفاتر الدراسة": "notebook_list",
    "تقدمي الدراسي": "progress", "خطة اليوم": "plan_today", "خطة الأسبوع": "plan_week",
    "صدّر ملف مزامنة": "sync_export",
    "روتين دراستي": "routine_list", "أضف روتين مراجعة كل يوم 30 دقيقة": "routine_add",
    "احذف روتين مراجعة": "routine_remove",
    "قِس محرك الإتقان": "bench_mastery", "قِس جودة البحث": "bench_search",
    "أجهزة الرابط": "sync_devices_list",
    "حالة العرض": "presentation_state",
    "__source_question__": "ask_sources", "__compare__": "compare_concepts",
    "__notebook_create__": "notebook_create", "__graph_link__": "graph_link",
    "نقاط ضعفي": "graph_order", "__plan__": "plan",
    "سجل بحثي": "search_history", "خريطة المعرفة": "knowledge_map",
    "توصيات دراستي": "proactive_recommendations",
    "أوقف توصيات الدراسة": "proactive_off", "شغّل توصيات الدراسة": "proactive_on",
    "مراجعة اقتراحات الذكاء الاصطناعي": "ai_actions_review",
    "مختبر البرمجة": "code_lab_status",
    "تفعيل مختبر البرمجة": "code_lab_enable", "أوقف مختبر البرمجة": "code_lab_disable",
    "تمرين 1": "code_lab_exercise",
    "__search_notes__": "search_notes", "__search_tutor__": "search_tutor",
    "__search_handwriting__": "handwriting_search", "صفحات الكتابة اليدوية": "handwriting_list",
    "__handwriting__": "handwriting_list",
    "حالة المراجعة الشفوية": "verbal_state",
    "وضع المعلم": "teacher_overview", "حزم الدروس": "teacher_packs_list",
    "اعمل نسخة موحدة": "snapshot_create",
    "__pack_export__": "pack_export",
}
SKIP = {"__focus_timer__", "__notebook_add__", "لخص الفيديو", "اعمل ملخص صوتي",
        "تقييم المستوى", "تحدي اليوم", "إجابات التحدي", "حصاد اليوم",
        "__tutor_start__", "تلميح المعلّم", "كشف الخطوة",
        "حدّث خطتي",
        # need learner evidence or a completed tutor session first —
        # covered by their own tests in test_assessment_engine.py
        "__teachback__", "اختبار تكيفي 10 أسئلة", "دربني على أخطائي",
        # need prior quizzes/cards or an attached pack file —
        # covered by tests/test_study_packaging.py
        "امتحان تجريبي 10 أسئلة في 20 دقيقة", "صدّر بطاقاتي Anki", "__pack_import__",
        # needs an attached Anki text file — covered by tests/test_anki_import.py
        "__anki_import__",
        # needs an attached sync .json file — covered by tests/test_study_sync.py
        "__sync_import__",
        # opens a routine-input dialog — covered by tests/test_study_routines.py
        "__routine_add__",
        # needs graph links first — routing + real output covered by tests/test_knowledge_map_html.py
        "صدّر خريطة المعرفة",
        # opens a device-name dialog — covered by tests/test_sync_scope_commands.py
        "__sync_scope__",
        # needs an imported source / an active presentation — covered by tests/test_interactive_presentation.py
        "ابدأ عرض تفاعلي", "جاوب على العرض: أ",
        # needs due flashcards — routing + real FSRS grading covered by tests/test_verbal_review.py
        "مراجعة شفوية",
        # needs an imported source and builds a full pack — covered by tests/test_teacher_mode.py
        "حزمة درس",
        # needs a prior quiz to build a sheet from —
        # covered by tests/test_teacher_exam_sheet.py
        "ورقة امتحان آخر اختبار"}


def test_every_menu_item_is_routed_to_a_real_mode(app):
    ns, log, run, _ = app
    seen = []
    for label, prompt in h.menu_items():
        if prompt in SKIP:
            continue
        key = prompt
        prompt = DIALOG_PROMPTS.get(prompt, prompt)
        consumed, _ = run(prompt)
        assert consumed, f"{label!r} was not handled"
        assert log["launched"], f"{label!r} launched no worker"
        assert log["launched"][-1][0] == EXPECTED_MODE[key], label
        assert not log["errors"], (label, log["errors"])
        assert log["results"], label
        seen.append(label)
    assert len(seen) >= 19


@pytest.mark.parametrize("command", [c for c in EXPECTED_MODE if not c.startswith("__") and c not in ("راجع بطاقاتي",)])
def test_menu_command_produces_real_output_and_valid_files(app, command):
    ns, log, run, tmp = app
    if command in ("اعمل درس علاجي", "خطة اليوم", "خطة الأسبوع"):
        pass
    run(command)
    text = result_text(log)
    assert len(text) > 40
    for path in links(text):
        assert path.is_file() and path.stat().st_size > 300, path
        if path.suffix == ".pdf":
            from pypdf import PdfReader
            assert len(PdfReader(str(path)).pages) >= 1
        if path.suffix == ".svg":
            ET.parse(path)
        if path.suffix == ".pptx":
            from pptx import Presentation
            assert len(Presentation(str(path)).slides) >= 2


# --------------------------------------------------------------------------- the PDF-method bug
@pytest.mark.parametrize("command, mode", [
    ("اعمل دليل مذاكرة", "study_guide"), ("اعمل قاموس مصطلحات", "glossary"), ("اعمل ورقة قوانين", "formula_sheet"),
    ("اعمل خريطة ذهنية", "mind_map"), ("اعمل بطاقات مراجعة 10", "flashcards"),
    (f"خطة مذاكرة: أحياء | البناء الضوئي، النواة | {SOON} | 60", "plan"),
])
def test_pdf_producing_options_no_longer_crash(app, command, mode):
    ns, log, run, _ = app
    run(command)
    assert not log["errors"], log["errors"]
    assert log["launched"][-1][0] == mode
    assert [p for p in links(result_text(log)) if p.suffix == ".pdf"], "expected a PDF link"


def test_review_due_lists_cards_then_rating_reschedules_them(app):
    ns, log, run, tmp = app
    run("اعمل بطاقات مراجعة 6")
    card_id = re.search(rf"ID: `({ID})`", result_text(log)).group(1)
    run("راجع بطاقاتي")
    due = result_text(log)
    assert card_id in due and any(p.suffix == ".pdf" for p in links(due))
    run(f"قيّم البطاقة {card_id} 5")
    assert "تم تسجيل مراجعة" in result_text(log)
    card = next(x for x in ns["STUDY_SUITE"].list_flashcards() if x["id"] == card_id)
    assert card["reviews"] == 1 and card["interval_days"] >= 1
    run("راجع بطاقاتي")
    assert card_id not in result_text(log), "a card rated 5 must no longer be due today"


# --------------------------------------------------------------------------- quizzes
def exam_id(text):
    return re.search(rf"معرّف الاختبار: `({ID})`", text).group(1)


def test_mixed_exam_has_requested_count_and_all_types_grounded_in_the_source(app):
    ns, log, run, _ = app
    run("اعمل امتحان متنوع 15 سؤال")
    quiz = ns["STUDY_SUITE"]._rows("quizzes")[-1]
    assert len(quiz["questions"]) == 15
    assert set(quiz["question_types"]) == {"mcq", "multi_select", "true_false", "fill_blank", "short_answer"}
    source_norm = local.norm(AR)
    for q in quiz["questions"]:
        assert len(set(q["question"].split())) > 3 and "اشرح الفكرة التالية بكلماتك:" != q["question"].strip()
        if q["type"] in ("fill_blank", "mcq"):
            assert local.norm(q["answer"]) in source_norm, q
        if q["type"] == "mcq":
            assert len(set(q["options"])) == 4 and q["options"][q["correct_index"]] == q["answer"]
        if q["type"] == "multi_select":
            assert len(q["correct_indices"]) == 2 and len(set(q["options"])) == 4
    assert len({q["question"] for q in quiz["questions"]}) == 15


def test_diagnostic_exam_uses_diagnostic_types_not_one_placeholder_type(app):
    ns, log, run, _ = app
    run("اعمل اختبار تشخيصي")
    quiz = ns["STUDY_SUITE"]._rows("quizzes")[-1]
    assert quiz["kind"] == "diagnostic"
    assert set(quiz["question_types"]) == {"mcq", "true_false", "fill_blank"}
    assert len(quiz["questions"]) == 12


def correct_answers(quiz):
    out = []
    for q in quiz["questions"]:
        t = q["type"]
        if t == "mcq": out.append(q["correct_index"])
        elif t == "multi_select": out.append(list(q["correct_indices"]))
        elif t == "true_false": out.append("صح" if q["correct_boolean"] else "خطأ")
        else: out.append(q["answer"])
    return out


def test_grading_answer_key_scores_full_marks_and_wrong_answers_create_learning_gaps(app):
    ns, log, run, _ = app
    run("اعمل امتحان متنوع 15 سؤال")
    quiz = ns["STUDY_SUITE"]._rows("quizzes")[-1]
    suite = ns["STUDY_SUITE"]
    grade = suite.grade_quiz(quiz["id"], correct_answers(quiz))
    assert grade["percent"] == 100.0 and grade["auto_graded"] == 12   # 3 short answers need human review
    assert not suite.weak_topics()
    wrong = []
    for q in quiz["questions"]:
        t = q["type"]
        wrong.append({"mcq": (q.get("correct_index", 0) + 1) % 4, "multi_select": [],
                      "true_false": "خطأ" if q.get("correct_boolean") else "صح"}.get(t, "لا أعرف"))
    bad = suite.grade_quiz(quiz["id"], wrong)
    assert bad["score"] == 0 and suite.weak_topics()
    assert len(suite._rows("quizzes")[-1]["attempts"]) == 2


def test_grade_command_accepts_numbered_and_mixed_answers_through_the_real_router(app):
    ns, log, run, _ = app
    run("اعمل امتحان متنوع 15 سؤال")
    qid = exam_id(result_text(log))
    quiz = ns["STUDY_SUITE"]._rows("quizzes")[-1]
    answers = correct_answers(quiz)
    letters = "أبجد"
    parts = []
    for i, (q, a) in enumerate(zip(quiz["questions"], answers), 1):
        if q["type"] == "mcq": parts.append(f"{i}={letters[a]}")
        elif q["type"] == "multi_select": parts.append(f"{i}=" + "+".join(letters[j] for j in a))
        else: parts.append(f"{i}={a}")
    run(f"صحح الاختبار {qid}: " + "; ".join(parts))
    text = result_text(log)
    assert "الدرجة: 12 من 12" in text and "(100.0%)" in text


@pytest.mark.parametrize("raw, expected", [
    ("أ،ب،ج،د", [0, 1, 2, 3]), ("1=ب", [1]), ("3=صح", [None, None, "صح"]),
    ("1=ب; 2=أ+ج; 3=صح; 4=مصطلح", [1, [0, 2], "صح", "مصطلح"]), ("1-ب, 2-أ, 3-ج", [1, 0, 2]),
])
def test_answer_parser(app, raw, expected):
    assert app[0]["_parse_study_answers"](raw) == expected


def test_fill_blank_grading_rejects_fragments_and_accepts_article_variants(tmp_path):
    suite = StudySuite(tmp_path)
    src = suite.import_source("bio", AR)
    quiz = suite.generate_quiz(src["id"], count=6, question_types=["fill_blank"])
    q = quiz["questions"][0]
    assert suite.grade_quiz(quiz["id"], ["ا"] * 6)["score"] == 0
    bare = " ".join(local.stem(w) for w in q["answer"].split())
    assert suite.grade_quiz(quiz["id"], [bare] + ["x"] * 5)["details"][0]["correct"] is True


# --------------------------------------------------------------------------- the offline engine is real
def test_glossary_terms_are_defined_by_the_source_not_whole_sentences_for_every_word(app):
    ns, log, run, _ = app
    run("اعمل قاموس مصطلحات")
    report = [r for r in ns["STUDY_SUITE"]._rows("reports") if r["type"] == "glossary"][-1]["payload"]
    terms = {t["term"]: t["definition"] for t in report["terms"]}
    assert terms["البناء الضوئي"].startswith("العملية التي تحول")
    assert terms["الدالة"].startswith("علاقة تربط")
    assert len(terms) == len({local.stem(t.split()[0]) for t in terms})            # no duplicate terms
    assert all(not t.endswith("ه") or t in terms for t in terms)                   # no taa-marbuta mangling
    assert not any(t.startswith("[المصدر") or "المصدر:" in d for t, d in terms.items() for d in [terms[t]])


def test_flashcards_do_not_leak_the_answer_in_the_question_and_are_deduplicated(app):
    ns, log, run, _ = app
    run("اعمل بطاقات مراجعة 20")
    cards = ns["STUDY_SUITE"]._rows("flashcards")
    assert len(cards) >= 8
    for c in cards:
        ans_core = c["answer"].split("\n")[0]
        assert ans_core not in c["question"], c
    run("اعمل بطاقات مراجعة 20")
    assert len(ns["STUDY_SUITE"]._rows("flashcards")) == len(cards), "same source must not duplicate cards"


def test_cornell_notes_are_questions_without_source_markers_or_repeats(app):
    ns, log, run, _ = app
    run("ملاحظات كورنيل")
    note = ns["STUDY_SUITE"]._rows("notes")[-1]
    assert all(c.rstrip().endswith(("؟", "…")) for c in note["cues"])
    assert len(set(note["cues"])) == len(note["cues"])
    assert not any("[المصدر" in x for x in note["cues"] + note["notes"])


def test_formula_sheet_extracts_formula_symbols_and_conditions_without_false_hits(app):
    ns, log, run, _ = app
    run("اعمل ورقة قوانين")
    text = result_text(log)
    sheet = [r for r in ns["STUDY_SUITE"]._rows("reports") if r["type"] == "formula_sheet"][-1]["payload"]
    assert sheet["formulas"] == ["قانون نيوتن الثاني يربط القوة بالكتلة والتسارع: F = m × a."] or \
        any("F = m × a" in f for f in sheet["formulas"])
    assert not any("المعادلة التفاضلية" in f for f in sheet["formulas"])          # prose about equations isn't a formula
    assert {"F = القوة", "m = الكتلة", "a = التسارع"} <= set(sheet["symbols"])
    assert any("عندما تكون الكتلة ثابتة" in c for c in sheet["conditions"])
    assert "الرموز" in text and "شروط الاستخدام" in text


def test_mind_map_nodes_are_short_concepts_with_valid_edges(app):
    ns, log, run, _ = app
    run("اعمل خريطة ذهنية")
    mm = [r for r in ns["STUDY_SUITE"]._rows("reports") if r["type"] == "mind_map"][-1]["payload"]
    assert 5 <= len(mm["nodes"]) <= 12 and all(len(n["label"]) <= 40 for n in mm["nodes"])
    ids = {n["id"] for n in mm["nodes"]} | {"root"}
    assert all(e["from"] in ids and e["to"] in ids for e in mm["edges"])


def test_compare_ask_and_notebook_scope_use_only_the_right_sources(app):
    ns, log, run, tmp = app
    run("قارن بين مفهومين: الميتوكوندريا | النواة")
    text = result_text(log)
    assert "الطاقة القابلة للاستخدام" in text and "المعلومات الوراثية" in text
    run("اسأل من الملف: ما وظيفة الكلوروفيل؟")
    assert "الكلوروفيل" in result_text(log)
    # notebook scoping
    suite = ns["STUDY_SUITE"]
    other = suite.import_source("history", "الثورة الفرنسية بدأت عام 1789 وأدت إلى سقوط الملكية في فرنسا بعد سنوات طويلة من الأزمات.")
    ns["attachments_ref"]().clear()          # an attached file would be put into the new notebook by design
    run("دفتر دراسة: تاريخ")
    nid = re.search(rf"المعرّف: `({ID})`", result_text(log)).group(1)
    suite.add_source_to_notebook(nid, other["id"])
    run(f"اسأل الدفتر {nid}: متى بدأت الثورة الفرنسية؟")
    assert "1789" in result_text(log)
    run(f"اسأل الدفتر {nid}: ما وظيفة الكلوروفيل؟")
    assert "الكلوروفيل" not in result_text(log).replace("الكلوروفيل؟", ""), "bio is outside this notebook"
    run("اعرض دفاتر الدراسة")
    assert nid in result_text(log)


def test_notebook_add_command_attaches_the_attached_file(app):
    ns, log, run, _ = app
    run("دفتر دراسة: أحياء")
    nid = re.search(rf"المعرّف: `({ID})`", result_text(log)).group(1)
    run("دفتر دراسة: كيمياء")
    nid2 = re.search(rf"المعرّف: `({ID})`", result_text(log)).group(1)
    run(f"أضف المصدر إلى الدفتر {nid2}")
    assert "تمت إضافة" in result_text(log)
    nb = ns["STUDY_SUITE"].get_notebook(nid2)
    assert len(nb["source_ids"]) == 1
    run(f"أضف المصدر إلى الدفتر {'0' * 12}")
    assert log["errors"] and "معرّف الدفتر" in log["errors"][0][1]


# --------------------------------------------------------------------------- guided lesson & adaptive lesson
def test_guided_learning_grades_answers_walks_all_steps_and_records_gaps(app):
    ns, log, run, _ = app
    run("ابدأ التعلم الموجه")
    assert "السؤال 1 من" in result_text(log)
    run("إجابة الدرس: هي العملية التي تحول بها النباتات الخضراء الطاقة الضوئية إلى طاقة كيميائية")
    assert "✅" in result_text(log)
    run("إجابة الدرس: مش عارف")
    assert "❌" in result_text(log)
    steps = 2
    while "خلصت الجلسة" not in result_text(log) and steps < 12:
        run("إجابة الدرس: الكلوروفيل الضوء الطاقة الكتلة")
        steps += 1
    assert "خلصت الجلسة" in result_text(log)
    assert ns["STUDY_SUITE"].weak_topics(), "wrong guided answers must feed the weak-topic list"
    run("اعمل درس علاجي")
    lesson = result_text(log)
    assert "درس علاجي" in lesson and "نقاط تحتاج مراجعة" in lesson and "سؤال تحقق" in lesson


# --------------------------------------------------------------------------- planning & progress
def test_plan_agenda_marking_and_progress_report_are_connected(app):
    ns, log, run, _ = app
    from datetime import date, timedelta
    exam = (date.today() + timedelta(days=10)).isoformat()
    run(f"أنشئ خطة مذاكرة: أحياء | البناء الضوئي، النواة، الدالة | {exam} | 45")
    plan_id = re.search(rf"معرّف الخطة: `({ID})`", result_text(log)).group(1)
    run("خطة اليوم")
    today = result_text(log)
    assert plan_id in today and "بند 1" in today
    run(f"أنجزت {plan_id} 1")
    assert "تم تسجيل إنجاز البند 1" in result_text(log)
    run(f"أنجزت {plan_id} 99")
    assert log["errors"]
    run("سجل جلسة مذاكرة: أحياء | 30")
    run("تقدمي الدراسي")
    progress = result_text(log)
    assert "المهام المكتملة: 1 من" in progress and "جلسات المذاكرة: 1" in progress and "0.5 ساعة" in progress
    run("خطة اليوم")
    assert "بند 1" not in result_text(log).split("\n", 1)[-1] or "بند 1:" not in result_text(log)


def test_plan_command_that_mentions_an_exam_is_not_hijacked_into_a_new_exam(app):
    ns, log, run, _ = app
    run(f"اعمل خطة مذاكرة: امتحان الأحياء | الخلية، النواة | {SOON} | 60")
    assert log["launched"][-1][0] == "plan", log["launched"]
    run("اعمل دفتر دراسة: اختبارات الفيزياء")
    assert log["launched"][-1][0] == "notebook_create"
    run("اسأل من الملف: كيف أحل الاختبار؟")
    assert log["launched"][-1][0] == "ask_sources"
    run("اعمل امتحان على الملف")
    assert log["launched"][-1][0] == "exam"


def test_bad_plan_inputs_return_a_clear_message_not_a_silent_failure(app):
    ns, log, run, _ = app
    run("خطة مذاكرة: أحياء | الخلية | 2020-01-01 | 60")
    assert log["errors"] and "تاريخ" in log["errors"][0][1]
    run("خطة مذاكرة: أحياء")
    assert any("اكتب الخطة بهذا الشكل" in c[1] for c in log["chat"])


# --------------------------------------------------------------------------- model present but failing
def llm_variants():
    def boom(messages, purpose="study", max_tokens=1000):
        raise RuntimeError("429 rate limit")

    def garbage(messages, purpose="study", max_tokens=1000):
        return "عذرًا لا أستطيع المساعدة"

    def fenced(messages, purpose="study", max_tokens=1000):
        if purpose == "study_glossary":
            return "```json\n" + json.dumps([{"term": "الكلوروفيل", "definition": "صبغة تمتص الضوء"}], ensure_ascii=False) + "\n```"
        return "رد نصي من النموذج"
    return {"raises": boom, "garbage": garbage, "fenced-json": fenced}


@pytest.mark.parametrize("variant", ["raises", "garbage", "fenced-json"])
def test_every_study_option_survives_a_broken_or_odd_model(tmp_path, variant):
    llm = llm_variants()[variant]
    ns, log = h.load(tmp_path, llm=llm)
    doc = tmp_path / "bio.txt"; doc.write_text(AR, encoding="utf-8")
    ns["attachments_ref"]()[:] = [{"name": "bio.txt", "path": str(doc), "content": AR, "kind": "text"}]
    for label, prompt in h.menu_items():
        if prompt in SKIP:
            continue
        prompt = DIALOG_PROMPTS.get(prompt, prompt)
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        ns["handle_media_study_command"](prompt)
        assert not log["errors"], (variant, label, log["errors"])
        assert log["results"], (variant, label)


def test_model_answers_are_used_when_valid_and_validated_when_not(tmp_path):
    good = [{"type": "mcq", "question": "ما الذي يمتصه الكلوروفيل؟", "options": ["الضوء", "الصوت", "الحرارة", "الملح"],
             "correct_index": 0, "answer": "الضوء", "topic": "الكلوروفيل"},
            {"type": "mcq", "question": "سؤال معطوب", "options": ["أ", "ب"], "correct_index": 7}]

    def llm(messages, purpose="study", max_tokens=1000):
        return "```json\n" + json.dumps(good, ensure_ascii=False) + "\n```"
    suite = StudySuite(tmp_path, llm=llm)
    src = suite.import_source("bio", AR)
    quiz = suite.generate_quiz(src["id"], count=5, question_types=["mcq"])
    assert quiz["questions"][0]["question"] == "ما الذي يمتصه الكلوروفيل؟"
    assert all(q["question"] != "سؤال معطوب" for q in quiz["questions"])
    assert len(quiz["questions"]) == 5, "malformed model questions are dropped and the quiz is topped up from the source"


# --------------------------------------------------------------------------- other entry points
def test_slides_are_right_to_left_and_editable(app):
    ns, log, run, _ = app
    run("اعمل عرض شرائح")
    pptx = [p for p in links(result_text(log)) if p.suffix == ".pptx"][0]
    from pptx import Presentation
    deck = Presentation(str(pptx))
    rtl_paragraphs = [p for s in deck.slides for sh in s.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs
                      if p._p.pPr is not None and p._p.pPr.get("rtl") == "1"]
    assert len(deck.slides) >= 3 and rtl_paragraphs


def test_audio_overview_reports_clearly_when_no_voice_engine_exists(app):
    ns, log, run, _ = app
    import importlib.util
    run("اعمل ملخص صوتي")
    if importlib.util.find_spec("edge_tts") is None and importlib.util.find_spec("pyttsx3") is None:
        assert log["errors"] and "الملخص الصوتي" in log["errors"][0][1]
    else:
        assert log["results"] or log["errors"]


def test_video_command_without_a_file_explains_what_to_attach(app):
    ns, log, run, _ = app
    ns["attachments_ref"]().clear()
    run("لخص الفيديو")
    assert any("أرفق ملف فيديو" in c[1] for c in log["chat"])


def test_study_center_help_lists_the_commands_that_exist(app):
    ns, log, run, _ = app
    run("مركز الدراسة")
    text = log["chat"][-1][1]
    for needle in ("لخص الملف", "اعمل خريطة ذهنية", "خطة اليوم", "أنجزت", "اعمل قاموس مصطلحات", "راجع بطاقاتي"):
        assert needle in text


def test_no_attachment_reuses_last_saved_source_and_says_which(app):
    ns, log, run, _ = app
    run("لخص الملف")
    ns["attachments_ref"]().clear()
    run("اعمل قاموس مصطلحات")
    assert "قاموس مصطلحات: bio" in result_text(log)
    fresh = h.load(app[3] / "empty")
    ns2, log2 = fresh
    ns2["handle_media_study_command"]("اعمل قاموس مصطلحات")
    assert log2["errors"] and "أرفق ملفًا" in log2["errors"][0][1]


def test_source_header_markers_never_reach_generated_study_material(app):
    ns, log, run, _ = app
    marked = "[المصدر: ملف.pdf]\n" + AR
    ns["attachments_ref"]()[:] = [{"name": "ملف.pdf", "path": "", "content": marked, "kind": "text"}]
    run("ملاحظات كورنيل")
    run("اعمل خريطة ذهنية")
    mm = [r for r in ns["STUDY_SUITE"]._rows("reports") if r["type"] == "mind_map"][-1]["payload"]
    note = ns["STUDY_SUITE"]._rows("notes")[-1]
    assert "المصدر" not in json.dumps(mm, ensure_ascii=False) and "المصدر" not in json.dumps(note, ensure_ascii=False)


# --------------------------------------------------------------------------- focus timer (fake Qt, real code)
def test_focus_timer_counts_down_and_records_completed_session(tmp_path):
    def play(ctx):
        start = ctx.buttons[0]
        start.click()
        assert ctx.timer.active
        for _ in range(60):
            ctx.timer.timeout.fire()
        assert ctx.labels[1].text == "00:00" and ctx.messages
    suite, ctx = h.run_focus_timer(tmp_path, 1, play)
    sessions = suite._rows("sessions")
    assert len(sessions) == 1 and sessions[0]["minutes"] == 1 and sessions[0]["subject"] == "جلسة تركيز"


def test_focus_timer_pause_resume_and_partial_time_is_saved_on_close(tmp_path):
    def play(ctx):
        start, reset, close = ctx.buttons
        start.click()
        for _ in range(125):                       # 2 min 5 s of focus
            ctx.timer.timeout.fire()
        start.click(); assert not ctx.timer.active and start.text == "متابعة"
        start.click(); assert ctx.timer.active
        close.click()
    suite, ctx = h.run_focus_timer(tmp_path, 25, play)
    sessions = suite._rows("sessions")
    assert len(sessions) == 1 and sessions[0]["minutes"] == 2 and "قبل اكتمالها" in sessions[0]["note"]


def test_focus_timer_under_one_minute_is_not_recorded_and_reset_restores_clock(tmp_path):
    def play(ctx):
        start, reset, close = ctx.buttons
        start.click()
        for _ in range(20):
            ctx.timer.timeout.fire()
        reset.click()
        assert ctx.labels[1].text == "25:00" and start.text == "بدء" and not ctx.timer.active
    suite, ctx = h.run_focus_timer(tmp_path, 25, play)
    assert suite._rows("sessions") == []
