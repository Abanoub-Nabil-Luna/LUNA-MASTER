import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from loky_study_suite import StudySuite, StudySuiteError
from loky_media_study_tools import MediaStudyTools

SAMPLE = (
    "Photosynthesis is the process by which green plants convert light energy into chemical energy. "
    "Chlorophyll absorbs light, while carbon dioxide and water are used to produce glucose and oxygen.\n\n"
    "The mitochondrion releases usable energy through cellular respiration. The nucleus stores genetic information.\n\n"
    "Newton's second law relates force, mass, and acceleration using F equals m times a."
)


def test_notebooks_group_sources_and_scope_search(tmp_path):
    suite = StudySuite(tmp_path)
    a = suite.import_source("Plants", "Chlorophyll absorbs light during photosynthesis in green plants. " + SAMPLE[:100])
    b = suite.import_source("Physics", "Gravity attracts objects with mass. " + SAMPLE[180:])
    notebook = suite.create_notebook("Biology notebook", "Biology", source_ids=[a["id"]])
    assert suite.add_source_to_notebook(notebook["id"], a["id"])
    assert suite.list_notebooks()[0]["source_count"] == 1
    assert suite.search_sources("chlorophyll", notebook_id=notebook["id"])
    assert suite.search_sources("gravity", notebook_id=notebook["id"]) == []
    assert suite.get_source(b["id"])
    with pytest.raises(StudySuiteError):
        suite.search_sources("chlorophyll", notebook_id="missing-notebook")


def test_study_guide_and_mindmap_fallbacks_are_saved(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source("Biology", SAMPLE)
    guide = suite.generate_study_guide(source["id"])
    mindmap = suite.generate_mind_map(source["id"])
    assert guide["overview"]
    assert guide["sections"]
    assert mindmap["root"] == "Biology"
    assert mindmap["nodes"]
    assert all(edge["from"] in ({"root"} | {node["id"] for node in mindmap["nodes"]})
               and edge["to"] in {node["id"] for node in mindmap["nodes"]}
               for edge in mindmap.get("edges", []))
    report_types = [x["type"] for x in suite._rows("reports")]
    assert report_types == ["study_guide", "mind_map"]


def test_mixed_quiz_generation_and_grading_records_gaps(tmp_path):
    response = [
        {"type": "mcq", "question": "ما الذي تمتصه مادة الكلوروفيل؟", "options": ["الضوء", "الصوت", "الحرارة", "الملح"], "correct_index": 0, "answer": "الضوء", "topic": "الكلوروفيل"},
        {"type": "multi_select", "question": "ما مدخلات البناء الضوئي؟", "options": ["الماء", "ثاني أكسيد الكربون", "الحديد", "الرمل"], "correct_indices": [0, 1], "answer": "الماء وثاني أكسيد الكربون", "topic": "البناء الضوئي"},
        {"type": "true_false", "question": "النواة تخزن المعلومات الوراثية.", "correct_boolean": True, "answer": "صح", "topic": "النواة"},
        {"type": "fill_blank", "question": "تنتج النباتات الجلوكوز والأكسجين من خلال _____.", "answer": "البناء الضوئي", "topic": "البناء الضوئي"},
        {"type": "short_answer", "question": "اشرح قانون نيوتن الثاني.", "answer": "يربط القوة بالكتلة والتسارع.", "topic": "قانون نيوتن الثاني"},
    ]

    def fake_llm(messages, purpose="study", max_tokens=1000):
        if purpose == "study_quiz":
            return json.dumps(response, ensure_ascii=False)
        if purpose == "study_guide":
            return json.dumps({"overview": "دليل تجريبي", "sections": [{"heading": "التمثيل الضوئي", "body": "شرح المصدر"}],
                               "key_terms": [{"term": "كلوروفيل", "definition": "صبغة تمتص الضوء"}],
                               "formulas": [], "exam_tips": ["راجع المصطلحات"], "self_check": ["ما وظيفة الكلوروفيل؟"]}, ensure_ascii=False)
        return "تمهيد قصير. ما الفكرة الأساسية؟"

    suite = StudySuite(tmp_path, llm=fake_llm)
    source = suite.import_source("Science", SAMPLE)
    quiz = suite.generate_quiz(source["id"], count=5,
                               question_types=["mcq", "multi_select", "true_false", "fill_blank", "short_answer"])
    assert [q["type"] for q in quiz["questions"]] == ["mcq", "multi_select", "true_false", "fill_blank", "short_answer"]
    grade = suite.grade_quiz(quiz["id"], [0, [0, 1], "صح", "البناء الضوئي", "إجابة مقالية"])
    assert grade["score"] == 4
    assert grade["auto_graded"] == 4
    assert grade["details"][-1]["needs_review"] is True

    # A wrong diagnostic response is persisted as an area to revisit.
    second = suite.generate_quiz(source["id"], count=5,
                                 question_types=["mcq", "multi_select", "true_false", "fill_blank", "short_answer"])
    suite.grade_quiz(second["id"], [3, [2], "خطأ", "شيء آخر", "لا أعرف"])
    assert suite.weak_topics(source["id"])


def test_guided_learning_session_persists_turns_and_adaptive_lesson(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source("Science", SAMPLE)
    session = suite.start_guided_learning(source["id"], "البناء الضوئي")
    assert session["status"] == "active"
    updated = suite.continue_guided_learning("النبات يمتص الضوء باستخدام الكلوروفيل")
    assert updated["step"] == 2
    assert len(updated["messages"]) == 3
    lesson = suite.generate_adaptive_lesson(source["id"])
    assert "درس علاجي" in lesson or "المفاهيم" in lesson


def test_mindmap_svg_and_editable_powerpoint_are_generated(tmp_path):
    tools = MediaStudyTools(tmp_path)
    mapping = {"root": "النبات", "nodes": [{"id": "a", "label": "الجذور"}, {"id": "b", "label": "الأوراق"}],
               "edges": [{"from": "root", "to": "a"}, {"from": "root", "to": "b"}]}
    svg = tools.create_mind_map_svg("النبات", mapping)
    ET.parse(svg)
    assert svg.stat().st_size > 500
    pytest.importorskip("pptx")
    deck = tools.create_study_slides("النبات", {"overview": "ملخص", "sections": [{"heading": "الجذور", "body": "تمتص الماء"}],
                                                  "key_terms": [{"term": "جذر", "definition": "جزء من النبات"}],
                                                  "formulas": [], "exam_tips": [], "self_check": []})
    from pptx import Presentation
    presentation = Presentation(str(deck))
    assert len(presentation.slides) >= 3


def test_main_exposes_study_tool_menu_and_core_study_commands():
    main_source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    # دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    for _extracted_ui in ("study_menu", "feature_centers", "integrations_center", "semantic_memory_page"):
        main_source = main_source + "\n" + Path(__file__).resolve().parents[1].joinpath("modules", "ui", _extracted_ui + ".py").read_text(encoding="utf-8")
    workers_source = Path(__file__).resolve().parents[1].joinpath("modules", "workers", "background.py").read_text(encoding="utf-8")
    for token in ("study_tools_button", "show_study_tools_menu", "مركز الدراسة", "اعمل اختبار تشخيصي",
                  "ابدأ التعلم الموجه", "اعمل خريطة ذهنية", "اعمل ملخص صوتي", "دفتر دراسة",
                  "قاموس مصطلحات", "ورقة قوانين", "مؤقت تركيز 25 دقيقة",
                  "_launch_media_study('exam'", "quiz_kind': 'diagnostic'"):
        assert token in main_source
    assert "self.mode == 'pdf'" in workers_source


def test_glossary_formula_sheet_and_concept_comparison_are_source_grounded(tmp_path):
    suite = StudySuite(tmp_path)
    text = (
        "The water cycle includes evaporation, condensation, and precipitation. "
        "Evaporation changes liquid water into water vapor when heat is added.\n\n"
        "Newton's second law is F = m * a, where F is force, m is mass, and a is acceleration. "
        "Force increases when mass or acceleration increases."
    )
    source = suite.import_source("Science", text)
    glossary = suite.generate_glossary(source["id"], limit=8)
    formulas = suite.generate_formula_sheet(source["id"])
    comparison = suite.compare_concepts(source["id"], "evaporation", "condensation")
    assert glossary["terms"]
    assert formulas["formulas"]
    assert "evaporation" in comparison.lower()
    assert "condensation" in comparison.lower()
    types = [x["type"] for x in suite._rows("reports")]
    assert types == ["glossary", "formula_sheet", "concept_comparison"]


def test_mind_map_keeps_root_edges_from_model(tmp_path):
    graph = {
        "root": "البناء الضوئي",
        "nodes": [{"id": "a", "label": "الكلوروفيل"}, {"id": "b", "label": "الجلوكوز"}],
        "edges": [{"from": "root", "to": "a", "label": "يمتص الضوء"},
                  {"from": "root", "to": "b", "label": "ينتج"}],
    }

    def fake_llm(messages, purpose="study", max_tokens=1000):
        if purpose == "study_mind_map":
            return json.dumps(graph, ensure_ascii=False)
        return "ok"

    suite = StudySuite(tmp_path, llm=fake_llm)
    source = suite.import_source("Biology", SAMPLE)
    mindmap = suite.generate_mind_map(source["id"])
    assert len(mindmap["edges"]) == 2
    assert all(edge["from"] == "root" for edge in mindmap["edges"])


def test_quiz_fallback_reports_actual_types_not_requested_types(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source("Science", SAMPLE)
    quiz = suite.generate_quiz(source["id"], count=5,
                               question_types=["mcq", "multi_select", "true_false", "fill_blank", "short_answer"])
    assert quiz["requested_question_types"] == ["mcq", "multi_select", "true_false", "fill_blank", "short_answer"]
    # question_types reports what was really generated (in order), never the request itself
    assert quiz["question_types"] == list(dict.fromkeys(q["type"] for q in quiz["questions"]))
    assert len(quiz["questions"]) == 5 and set(quiz["question_types"]) <= set(quiz["requested_question_types"])
    assert len(quiz["question_types"]) >= 4


def test_mixed_answer_parser_accepts_numbered_and_arabic_choices():
    import ast
    import re as regex
    source_path = Path(__file__).resolve().parents[1] / "main.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    function_node = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                         and node.name == "_parse_study_answers")
    module = ast.Module(body=[function_node], type_ignores=[])
    namespace = {"re": regex, "parse_mcq_answers": lambda raw: [raw]}
    exec(compile(module, str(source_path), "exec"), namespace)
    parse_answers = namespace["_parse_study_answers"]
    assert parse_answers("1=ب; 2=أ+ج; 3=صح; 4=مصطلح") == [1, [0, 2], "صح", "مصطلح"]
    assert parse_answers("1=2; 2=3") == [1, 2]
