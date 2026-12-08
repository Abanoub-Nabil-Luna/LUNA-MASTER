# -*- coding: utf-8 -*-
"""اختبارات طبقة التقييم الأعمق الاختيارية (DeepEval) — بدون شبكة ولا حزم خارجية.

الفحوص الحاكمة:
- الحزمة غير مثبتة → DeepEvalError واضح والتقييم الداخلي يفضل كما هو (fail-closed).
- الفحص الآلي هو الحاكم: درجة DeepEval إشارة إضافية لا تغيّر ok أبدًا.
- تجربة شاملة بتغليف وهمي لأدنى واجهة deepeval: نفس تدفق run_eval + backend=deepeval.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_eval_deepeval as de  # noqa: E402
from loky_eval import Case  # noqa: E402
from loky_eval_deepeval import DeepEvalError, assemble, combine_result, is_available, run_deepeval_eval  # noqa: E402


# ---------------------------------------------------------------- fail-closed

def test_unavailable_reports_requirement(monkeypatch):
    monkeypatch.setattr(de, "is_available", lambda: (False, "deepeval غير مثبت (اختبار)."))
    with pytest.raises(DeepEvalError, match="deepeval غير مثبت"):
        run_deepeval_eval(lambda messages, **kw: "لا يهم")


def test_is_available_safe_without_package(monkeypatch):
    sys.modules.pop("deepeval", None)
    ok, reason = is_available()
    if ok:
        pytest.skip("deepeval مثبت فعليًا في هذه البيئة")
    assert "غير مثبت" in reason


# ---------------------------------------------------------------- المساعدات النقية

def test_machine_check_governs_not_deepeval_score():
    ok, reason = combine_result(False, "الإجابة لا تحتوي 395", 0.95)
    assert ok is False
    assert "395" in reason and "0.95" in reason
    ok2, reason2 = combine_result(True, "صحيح", None)
    assert ok2 is True
    assert "|" not in reason2  # بدون درجة لا يُضاف قسم DeepEval


def test_assemble_shape_and_rounding():
    d = assemble("c1", True, "صحيح | جودة الصياغة (DeepEval): 0.8534", 3, ["math"], "الناتج", 1.234, 0.8534)
    assert d["id"] == "c1" and d["ok"] is True
    assert d["deepeval"] == 0.853 and d["seconds"] == 1.2
    d2 = assemble("c2", False, "خطأ: ValueError", 0, [], "", 0.5, None)
    assert "deepeval" not in d2


# ---------------------------------------------------------------- تجربة شاملة بتغليف وهمي

@pytest.fixture
def fake_deepeval(monkeypatch):
    """أدنى واجهة متوافقة مع الاستخدام الفعلي: GEval + LLMTestCase + DeepEvalBaseLLM."""
    recorded: dict = {}

    class LLMTestCase:
        def __init__(self, input=None, actual_output=None, **kw):
            self.input = input
            self.actual_output = actual_output

    class GEval:
        def __init__(self, name=None, criteria=None, evaluation_params=None, model=None, threshold=0.7, **kw):
            self.name = name
            self.score = None
            self.reason = ""
            recorded["threshold"] = threshold
            recorded["model_type"] = type(model).__name__
            recorded["params"] = evaluation_params

        def measure(self):
            self.score = 0.85

    class DeepEvalBaseLLM:
        pass

    pkg = types.ModuleType("deepeval")
    metrics = types.ModuleType("deepeval.metrics")
    test_case = types.ModuleType("deepeval.test_case")
    models = types.ModuleType("deepeval.models")
    metrics.GEval = GEval
    test_case.LLMTestCase = LLMTestCase
    models.DeepEvalBaseLLM = DeepEvalBaseLLM
    pkg.metrics = metrics
    pkg.test_case = test_case
    pkg.models = models
    monkeypatch.setitem(sys.modules, "deepeval", pkg)
    monkeypatch.setitem(sys.modules, "deepeval.metrics", metrics)
    monkeypatch.setitem(sys.modules, "deepeval.test_case", test_case)
    monkeypatch.setitem(sys.modules, "deepeval.models", models)
    monkeypatch.setattr(de, "is_available", lambda: (True, ""))
    return recorded


def test_end_to_end_with_fake_deepeval(fake_deepeval):
    llm = lambda messages, **kw: "الناتج النهائي 395"  # noqa: E731
    cases = [Case("t1", "احسب 17 × 23 + 4", lambda res, env: (True, "صحيح"))]
    report = run_deepeval_eval(llm, cases=cases)
    assert report["backend"] == "deepeval"
    assert report["passed"] == 1 and report["total"] == 1 and report["score"] == 100
    row = report["results"][0]
    assert row["ok"] is True and row["deepeval"] == 0.85
    assert "جودة الصياغة" in row["reason"]
    # موديل التطبيق هو من تم تمريره لـGEval (لا مزود جديد ولا مفاتيح)
    assert fake_deepeval["model_type"] == "_AppBaseLLM"
    assert fake_deepeval["params"][0].input == "احسب 17 × 23 + 4"


def test_geval_failure_never_breaks_the_run(fake_deepeval):
    class GEvalBroken:
        def __init__(self, **kw):
            raise RuntimeError("تعذر التهيئة")

    fake_deepeval["break_it"] = True
    metrics_mod = sys.modules["deepeval.metrics"]
    metrics_mod.GEval = GEvalBroken
    llm = lambda messages, **kw: "الناتج النهائي"  # noqa: E731
    cases = [Case("t1", "سؤال", lambda res, env: (True, "صحيح"))]
    report = run_deepeval_eval(llm, cases=cases)
    assert report["passed"] == 1
    row = report["results"][0]
    assert "deepeval" not in row  # تعذر التقييم → يُسجّل بدون درجة ولا انهيار
    metrics_mod.GEval = sys.modules["deepeval.metrics"].GEval  # استعادة رمزية للاختبارات التالية
