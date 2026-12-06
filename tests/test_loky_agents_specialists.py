from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_agents import AGENTS, Orchestrator, route  # noqa: E402


def test_open_eidon_specialist_roles_are_adapted_without_external_tool_ids():
    expected = {
        "debugger",
        "qa_engineer",
        "fact_checker",
        "security_auditor",
        "code_reviewer",
        "architect",
        "translator",
        "tutor",
        "meeting_prep",
        "inbox_triager",
    }
    assert expected.issubset(AGENTS)
    for key in expected:
        spec = AGENTS[key]
        assert spec.label
        assert spec.prompt
        assert spec.task in {"code", "reasoning", "writing"}
        # The role layer describes behavior only. Tool permissions remain in LUNA.
        assert not any(tool in spec.prompt for tool in (
            "shell_exec", "file_write", "code_interpreter", "browser_tool",
        ))


def test_router_selects_specialist_roles_for_their_intended_tasks():
    cases = [
        ("اشرح سبب الخطأ في traceback وstack trace", "debugger"),
        ("نفذ اختبارات pytest و E2E وراجع GitHub Actions", "qa_engineer"),
        ("تحقق من صحة الادعاء وهل المعلومة مضللة", "fact_checker"),
        ("اعمل security audit للـOWASP vulnerability", "security_auditor"),
        ("اعمل مراجعة كود review code قبل الدمج", "code_reviewer"),
        ("صمم system architecture وحدود المكونات", "architect"),
        ("ترجم النص للعربية مع الحفاظ على النبرة", "translator"),
        ("علمني المفهوم خطوة بخطوة مع أمثلة", "tutor"),
        ("جهز الاجتماع واكتب meeting agenda", "meeting_prep"),
        ("اعمل inbox triage وفرز البريد حسب الأولوية", "inbox_triager"),
    ]
    for request, expected in cases:
        selected = route(request, max_agents=1)
        assert selected == [expected], (request, expected, selected)


def test_specialist_agent_runs_through_the_existing_luna_orchestrator():
    seen = []

    def fake_llm(messages, task):
        seen.append((messages, task))
        return "خطة تشخيص: اجمع traceback، اعزل السبب، ثم اختبر الإصلاح."

    result = Orchestrator(fake_llm).run(
        "debug traceback للخطأ في التطبيق", verify=False
    )
    assert result["agent"] == "debugger"
    assert "سبب" in result["answer"]
    assert seen and seen[0][1] == "code"
    assert "مهندس تشخيص أعطال" in seen[0][0][0]["content"]



def test_specialist_agent_outputs_are_redacted_before_parent_handoff():
    secrets = {
        "api": "SPECIALIST_API_SECRET_123",
        "bearer": "SPECIALIST_BEARER_SECRET_456",
        "json": "SPECIALIST_JSON_SECRET_789",
    }

    def fake_llm(_messages, _task):
        return (
            f"استخدم api_key={secrets['api']} "
            f"Authorization: Bearer {secrets['bearer']} "
            f'{{"access_token":"{secrets["json"]}"}} '
            "والنتيجة العادية محفوظة."
        )

    answer = Orchestrator(fake_llm).run_agent("researcher", "لخص")
    for secret in secrets.values():
        assert secret not in answer
    assert "api_key=[redacted]" in answer
    assert "Authorization: [redacted]" in answer
    assert '"access_token":"[redacted]"' in answer
    assert "والنتيجة العادية محفوظة." in answer



def test_council_redacts_specialist_review_conflicts_and_final_synthesis():
    secrets = {
        "child": "COUNCIL_CHILD_SECRET_111",
        "review": "COUNCIL_REVIEW_SECRET_222",
        "final": "COUNCIL_FINAL_SECRET_333",
    }

    def fake_llm(messages, task):
        system = messages[0]["content"]
        if "رئيس مجلس مراجعة" in system:
            return (
                '{"conflicts":["Bearer ' + secrets["review"] + '"],'
                '"agreement":75}'
            )
        if "وحّد أفضل ما في إجابات الوكلاء" in system:
            return "النتيجة النهائية: api_key=" + secrets["final"] + " — اكتملت المراجعة."
        if task == "code":
            return "ملاحظة داخلية token=" + secrets["child"]
        return "إجابة بحث عادية سليمة."

    result = Orchestrator(fake_llm).council(
        "راجع الكود", roles=["coder", "researcher"]
    )
    serialized = str(result)
    for secret in secrets.values():
        assert secret not in serialized
    assert "token=[redacted]" in serialized
    assert any("[redacted]" in conflict for conflict in result["conflicts"])
    assert "api_key=[redacted]" in result["final"]
    assert "اكتملت المراجعة." in result["final"]
