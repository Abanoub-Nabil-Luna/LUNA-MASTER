# -*- coding: utf-8 -*-
"""اختبارات المرحلة الثانية: محرك التفكير + الاسترجاع الهجين (embeddings + RRF)."""
from __future__ import annotations

import ast
import json
import math
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent

from loky_embeddings import (HybridRetriever, OpenAIEmbedder, GeminiEmbedder,
                             cosine, rrf_fuse)
from loky_cognition import ThinkingEngine, classify, format_result
from loky_foundation import UnifiedMemoryStore


# ---------- أدوات وهمية ----------

class FakeEmbedder:
    """متجهات حقيقية البنية (لمسة وهمية) مشتقة من كلمات النص نفسها."""

    def __init__(self, dim: int = 6):
        self.dim = dim
        self.calls = 0
        self.fail = False

    @property
    def available(self) -> bool:
        return True

    def embed(self, texts):
        self.calls += 1
        if self.fail:
            return None
        out = []
        for text in texts:
            vec = [0.0] * self.dim
            for word in str(text).split():
                vec[hash(word) % self.dim] += 1.0
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out


@pytest.fixture
def store(tmp_path):
    return UnifiedMemoryStore(tmp_path / "memory.json")


# ---------- rrf / cosine ----------

def test_rrf_prefers_items_high_in_both_rankings():
    fused = rrf_fuse([["a", "b", "c"], ["b", "a", "d"]], limit=3)
    ids = [x for x, _ in fused]
    assert set(ids[:2]) == {"a", "b"}


def test_cosine_zero_on_mismatched_vectors():
    assert cosine([1, 0], [1, 0, 0]) == 0.0
    assert cosine([1, 0], [1, 0]) == pytest.approx(1.0)


# ---------- HybridRetriever ----------

def test_retriever_without_embedder_stays_lexical():
    retriever = HybridRetriever(None)
    items = [{"id": "1", "text": "hello"}, {"id": "2", "text": "world"}]
    results, method = retriever.rerank("hello", items, limit=2)
    assert method == "lexical"
    assert results[0]["id"] == "1"


def test_retriever_fuses_dense_and_lexical_and_caches():
    embedder = FakeEmbedder()
    retriever = HybridRetriever(embedder)
    items = [
        {"id": "1", "text": "python threading locks"},
        {"id": "2", "text": "python asyncio loops"},
        {"id": "3", "text": "cooking pasta recipes"},
    ]
    results, method = retriever.rerank("python threading", items, limit=2)
    assert method == "lexical+dense+rrf"
    assert results[0]["id"] == "1"
    calls_after_first = embedder.calls
    retriever.rerank("python threading", items, limit=2)
    assert embedder.calls > calls_after_first  # استعلام جديد
    # كاش العناصر: إعادة الترتيب بنفس العناصر لا يعيد تضمينها مرة ثانية
    before = embedder.calls
    retriever.rerank("different query", items, limit=2)
    assert embedder.calls == before + 1  # نداء واحد للاستعلام فقط


def test_retriever_degrades_to_lexical_when_embedder_fails():
    embedder = FakeEmbedder()
    embedder.fail = True
    retriever = HybridRetriever(embedder)
    items = [{"id": "1", "text": "hello world"}]
    results, method = retriever.rerank("hello", items, limit=1)
    assert method == "lexical"
    assert results[0]["id"] == "1"


# ---------- UnifiedMemoryStore integration ----------

def test_store_search_lexical_without_embedder(store):
    store.add("python threading locks guide")
    store.add("cooking pasta")
    hits = store.search("python threading")
    assert hits and "retrieval_method" not in hits[0]


def test_store_search_hybrid_with_embedder(store):
    store.hybrid = HybridRetriever(FakeEmbedder())
    store.add("python threading locks guide")
    store.add("cooking pasta recipes")
    hits = store.search("python threading", limit=2)
    assert hits
    assert hits[0]["text"].startswith("python threading")
    assert hits[0].get("retrieval_method") == "lexical+dense+rrf"


def test_store_secret_rejection_unchanged(store):
    with pytest.raises(ValueError):
        store.add("مفتاحي api_key: gsk_1234567890abcdef")


# ---------- مزودات embeddings الحقيقية ----------

def test_embedders_unavailable_without_keys(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert GeminiEmbedder().available is False
    assert OpenAIEmbedder().available is False
    assert GeminiEmbedder().embed(["x"]) is None


def test_embedder_network_failure_returns_none(monkeypatch):
    import loky_embeddings as le

    def boom(*args, **kwargs):
        raise OSError("network down")

    monkeypatch.setattr(le.urllib.request, "urlopen", boom)
    embedder = GeminiEmbedder(api_key="fake-key")
    assert embedder.embed(["text"]) is None
    assert embedder.calls == 0


def test_embedder_from_env_none_without_keys(monkeypatch):
    import loky_embeddings as le
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert le.embedder_from_env() is None


# ---------- محرك التفكير ----------

def test_classify_simple_vs_complex():
    assert classify("اهلا").complexity == "simple"
    assert classify("قارن بين خيارات التخزين السحابي وحلل المخاطر ثم صمم خطة استراتيجية للمشروع" * 3).complexity == "complex"


def test_thinking_moderate_runs_draft_critic_correct():
    calls = []

    def llm(messages, task="reasoning"):
        calls.append(task)
        text = messages[-1]["content"]
        if "مراجع صارم" in messages[0]["content"]:
            return '{"score": 40, "issues": ["رقم خاطئ"], "risks": []}'
        return "جواب مصحح نهائي" if "المشاكل" in text else "جواب أولي"

    engine = ThinkingEngine(llm)
    result = engine.think("لماذا يفشل هذا الكود وحلل السبب بالتفصيل واشرح البدائل")
    assert "جواب مصحح نهائي" in result.answer
    assert result.calls >= 3
    assert any("نقد" in stage or "تصحيح" in stage for stage in result.stages)


def test_thinking_simple_single_call():
    calls = []

    def llm(messages, task="reasoning"):
        calls.append(task)
        return "رد سريع"

    result = ThinkingEngine(llm).think("اهلا")
    assert result.answer == "رد سريع"
    assert result.calls == 1


def test_thinking_never_exceeds_five_calls():
    def llm(messages, task="reasoning"):
        return "الإجابة النهائية: 42"

    engine = ThinkingEngine(llm, samples=3)
    result = engine.think("قارن وحلل وصمم خطة للمشروع مع حساب 12 * 3 تقريبًا")
    assert result.calls <= 5


def test_format_result_appends_low_confidence_note():
    def llm(messages, task="reasoning"):
        return "x"
    result = ThinkingEngine(llm).think("سؤال بسيط")
    result.confidence = 30
    assert "ثقتي" in format_result(result)


# ---------- حراسة الربط في main.py ----------

def test_main_wires_thinking_and_hybrid_retrieval():
    tree = ast.parse((BASE / "main.py").read_text(encoding="utf-8"))
    source = (BASE / "main.py").read_text(encoding="utf-8")
    WORKERS_SRC = (BASE / "modules" / "workers" / "background.py").read_text(encoding="utf-8")
    assert "ThinkingEngine(" in source
    assert "classify_request(" in source
    assert "thinking_fallback" in WORKERS_SRC  # أي فشل في التفكير يعود للمسار العادي
    assert "FOUNDATION.memory.hybrid" in source
    assert "embedder_from_env" in source


def test_grounding_issues_are_counted_and_reported():
    """فحص التأسيس: الأرقام غير الموجودة في المصادر تُحسب وتُوثق في النتيجة."""
    sources = ["التقرير الرسمي يقول إن المبيعات بلغت 25000 وحدة في 2024"]
    engine = ThinkingEngine(lambda messages, task="reasoning": "المبيعات بلغت 99000 وحدة",
                                           samples=1)
    result = engine.think("كم المبيعات؟", sources=sources)
    assert result.grounding_issues_count >= 1, "ungrounded number must be counted"
    assert any("مش موجود في المصادر" in issue for issue in result.issues)
    assert result.confidence < 100


def test_grounded_answer_has_zero_grounding_issues():
    sources = ["المبيعات بلغت 25000 وحدة في 2024"]
    engine = ThinkingEngine(lambda messages, task="reasoning": "المبيعات 25000 وحدة",
                                           samples=1)
    result = engine.think("كم المبيعات؟", sources=sources)
    assert result.grounding_issues_count == 0


# ---------- التخطيط متعدد الخطوات ----------

def _scripted_llm(responses):
    calls = {'n': 0}

    def llm(messages, task='reasoning'):
        idx = min(calls['n'], len(responses) - 1)
        calls['n'] += 1
        return responses[idx]

    llm.n = calls
    return llm


def test_multi_step_planning_decomposes_and_accumulates():
    plan = json.dumps({'steps': [
        {'title': 'جمع الأرقام', 'goal': 'استخرج أرقام المبيعات'},
        {'title': 'المقارنة', 'goal': 'قارن 2023 و2024'},
    ]}, ensure_ascii=False)
    llm = _scripted_llm([plan, 'خطوة1: المبيعات 100\nالإجابة النهائية: 100',
                         '{"score": 90}', 'خطوة2: النمو +20%\nالإجابة النهائية: النمو +20%',
                         '{"score": 85}', 'الإجابة النهائية: النمو 20% في 2024'])
    engine = ThinkingEngine(llm, samples=1)
    result = engine.think_multi_step('قارن مبيعات 2023 و2024')
    assert len(result.step_results) == 2
    assert result.step_results[0]['confidence'] == 90
    assert result.confidence == 87  # متوسط 90 و85
    assert any('تخطيط متعدد الخطوات' in s for s in result.stages)
    assert 'الإجابة النهائية' in result.answer


def test_multi_step_planning_falls_back_when_decomposition_fails():
    llm = _scripted_llm(['مش JSON خالص', 'إجابة مباشرة'])
    engine = ThinkingEngine(llm, samples=1)
    result = engine.think_multi_step('سؤال معقد')
    assert result.step_results == []
    assert result.answer  # مسار think العادي اشتغل
    assert llm.n['n'] >= 2


def test_multi_step_rejects_single_step_plan_and_low_confidence_flags():
    llm = _scripted_llm([json.dumps({'steps': [{'title': 'واحدة', 'goal': 'كل حاجة'}]}, ensure_ascii=False),
                         'إجابة'])
    engine = ThinkingEngine(llm, samples=1)
    result = engine.think_multi_step('سؤال')
    assert result.step_results == []  # خطة بخطوة واحدة = رفض والرجوع للمسار العادي

    plan2 = json.dumps({'steps': [
        {'title': 'أ', 'goal': 'أ'},
        {'title': 'ب', 'goal': 'ب'},
    ]}, ensure_ascii=False)
    llm2 = _scripted_llm([plan2, 'x\nالإجابة النهائية: ضعيفة', '{"score": 30, "issues": ["ناقص"]}',
                          'y\nالإجابة النهائية: ضعيفة كمان', '{"score": 35}',
                          'تجميع'])
    result2 = ThinkingEngine(llm2, samples=1).think_multi_step('مهمة')
    assert result2.confidence < 55
    assert any('ثقتها واطية' in i for i in result2.issues)
