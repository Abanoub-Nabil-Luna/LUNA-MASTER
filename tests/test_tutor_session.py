# -*- coding: utf-8 -*-
"""اختبارات المرحلة D — جلسة المعلّم التفاعلية عبر المسار الحقيقي.

رحلة كاملة عبر موجّه الأوامر والعامل الخلفي: بدء جلسة، إجابات صحيحة وخاطئة،
سُلّم تلميحات لا يكشف الحل، كشف صريح لا يُحتسب إتقانًا، تسجيل كل إجابة بحالتها
في ملف المتعلم، والخطأ يتحول لبطاقة مراجعة مرتبطة بالمادة.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402

MODEL_SOLVER = {
    "givens": ["كتلة الجسم 3 كجم", "التسارع 4 م/ث²"],
    "required": "القوة المؤثرة",
    "steps": [
        {"explanation": "احسب القوة بالضرب", "expression": "3*4", "result": 12},
        {"explanation": "حوّل إلى نيوتن", "expression": "12*1", "result": 12},
    ],
    "answer": "القوة = 12 نيوتن",
    "hint": "القوة تساوي حاصل ضرب كميتين معطاتين في المسألة.",
}


def _fake_llm_factory(store):
    def fake_llm(messages, purpose="", max_tokens=0, **kwargs):
        store["calls"] = store.get("calls", 0) + 1
        import json
        return "```json\n" + json.dumps(MODEL_SOLVER, ensure_ascii=False) + "\n```"
    return fake_llm


@pytest.fixture
def app(tmp_path):
    store = {}
    ns, log = h.load(tmp_path, llm=_fake_llm_factory(store))
    doc = tmp_path / "phys.txt"
    doc.write_text("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع. " * 6, encoding="utf-8")
    ns["attachments_ref"]()[:] = [{"name": "phys.txt", "path": str(doc),
                                   "content": "قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع. " * 6,
                                   "kind": "text"}]

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        consumed = ns["handle_media_study_command"](command)
        return consumed, log

    return ns, log, run, store


def _result_text(log):
    return "\n".join(str(x[1] if isinstance(x, tuple) else x) for x in log["results"])


def test_full_tutor_session_journey(app):
    ns, log, run, store = app
    consumed, _ = run("درّسني: جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    assert consumed and store["calls"] == 1
    first = _result_text(log)
    assert "الخطوة 1 من 2" in first and "المعطيات" in first
    assert "12" not in first.split("جرّب")[0], "لا كشف للناتج قبل محاولة الطالب"
    # خطأ أول → رسالة تحفيزية بلا كشف
    consumed, _ = run("إجابة المعلّم: 7")
    assert "❌" in _result_text(log)
    suite = ns["STUDY_SUITE"]
    # الخطأ تحول لبطاقة مراجعة مستحقة
    assert any(c.get("kind") == "error" for c in suite.list_flashcards(due_only=True))
    # تلميح → إجابة صحيحة بتلميح = hinted
    consumed, _ = run("تلميح المعلّم")
    assert "💡" in _result_text(log)
    consumed, _ = run("إجابة المعلّم: 12")
    assert "✅" in _result_text(log) and "الخطوة 2 من 2" in _result_text(log)
    # الخطوة الثانية بلا تلميح = independent
    consumed, _ = run("إجابة المعلّم: 12")
    assert "🎉" in _result_text(log) and "12 نيوتن" in _result_text(log)
    profile = {(t["subject"], t["topic"]): t for t in suite.learner_profile()["topics"]}
    tutor_topics = {k: v for k, v in profile.items() if "جسم كتلته" in k[1]}
    assert tutor_topics, "أداء الطالب اتسجل في ملف المتعلم"
    topic = list(tutor_topics.values())[0]
    assert topic["revealed"] == 0
    # الإجابة الأولى كانت بتلميح (hinted) — الإتقان من المستقلة فقط
    assert topic["hinted_correct"] == 1


def test_tutor_reveal_counts_as_revealed_not_mastery(app):
    ns, log, run, store = app
    run("درّسني: مسألة عن قوة")
    run("كشف الخطوة")
    suite = ns["STUDY_SUITE"]
    topic = suite.learner_profile()["topics"][0]
    assert topic["revealed"] == 1, "الكشف الصريح سُجل كـ revealed"
    assert topic["mastery"] == 0, "الكشف لا يُحتسب إتقانًا"
    assert "كُشفت" in _result_text(log)


def test_tutor_session_persists_and_resumes_after_restart(app, tmp_path):
    ns, log, run, store = app
    run("درّسني: جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    run("إجابة المعلّم: 12")
    suite = ns["STUDY_SUITE"]
    # إعادة تشغيل التطبيق: instance جديد على نفس study_data
    import loky_study_suite
    fresh = loky_study_suite.StudySuite(ns["STUDY_SUITE"].root.parent, llm=None)
    session = fresh._active_tutor_session(None, fresh._rows("tutor_sessions"))
    assert session and session["status"] == "active", "الجلسة محفوظة وقابلة للاستئناف"
    assert session["index"] == 1, "التقدم المحرز محفوظ"
    reply = fresh.tutor_answer("12")
    assert "🎉" in reply["messages"][-1]["content"], "استكمال الجلسة بعد إعادة الفتح يعمل"
    assert fresh._rows("tutor_sessions")[0]["status"] == "completed"


def test_tutor_without_model_is_honest_and_local_tools_still_work(tmp_path):
    import loky_study_suite
    suite = loky_study_suite.StudySuite(tmp_path, llm=None)
    pack = suite.start_tutor_session("مسألة حسابية")
    assert pack["status"] == "unavailable_needs_model"
    assert "setup" in pack
    # التحقق الحسابي المحلي يشتغل دائمًا دون نموذج
    from loky_tutor_engine import verify_expression, hint_leaks_answer
    check = verify_expression("3*4", 12)
    assert check["verified"] is True and check["engine"] in ("local", "sympy"), \
        "التحقق المحلي يشتغل بلا نموذج (محرك خالص أو SymPy محلي)"
    leaked, reason = hint_leaks_answer("الناتج هو 12 نيوتن", "12 نيوتن")
    assert leaked and reason, "حماية التلميحات تكشف تسريب الرقم النهائي"
