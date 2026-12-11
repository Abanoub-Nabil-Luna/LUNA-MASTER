from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from loky_mode_router import all_mode_labels, choose_mode, normalize_text  # noqa: E402
from loky_v5_auto_router import should_route_to_agent  # noqa: E402


def test_default_conversation_does_not_trigger_tools():
    decision = choose_mode("صباح الخير يا لونا")
    assert decision.mode == "chat"
    assert decision.requires_agent is False
    assert decision.guidance


def test_teaching_mode_is_selected_for_explanation_and_quiz_requests():
    for prompt in (
        "علّميني التفاضل خطوة بخطوة",
        "فهمني الموضوع ببساطة",
        "اختبرني في قوانين نيوتن",
        "teach me algebra step by step",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "teaching", prompt
        assert decision.requires_agent is False


def test_study_material_has_priority_over_generic_teaching():
    decision = choose_mode("اشرحلي المحاضرة من ملفاتي")
    assert decision.mode == "study"
    assert decision.requires_agent is True


def test_platform_and_course_requests_select_study_mode_and_delegate():
    for prompt in (
        "افتحي موقع المذاكرة وشوفي كام محاضرة",
        "احسبي مدة كل محاضرة في الكورس",
        "ابحثي في مصادري عن قانون نيوتن",
        "كملي فحص الكورس من آخر نقطة",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "study", prompt
        assert decision.requires_agent is True


def test_general_browser_requests_select_browser_mode_and_delegate():
    for prompt in (
        "افتحي الموقع https://example.com",
        "ادخل على صفحة الدعم",
        "تصفح موقع الشركة",
        "افحص الصفحة الحالية",
        "open the website https://example.com",
        "browse the internet",
        "use the browser to open the page",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "browser", prompt
        assert decision.requires_agent is True
        assert should_route_to_agent(prompt) is True


def test_explicit_browser_prefix_selects_the_browser_agent():
    decision = choose_mode("وضع المتصفح: افتح صفحة الدعم")
    assert decision.mode == "browser"
    assert decision.requires_agent is True
    assert decision.explicit is True


def test_browser_mode_does_not_capture_plain_chat_or_general_research():
    assert choose_mode("يعني ايه المتصفح؟").mode != "browser"
    research = choose_mode("ابحثي عن أحدث أخبار الذكاء الاصطناعي")
    assert research.mode == "research"
    assert research.mode != "browser"


def test_research_requests_are_distinct_from_local_file_search():
    research = choose_mode("ابحثي عن أحدث أخبار الذكاء الاصطناعي وقارني المصادر")
    local = choose_mode("ابحثي في ملفاتي عن تقرير المشروع")
    assert research.mode == "research"
    assert research.requires_agent is True
    assert local.mode == "study"
    assert local.requires_agent is True


def test_explicit_comparison_and_fact_check_choose_research():
    decision = choose_mode("تحققي من المصادر وقارني المعلومات")
    assert decision.mode == "research"
    assert decision.requires_agent is True


def test_implementation_and_code_changes_choose_execution():
    for prompt in (
        "اختبر المشروع وأصلح الأخطاء",
        "نفّذ التعديل في main.py",
        "run tests and fix the bug",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "execution", prompt
        assert decision.requires_agent is True


def test_explicit_device_interactions_choose_computer_control():
    for prompt in (
        "افتحي برنامج الآلة الحاسبة",
        "اضغطي على زر الحفظ",
        "صغري النافذة الحالية",
        "switch window to Chrome",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "computer", prompt
        assert decision.requires_agent is True


def test_writing_planning_and_creative_modes_are_separate():
    assert choose_mode("اكتبي لي رسالة بريد رسمية").mode == "writing"
    assert choose_mode("اعملي خطة مذاكرة للأسبوع").mode == "planning"
    assert choose_mode("صممي صورة لونا هولوجرافية").mode == "creative"
    assert choose_mode("اكتب قصة خيال علمي").mode == "creative"


def test_explicit_mode_prefix_overrides_automatic_classification():
    teaching = choose_mode("وضع تعليمي: ابحث عن أفضل طريقة لفهم الكسور")
    writing = choose_mode("وضع كتابة: اكتب لي رسالة شكر")
    assert teaching.mode == "teaching" and teaching.explicit
    assert writing.mode == "writing" and writing.explicit


def test_focus_start_parses_arabic_digits_and_optional_reminders():
    decision = choose_mode("ابدأ وضع التركيز ٥٠ دقيقة واسمح بالتذكيرات")
    assert decision.mode == "focus"
    assert decision.focus_action == "start"
    assert decision.focus_minutes == 50
    assert decision.allow_reminders is True
    assert decision.explicit is True


def test_focus_duration_is_bounded_and_defaults_to_25_minutes():
    assert choose_mode("فعّل وضع التركيز").focus_minutes == 25
    assert choose_mode("ابدأ وضع التركيز 999 دقيقة").focus_minutes == 480


def test_focus_stop_and_status_are_explicit_commands():
    stop = choose_mode("أوقف وضع التركيز")
    status = choose_mode("اعرض حالة وضع التركيز")
    assert stop.mode == "focus" and stop.focus_action == "stop"
    assert status.mode == "focus" and status.focus_action == "status"


def test_active_focus_is_a_non_mutating_response_overlay():
    decision = choose_mode("ازيك يا لونا", focus_active=True)
    assert decision.mode == "focus"
    assert decision.requires_agent is False
    assert "لا تفتح موضوعًا جانبيًا" in decision.guidance


def test_visual_attachments_choose_vision_without_agent_delegation():
    decision = choose_mode("ما الذي يظهر في الصورة؟", has_attachments=True, has_images=True)
    assert decision.mode == "vision"
    assert decision.requires_agent is False


def test_text_attachments_can_choose_study_or_teaching():
    study = choose_mode("لخصي الملف المرفق", has_attachments=True)
    teaching = choose_mode("اشرح لي الفكرة ببساطة", has_attachments=True)
    assert study.mode == "study"
    assert teaching.mode == "teaching"


def test_mode_router_keeps_all_expected_modes_available():
    labels = all_mode_labels()
    assert set(labels) == {
        "chat", "teaching", "study", "research", "planning", "writing",
        "creative", "execution", "browser", "computer", "focus", "vision",
    }


def test_arabic_normalization_handles_diacritics_and_letter_variants():
    assert normalize_text("إشرَحْ لي الفكرة") == "اشرح لي الفكره"



def test_focus_support_request_selects_style_without_starting_session():
    decision = choose_mode("ساعديني أركز شوية")
    assert decision.mode == "focus"
    assert decision.focus_action == ""
    assert decision.requires_agent is False


def test_explicit_study_prefix_still_delegates_when_it_names_local_sources():
    decision = choose_mode("وضع مذاكرة: ابحثي في ملفاتي عن ملخص الفصل")
    assert decision.mode == "study"
    assert decision.explicit is True
    assert decision.requires_agent is True


def test_explicit_research_prefix_uses_research_tools_when_needed():
    decision = choose_mode("وضع بحث: قارني المصادر وتحققي من صحة النتائج")
    assert decision.mode == "research"
    assert decision.explicit is True
    assert decision.requires_agent is True


def test_past_tense_or_descriptive_execution_mentions_stay_in_chat():
    for prompt in (
        "أنا نفذت المشروع امبارح وخلصت",
        "المشكلة اتصلحت في آخر إصدار",
        "I fixed that bug yesterday",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "chat", prompt
        assert decision.requires_agent is False


def test_focus_status_accepts_common_egyptian_phrasing():
    for prompt in ("إيه حالة وضع التركيز؟", "ما هي حالة التركيز؟", "اعرض حالة وضع التركيز"):
        decision = choose_mode(prompt)
        assert decision.mode == "focus"
        assert decision.focus_action == "status"



def test_study_platform_inventory_delegates_to_browser_agent():
    decision = choose_mode("افتحي موقع المذاكرة وشوفي كام محاضرة")
    assert decision.mode == "study"
    assert decision.requires_agent is True


def test_study_verb_without_source_is_recognized_as_study():
    decision = choose_mode("ذاكرني قوانين الحركة")
    assert decision.mode == "study"


def test_focus_phrase_does_not_swallow_an_explicit_implementation_request():
    decision = choose_mode("عايزك تركز معايا وتصلح الخطأ في المشروع")
    assert decision.mode == "execution"
    assert decision.requires_agent is True



def test_english_file_and_course_requests_delegate_to_study_agent():
    for prompt in (
        "Search my files for the report",
        "Check the course material and list every lecture",
        "Open the learning platform and count the lectures",
    ):
        decision = choose_mode(prompt)
        assert decision.mode == "study", prompt
        assert decision.requires_agent is True
