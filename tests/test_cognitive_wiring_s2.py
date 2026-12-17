# -*- coding: utf-8 -*-
"""اختبارات تغطية الربط المعرفي (النظام 2 — cognitive_core).

تثبت أن محرك التفكير ومحرك التوقع حيّان فعليًا على المسار الافتراضي
للمحادثة — وليسا استيرادًا ميتًا كما ورد في سجل التدقيق القديم:

1) عقد الربط: THINKING وTHINKING_ENABLED وPREDICTION وclassify_request و
   format_thinking وis_prediction_request كلها أسماء إلزامية في REQUIRED
   داخل modules/workers/background.py، وbind() يرفض الربط الناقص أو الزائد.
2) سلوك AIWorker.run() مباشرة (بلا حلقة أحداث):
   - طلب معقد مع THINKING_ENABLED=True يمر عبر THINKING.think ثم format_thinking
     ويسجل تدقيقًا من نوع thinking_used.
   - الطلبات البسيطة تبقى نداءً واحدًا (لا تفكير) حتى مع تمكين المحرك.
   - تعطيل THINKING_ENABLED يعيد المسار السريع حتى للطلبات المعقدة.
   - فشل المحرك لا يكسر الرد: تراجع آمن إلى النداء الواحد مع تدقيق
     thinking_fallback.
   - طلبات التوقع تمر عبر PREDICTION.predict ولا تستدعي التفكير.
3) واجهة محرك التفكير الحقيقية موجودة وقابلة للاستيراد من
   modules/core/agents/loky_cognition.py عبر طبقة التوافق.

الاختبارات مكتوبة ولم تُشغَّل آليًا (بيئة الجلسة لا تنفذ كود المشروع) —
أوامر التشغيل على Windows بعد الدمج:
    set QT_QPA_PLATFORM=offscreen
    python -m pytest tests/test_cognitive_wiring_s2.py -v
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from modules.workers import background as bg


# ------------------------------------------------------------ كائنات اختبار
class _FakeCls:
    def __init__(self, complexity: str, kind: str = "general"):
        self.complexity = complexity
        self.kind = kind


class _FakeResult:
    def __init__(self, text: str = "RES"):
        self.text = text
        self.calls = 2
        self.confidence = 0.8
        self.grounding_issues_count = 0
        self.sources_count = 0
        self.stages = ["draft", "critique"]


class _FakeThinking:
    def __init__(self):
        self.calls = 0

    def think(self, request, context="", sources=None, **kwargs):
        self.calls += 1
        return _FakeResult()


class _FakePrediction:
    def __init__(self):
        self.calls = 0

    def predict(self, request, context="", sources=None, **kwargs):
        self.calls += 1
        return "PREDICTED"


class _FakeLok:
    def __init__(self):
        self.events = []

    def audit(self, event, payload=None):
        self.events.append((event, payload))


class _FakeAccuracy:
    def __init__(self):
        self.independent = SimpleNamespace(active_provider="")

    def verify(self, request, answer, **kwargs):
        return answer, {"issues": [], "corrected": False}


def _completion() -> dict:
    return {"text": "SINGLE", "fallback_used": False,
            "provider": "gemini", "primary_provider": "gemini"}


def _patch_worker_services(monkeypatch, *, complexity: str, kind: str = "general",
                           is_prediction: bool = False, thinking_enabled: bool = True,
                           thinking=None, prediction=None):
    """تركيب خدمات الربط اللازم لمسار AIWorker.run() بقيم مزيفة محكومة."""
    lok = _FakeLok()
    thinking = thinking if thinking is not None else _FakeThinking()
    prediction = prediction if prediction is not None else _FakePrediction()
    monkeypatch.setattr(bg, "THINKING", thinking)
    monkeypatch.setattr(bg, "THINKING_ENABLED", thinking_enabled)
    monkeypatch.setattr(bg, "PREDICTION", prediction)
    monkeypatch.setattr(bg, "classify_request", lambda request: _FakeCls(complexity, kind))
    monkeypatch.setattr(bg, "is_prediction_request", lambda request: is_prediction)
    monkeypatch.setattr(bg, "format_thinking", lambda result: "THINKING:" + result.text)
    monkeypatch.setattr(bg, "LOK", lok)
    monkeypatch.setattr(bg, "ACCURACY", _FakeAccuracy())
    monkeypatch.setattr(bg, "MODEL_ROUTER", SimpleNamespace(provider="gemini", api_key_env="X"))
    monkeypatch.setattr(bg, "_luna_model_is_ready", lambda purpose="chat": True)
    monkeypatch.setattr(bg, "_luna_model_complete_with_info", lambda *a, **k: _completion())
    return lok, thinking, prediction


def _run_worker() -> list:
    worker = bg.AIWorker(
        messages=[{"role": "system", "content": "SYS"},
                  {"role": "user", "content": "REQ"}],
        user_message="REQ",
        current_facts=[],
    )
    received = []
    worker.answer_ready.connect(lambda answer, facts: received.append((answer, facts)))
    worker.run()
    return received


# ------------------------------------------------------------ عقد الربط
@pytest.mark.parametrize("name", [
    "THINKING", "THINKING_ENABLED", "PREDICTION",
    "classify_request", "format_thinking", "is_prediction_request",
])
def test_required_services_include_cognition(name):
    assert name in bg.REQUIRED


def test_bind_rejects_incomplete_binding():
    with pytest.raises(RuntimeError):
        bg.bind(THINKING=object())


def test_bind_rejects_unknown_names():
    with pytest.raises(RuntimeError):
        bg.bind(**{name: object() for name in bg.REQUIRED}, NOT_DECLARED=1)


# ------------------------------------------------------------ السلوك الفعلي
def test_complex_request_goes_through_thinking_engine(monkeypatch):
    lok, thinking, prediction = _patch_worker_services(
        monkeypatch, complexity="complex")
    received = _run_worker()
    assert thinking.calls == 1
    assert prediction.calls == 0
    assert received and received[0][0] == "THINKING:RES"
    assert any(event == "thinking_used" for event, _payload in lok.events)


def test_simple_request_stays_single_call(monkeypatch):
    lok, thinking, prediction = _patch_worker_services(
        monkeypatch, complexity="simple")
    received = _run_worker()
    assert thinking.calls == 0
    assert received and received[0][0] == "SINGLE"
    assert not any(event == "thinking_used" for event, _payload in lok.events)


def test_disabled_thinking_keeps_fast_path(monkeypatch):
    lok, thinking, prediction = _patch_worker_services(
        monkeypatch, complexity="complex", thinking_enabled=False)
    received = _run_worker()
    assert thinking.calls == 0
    assert received and received[0][0] == "SINGLE"


def test_thinking_failure_falls_back_safely(monkeypatch):
    class _Broken(_FakeThinking):
        def think(self, request, context="", sources=None, **kwargs):
            raise RuntimeError("boom")

    lok, thinking, prediction = _patch_worker_services(
        monkeypatch, complexity="moderate", thinking=_Broken())
    received = _run_worker()
    assert received and received[0][0] == "SINGLE"
    assert any(event == "thinking_fallback" for event, _payload in lok.events)


def test_prediction_request_uses_prediction_engine(monkeypatch):
    lok, thinking, prediction = _patch_worker_services(
        monkeypatch, complexity="moderate", is_prediction=True)
    received = _run_worker()
    assert prediction.calls == 1
    assert thinking.calls == 0
    assert received and received[0][0] == "PREDICTED"
    assert any(event == "prediction_used" for event, _payload in lok.events)


# ------------------------------------------------------------ واجهة المحرك
def test_real_engine_interface_importable():
    from modules.core.agents.loky_cognition import (
        PredictionEngine,
        ThinkingEngine,
        classify,
        format_result,
        is_prediction_request,
    )

    assert callable(classify) and callable(format_result)
    assert callable(is_prediction_request)
    assert issubclass(ThinkingEngine, object)
    assert issubclass(PredictionEngine, object)
    verdict = classify("ما هي عاصمة فرنسا؟")
    assert verdict.complexity in ("simple", "moderate", "complex")
