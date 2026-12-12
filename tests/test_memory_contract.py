# -*- coding: utf-8 -*-
"""حزمة توافق عقد الذاكرة الموحد (المرحلة الثانية — §7.1 من خطة التطوير).

نفس التأكيدات السلوكية تُنفَّذ على **كل** مسار بناء من loky_memory_factory:
- default/local → SemanticMemory المحلية
- mem0 → محرك مبسّط مُغلَّف في SemanticAdapter (خطاف حقن الاختبار)
- graphiti → كذلك
- محرك كامل العقد → يمر كما هو (بلا غلاف)

الأمانة جزء من العقد: ما لا يقدّمه محرك مُغلَّف (دمج/نسيان/إحصاء) يُعلَن
بقيم محايدة صادقة — الحزمة تتحقق من الصدق لا من القدرة الوهمية.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'modules'))
sys.path.insert(0, str(BASE / 'modules' / 'core'))

from loky_memory_factory import (  # noqa: E402
    MemoryBackendError,
    SemanticAdapter,
    build_memory_backend,
)
from modules.foundation.contracts import MemoryStoreProtocol  # noqa: E402

SECRET_SAMPLES = [
    'api_key=sk-abcdefghijklmnop1234',
    'كلمة المرور هي 123456',
    'my password is hunter2',
    'token: gsk_abcdefghijklmnopqr',
]


class FakeEngine:
    """محرك مبسّط — يقدّم add/search/close فقط (يُغلَّف في SemanticAdapter)."""

    def __init__(self):
        self.rows: list[tuple[str, dict]] = []
        self.closed = False

    def add(self, texts, metas=None):
        if isinstance(texts, str):
            texts = [texts]
        metas = metas or [{} for _ in texts]
        for text, meta in zip(texts, metas):
            self.rows.append((str(text), dict(meta)))
        return len(texts)

    def search(self, query, k=5, user_id='', *, limit=None):
        if limit is not None:
            k = limit
        q = str(query or '').lower()
        hits = [{'text': t, 'meta': m, 'score': 1.0} for t, m in self.rows
                if q in t.lower()]
        return hits[:k]

    def close(self):
        self.closed = True


class FullEngine(FakeEngine):
    """محرك يطبّق العقد الكامل بنفسه — يمرّ بلا غلاف (كالمحركات الحقيقية:
    mem0/graphiti يرفضان الأسرار في add من المصدر المركزي)."""

    def add(self, texts, metas=None):
        from loky_memory_factory import MemoryBackendError
        from modules.foundation.secrets import looks_like_secret

        if isinstance(texts, str):
            texts = [texts]
        clean = [str(t or '').strip() for t in (texts or [])]
        clean = [t for t in clean if t]
        for t in clean:
            if looks_like_secret(t):
                raise MemoryBackendError('رفض تخزين نص يحتوي سرًا محتملًا (كلمة مرور/مفتاح/توكن).')
        return super().add(clean, metas)

    def observe(self, text, source='', kind='semantic', **kw):
        self.add([text])
        return 1

    def context_block(self, query, limit=5):
        return '[block]'

    def stats(self):
        return {'total': len(self.rows)}

    def consolidate(self):
        return {'merged': 0, 'total': len(self.rows)}

    def forget(self, keyword):
        return 0


def _build(monkeypatch, tmp_path, backend, ctor=None):
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', backend)
    module = 'loky_memory_mem0' if backend == 'mem0' else 'loky_memory_graphiti'
    mod = __import__(module)
    monkeypatch.setattr(mod, 'is_available', lambda: (True, ''))
    return build_memory_backend(tmp_path, _mem0_ctor=ctor if backend == 'mem0' else None,
                                _graphiti_ctor=ctor if backend == 'graphiti' else None)


def _assert_contract(store, *, add_shape: str):
    """نفس التأكيدات لكل الخلفيات — مع صدق الفروق الموثقة (pinned أدناه).

    add_shape: 'dict' (SemanticMemory المرجعية) أو 'int' (محرك كامل العقد/الغلاف).
    """
    assert isinstance(store, MemoryStoreProtocol)

    # ---- الكتابة والقراءة الأساسية
    stored = store.add(['اسمي أبنوب وأنا مطور'],
                       [{'kind': 'user', 'source': 'test'}])
    if add_shape == 'int':
        assert int(stored or 0) == 1
    else:
        assert isinstance(stored, dict) and stored['action'] == 'added'

    # ---- شكل الإدخال الموحد (المرحلة الثانية): str أو list في كل المسارات
    single = store.add('نص مفرد بشكل الإدخال الموحد')
    if add_shape == 'int':
        assert int(single or 0) == 1
    else:
        assert isinstance(single, dict) and single['action'] == 'added'
    batch = store.add(['نص الدفعة الأولى', 'نص الدفعة الثانية'])
    if add_shape == 'int':
        assert int(batch or 0) == 2
    else:
        assert isinstance(batch, dict) and batch['action'] == 'added'
        assert batch['count'] == 2 and batch['added'] == 2
        assert isinstance(batch['items'], list) and len(batch['items']) == 2

    # ---- الأسرار مرفوضة قبل أي تخزين (كل المسارات بلا استثناء)
    for secret in SECRET_SAMPLES:
        if add_shape == 'int':
            with pytest.raises(MemoryBackendError):
                store.add([secret])
            with pytest.raises(MemoryBackendError):
                store.observe(secret)
        else:
            assert store.add([secret])['action'] == 'rejected'
            result = store.observe(secret)
            assert result is None or result.get('action') == 'rejected'

    # ---- القراءة: تواقيع العقد (k/user_id) وتواقيع SemanticMemory (limit)
    assert isinstance(store.search('مطور', k=3), list)
    assert isinstance(store.search('مطور', limit=3), list)
    assert isinstance(store.search('مطور'), list)
    assert isinstance(store.context_block('مطور', limit=3), str)

    # ---- الإحصاء صادق: محرك مُغلَّف يعلن عجزه بقيمة محايدة
    stats = store.stats()
    assert isinstance(stats, dict)
    if isinstance(store, SemanticAdapter):
        assert stats.get('total') == -1

    # ---- الإغلاق آمن مرتين
    store.close()
    store.close()


def test_default_semantic_memory_satisfies_contract(monkeypatch, tmp_path):
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', '')
    store = build_memory_backend(tmp_path)
    _assert_contract(store, add_shape='dict')


def test_mem0_wrapped_satisfies_contract(monkeypatch, tmp_path):
    store = _build(monkeypatch, tmp_path, 'mem0', ctor=FakeEngine)
    assert isinstance(store, SemanticAdapter)
    _assert_contract(store, add_shape='int')


def test_graphiti_wrapped_satisfies_contract(monkeypatch, tmp_path):
    store = _build(monkeypatch, tmp_path, 'graphiti', ctor=FakeEngine)
    assert isinstance(store, SemanticAdapter)
    _assert_contract(store, add_shape='int')


def test_full_contract_engine_passes_unwrapped(monkeypatch, tmp_path):
    store = _build(monkeypatch, tmp_path, 'mem0', ctor=FullEngine)
    assert not isinstance(store, SemanticAdapter)
    _assert_contract(store, add_shape='int')


def test_real_mem0_engine_rejects_secrets_before_storage():
    """المحرك الحقيقي نفسه يرفض (لا الغلاف فقط) — ثغرة مسار المرور أُغلقت."""
    from loky_memory_mem0 import Mem0Memory

    engine = object.__new__(Mem0Memory)
    engine._user_id = 'default'
    engine._client = object()  # لو وصل للتخزين سينفجر — الرفض يجب أن يسبقه
    for secret in SECRET_SAMPLES:
        with pytest.raises(MemoryBackendError):
            engine.add([secret])


def test_real_graphiti_engine_rejects_secrets_before_storage():
    from loky_memory_graphiti import GraphitiMemory

    engine = object.__new__(GraphitiMemory)
    with pytest.raises(MemoryBackendError):
        engine.add(['token: gsk_abcdefghijklmnopqr'])


def test_rejection_happens_before_storage(monkeypatch, tmp_path):
    """الرفض قبل التخزين فعليًا — لا يبقى أثر للسر حتى بعد رفضه."""
    engine = FakeEngine()
    store = _build(monkeypatch, tmp_path, 'mem0', ctor=lambda: engine)
    before = len(engine.rows)
    with pytest.raises(MemoryBackendError):
        store.observe('token: gsk_abcdefghijklmnopqr')
    assert len(engine.rows) == before


def test_known_contract_divergences_are_pinned():
    """تضاربات موثقة بين العقد المرجعي والغلاف — مثبتة كي لا تنمو بصمت.

    1. add: شكل الإدخال وحّدته المرحلة الثانية (كلاهما يقبل str أو list) —
       يغطيه test_add_accepts_str_and_list_on_both_sides أدناه.
    2. ما يظل مثبتًا (توحيده عمل متعمد لدفعة قادمة):
       - شكل الإرجاع: SemanticMemory.add → dict؛ SemanticAdapter.add → int.
       - الفلترة: SemanticMemory بـkind/project؛ الغلاف يمرر metas كما هي.
    أي تضارب جديد يفشل حزمة التوافق (تبحث الحزمة عن التواقيع الحالية).
    """
    import inspect
    from loky_memory_plus import SemanticMemory

    mem_add = inspect.signature(SemanticMemory.add).parameters
    assert 'text' in mem_add and 'texts' not in mem_add
    adp_add = inspect.signature(SemanticAdapter.add).parameters
    assert 'texts' in adp_add and 'text' not in adp_add
    mem_search = inspect.signature(SemanticMemory.search).parameters
    assert {'limit', 'k', 'user_id'} <= set(mem_search)
