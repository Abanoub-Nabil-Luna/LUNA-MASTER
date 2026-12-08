# -*- coding: utf-8 -*-
"""اختبارات مصنع الذاكرة والخلفيات الاختيارية (mem0 / Graphiti) — بدون شبكة ولا حزم خارجية.

الفحوص الحاكمة:
- بدون متغير البيئة يرجع المصنع SemanticMemory المحلية بالضبط (صفر كسر).
- اختيار صري غير معروف → ValueError فورًا.
- اختيار صري لحزمة غير مثبتة → MemoryBackendError برسالة واضحة (fail-closed، يُسجَّل في audit).
- عقد SemanticMemory الكامل (add/search/observe/learn_from_correction/context_block/
  consolidate/forget/stats/close) مُطبَّق على الخلفيتين الاختياريتين بعملاء مزيّفة محلية.
- الأسرار مرفوضة قبل أي تخزين في الخلفيتين.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_memory_factory as factory  # noqa: E402
import loky_memory_graphiti as gm  # noqa: E402
import loky_memory_mem0 as mm  # noqa: E402
from loky_memory_factory import (  # noqa: E402
    MemoryBackendError,
    build_memory_backend,
    memory_backend_status,
    selected_backend,
)
from loky_memory_graphiti import (  # noqa: E402
    GraphitiMemory,
    GraphitiMemoryError,
    format_context,
    observe_pick,
    read_config,
)
from loky_memory_mem0 import Mem0SemanticMemory  # noqa: E402
from loky_memory_plus import SemanticMemory  # noqa: E402


# ---------------------------------------------------------------- المصنع

def test_default_backend_is_semantic_memory(tmp_path, monkeypatch):
    monkeypatch.delenv("LOKY_MEMORY_BACKEND", raising=False)
    backend = build_memory_backend(tmp_path)
    assert isinstance(backend, SemanticMemory)


@pytest.mark.parametrize("choice", ["default", "local"])
def test_explicit_default_choices_are_local(tmp_path, monkeypatch, choice):
    monkeypatch.setenv("LOKY_MEMORY_BACKEND", choice)
    assert isinstance(build_memory_backend(tmp_path), SemanticMemory)
    assert selected_backend() == choice


def test_unknown_backend_fails_fast(tmp_path, monkeypatch):
    monkeypatch.setenv("LOKY_MEMORY_BACKEND", "redis")
    with pytest.raises(ValueError, match="LOKY_MEMORY_BACKEND غير معروف"):
        build_memory_backend(tmp_path)


def test_mem0_unavailable_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("LOKY_MEMORY_BACKEND", "mem0")
    monkeypatch.setattr(mm, "is_available", lambda: (False, "mem0ai غير مثبت (اختبار)."))
    with pytest.raises(MemoryBackendError, match="mem0ai غير مثبت"):
        build_memory_backend(tmp_path)


def test_graphiti_unavailable_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("LOKY_MEMORY_BACKEND", "graphiti")
    monkeypatch.setattr(gm, "is_available", lambda: (False, "graphiti-core غير مثبت (اختبار)."))
    with pytest.raises(MemoryBackendError, match="graphiti-core غير مثبت"):
        build_memory_backend(tmp_path)


def test_status_reports_selection_and_availability(monkeypatch):
    monkeypatch.delenv("LOKY_MEMORY_BACKEND", raising=False)
    assert memory_backend_status() == {"selected": "default", "backend": "SemanticMemory",
                                       "available": True, "reason": ""}
    monkeypatch.setenv("LOKY_MEMORY_BACKEND", "graphiti")
    monkeypatch.setattr(gm, "is_available", lambda: (False, "graphiti-core غير مثبت (اختبار)."))
    status = memory_backend_status()
    assert status["selected"] == "graphiti"
    assert status["backend"] == "GraphitiMemory"
    assert status["available"] is False
    assert "graphiti-core" in status["reason"]


# ---------------------------------------------------------------- إعداد Graphiti

def test_graphiti_config_requires_all_keys(monkeypatch):
    monkeypatch.delenv("LOKY_GRAPHITI_URI", raising=False)
    with pytest.raises(GraphitiMemoryError, match="LOKY_GRAPHITI_URI"):
        read_config({})


def test_graphiti_config_full_read(monkeypatch):
    env = {
        "LOKY_GRAPHITI_URI": "bolt://127.0.0.1:7687",
        "LOKY_GRAPHITI_USER": "luna",
        "LOKY_GRAPHITI_PASSWORD": "s3cret",
        "LOKY_GRAPHITI_LLM_BASE_URL": "http://127.0.0.1:11434/v1",
        "LOKY_GRAPHITI_LLM_MODEL": "llama3.1",
        "LOKY_GRAPHITI_EMBED_DIM": "768",
        "LOKY_GRAPHITI_TIMEOUT": "30",
    }
    cfg = read_config(env)
    assert cfg["uri"] == "bolt://127.0.0.1:7687"
    assert cfg["llm_base_url"] == "http://127.0.0.1:11434/v1"
    assert cfg["timeout"] == 30
    assert cfg["embed_dim"] == 768


def test_graphiti_init_fail_closed_without_package(tmp_path, monkeypatch):
    monkeypatch.setattr(gm, "is_available", lambda: (False, "graphiti-core غير مثبت (اختبار)."))
    with pytest.raises(GraphitiMemoryError, match="غير مثبت"):
        GraphitiMemory(tmp_path)


# ---------------------------------------------------------------- مراقبة الحقائق

def test_observe_pick_matches_semantic_memory_behavior():
    assert observe_pick("اسمي أحمد محمود")[0] == "user"
    assert observe_pick("احفظ إن مينا بيجيب خبز يوم الجمعة")[0] == "episodic"
    assert observe_pick("الجو حلو النهارده والسماء صافية") is None
    assert observe_pick("اسمي X") is None  # أقصر من الحد (8 حروف)


def test_format_context_matches_semantic_memory_format():
    hits = [{"kind": "user", "text": "اسمه أحمد"}, {"kind": "procedural", "text": "تصحيح"}]
    block = format_context(hits)
    assert block.startswith("[ذاكرة LUNA")
    assert "(عنه) اسمه أحمد" in block
    assert "(تعلّمت) تصحيح" in block
    assert format_context([]) == ""


# ---------------------------------------------------------------- عقد Graphiti كامل

class FakeGraphiti:
    """عميل مزيّف بنفس الواجهة المتوقعة من graphiti-core (بدون شبكة)."""

    def __init__(self):
        self.added: list[dict] = []
        self.removed: list[str] = []
        self.search_results: list[dict] | None = None

    def add(self, text, kind="semantic", project="personal", source="user"):
        self.added.append({"text": text, "kind": kind, "project": project, "source": source})
        return f"uuid-{len(self.added)}"

    def search(self, query, limit=10, project=None):
        if self.search_results is not None:
            rows = self.search_results
        else:
            rows = [
                {"fact": a["text"], "uuid": f"uuid-{i + 1}", "valid_at": "", "created_at": "2026-12-07T10:00:00"}
                for i, a in enumerate(self.added)
            ]
        out = []
        for row in rows:
            if project and any(a["text"] == row["fact"] and a["project"] != project for a in self.added):
                continue
            if all(w in row["fact"] for w in query.split()):
                out.append(row)
        return out[:limit]

    def remove(self, uuid):
        self.removed.append(uuid)


@pytest.fixture
def gmem(tmp_path):
    fake = FakeGraphiti()
    backend = GraphitiMemory(tmp_path, client=fake)
    return backend, fake


def test_graphiti_add_and_search_contract(gmem):
    backend, fake = gmem
    res = backend.add("اسمي أحمد محمود وأنا مهندس برمجيات", kind="user")
    assert res["action"] == "added"
    assert res["item"]["kind"] == "user"
    assert res["item"]["project"] == "personal"
    fake.search_results = [{"fact": "اسمي أحمد محمود وأنا مهندس برمجيات", "uuid": "uuid-1",
                            "valid_at": "", "created_at": "2026-12-07T10:00:00"}]
    rows = backend.search("أحمد مهندس")
    assert len(rows) == 1
    row = rows[0]
    for key in ("id", "text", "kind", "project", "updated", "meta", "distance"):
        assert key in row
    assert row["kind"] == "user"
    # فلتر kind يطابق فقط النوع المسجّل في الفهرس الجانبي
    assert backend.search("أحمد مهندس", kind="semantic") == []


def test_graphiti_rejects_secrets_before_store(gmem):
    backend, fake = gmem
    res = backend.add("كلمة المرور بتاعتي 1234 واسمي أحمد")
    assert res["action"] == "rejected"
    assert "حساسة" in res["reason"]
    assert fake.added == []
    assert backend.stats()["total"] == 0


def test_graphiti_observe_only_facts_and_explicit(gmem):
    backend, _fake = gmem
    assert backend.observe("الجو حلو النهارده والسماء صافية", source="chat") is None
    res = backend.observe("اسمي أحمد محمود", source="chat")
    assert res is not None and res["item"]["kind"] == "user"
    res2 = backend.observe("احفظ إن مينا بيجيب خبز يوم الجمعة", source="chat")
    assert res2 is not None and res2["item"]["kind"] == "episodic"


def test_graphiti_forget_hides_and_removes(gmem):
    backend, fake = gmem
    backend.add("مسمار المشروع اتظبط أمس في المبنى الجديد")
    assert backend.forget("مسمار المشروع") == 1
    assert fake.removed and fake.removed[0].startswith("uuid-")
    assert backend.search("مسمار المشروع") == []
    assert backend.forget("كلمة مش موجودة") == 0


def test_graphiti_correction_context_stats_consolidate_close(gmem):
    backend, fake = gmem
    res = backend.learn_from_correction("المعادلة غلط", "المعادلة الصح x=6")
    assert res["item"]["kind"] == "procedural"
    assert res["item"]["text"].startswith("تصحيح من المستخدم:")
    fake.search_results = [{"fact": res["item"]["text"], "uuid": "uuid-1",
                            "valid_at": "", "created_at": "2026-12-07T10:00:00"}]
    block = backend.context_block("تصحيح المعادلة")
    assert block.startswith("[ذاكرة LUNA") and "(تعلّمت)" in block
    assert backend.context_block("لا يوجد شيء نهائيًا عن هذا") == ""
    stats = backend.stats()
    assert stats["procedural"] == 1 and stats["total"] == 1
    assert backend.consolidate() == {"merged": 0, "total": 1}
    backend.close()  # لا استثناءات مع عميل مُحقون


# ---------------------------------------------------------------- عقد mem0 كامل

class FakeMem0:
    """عميل مزيّف بنفس واجهة Mem0Memory (add قوائم / search نتائج text)."""

    def __init__(self):
        self.added: list[tuple[list[str], list[dict] | None]] = []
        self.deleted: list[str] = []
        self.search_results: list[dict] | None = None

    def add(self, texts, metas=None):
        self.added.append((list(texts), metas))
        return len(texts)

    def search(self, query, k=5, user_id=""):
        if self.search_results is not None:
            rows = self.search_results
        else:
            rows = [{"text": ts[0], "meta": {"user_id": user_id}} for ts, _m in self.added]
        return [r for r in rows if all(w in r["text"] for w in query.split())][:k]

    def delete(self, memory_id=""):
        self.deleted.append(memory_id)
        return True

    def close(self):
        pass


@pytest.fixture
def mmem(tmp_path):
    fake = FakeMem0()
    backend = Mem0SemanticMemory(tmp_path, client=fake)
    return backend, fake


def test_mem0_add_and_search_contract(mmem):
    backend, fake = mmem
    res = backend.add("اسمي أحمد محمود وأنا مهندس برمجيات", kind="user", project="work")
    assert res["action"] == "added" and res["item"]["kind"] == "user"
    assert fake.added[0][1][0]["user_id"] == "luna-work"
    fake.search_results = [{"text": "اسمي أحمد محمود وأنا مهندس برمجيات", "meta": {}}]
    rows = backend.search("أحمد مهندس", project="work")
    assert len(rows) == 1 and rows[0]["kind"] == "user" and rows[0]["project"] == "work"
    assert backend.search("أحمد مهندس", project="other") == []


def test_mem0_rejects_secrets_and_observe_gate(mmem):
    backend, fake = mmem
    assert backend.add("مفتاح api هو sk-abcdefgh1234")["action"] == "rejected"
    assert fake.added == []
    assert backend.observe("الجو حلو النهارده والسماء صافية") is None
    assert backend.observe("اسمي أحمد محمود")["item"]["kind"] == "user"


def test_mem0_forget_correction_stats_close(mmem):
    backend, fake = mmem
    res = backend.learn_from_correction("X غلط", "Y صح")
    assert res["item"]["kind"] == "procedural"
    fake.search_results = [{"text": res["item"]["text"], "meta": {}}]
    assert backend.forget("تصحيح من المستخدم") == 1
    assert fake.deleted  # حذف حقيقي مُمرَّر للعميل
    assert backend.search("تصحيح") == []
    assert backend.stats()["total"] == 0
    assert backend.consolidate()["total"] == 0
    backend.close()


def test_mem0_semantic_contract_needs_client_without_package(tmp_path, monkeypatch):
    monkeypatch.setattr(mm, "is_available", lambda: (False, "mem0ai غير مثبت (اختبار)."))
    with pytest.raises(mm.Mem0MemoryError, match="غير مثبت"):
        Mem0SemanticMemory(tmp_path)


# ---------------------------------------------------------------- حماية إضافية

def test_no_import_side_effects_or_network(monkeypatch):
    """الاستيراد وحده لا يقرأ متغيرات الشبكة ولا يبدأ أي اتصال."""
    monkeypatch.delenv("LOKY_MEMORY_BACKEND", raising=False)
    monkeypatch.delenv("LOKY_GRAPHITI_URI", raising=False)
    assert selected_backend() == ""
    assert gm.required_config_keys()[0] == "LOKY_GRAPHITI_URI"
    fake_module = types.ModuleType("graphiti_core_definitely_not_installed")
    sys.modules.pop("graphiti_core", None)
    sys.modules["graphiti_core"] = fake_module
    try:
        ok, _reason = gm.is_available()
        assert ok is True or ok is False  # لا استثناء — فحص آمن فقط
    finally:
        sys.modules.pop("graphiti_core", None)
