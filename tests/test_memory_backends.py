# -*- coding: utf-8 -*-
"""اختبارات مصنع الذاكرة الموحد (بدون حزم خارجية — محركات مزيّفة بالكامل).

تستهدف النسخة الدنيا من المحركات على main (add/search/close + is_available)
وتتحقق من: الاختيار الافتراضي، الرفع خطأ عند غير جاهز/غير معروف، غلاف
SemanticAdapter (تفويض + أسرار مرفوضة + no-ops صادقة)، وحقن الـctor للاختبار.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / 'modules' / 'core'
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_memory_factory import (  # noqa: E402
    MemoryBackendError,
    SemanticAdapter,
    build_memory_backend,
    memory_backend_status,
    selected_backend,
)


class FakeEngine:
    """محرك دنيا بنمط main: add/search/close فقط + سجل نداءات للتحقق."""

    def __init__(self):
        self.added: list[tuple[list[str], list[dict] | None]] = []
        self.searches: list[tuple[str, int, str]] = []
        self.closed = False

    def add(self, texts, metas=None):
        self.added.append((list(texts), metas))
        return len(texts)

    def search(self, query, k=5, user_id=''):
        self.searches.append((query, int(k), str(user_id or '')))
        return [{
            'text': f'معلومة بخصوص {query}',
            'meta': {'kind': 'semantic', 'source': 'fake'},
            'distance': None,
        }]

    def close(self):
        self.closed = True


@pytest.fixture()
def clean_env(monkeypatch):
    monkeypatch.delenv('LOKY_MEMORY_BACKEND', raising=False)
    yield monkeypatch


# ---------------------------------------------------------------- الافتراضي
def test_default_returns_semantic_memory(clean_env, tmp_path):
    backend = build_memory_backend(tmp_path)
    from loky_memory_plus import SemanticMemory
    assert isinstance(backend, SemanticMemory)


def test_default_explicit_same(clean_env, tmp_path):
    clean_env.setenv('LOKY_MEMORY_BACKEND', 'default')
    backend = build_memory_backend(tmp_path)
    from loky_memory_plus import SemanticMemory
    assert isinstance(backend, SemanticMemory)


def test_unknown_choice_fails_closed(clean_env, tmp_path):
    clean_env.setenv('LOKY_MEMORY_BACKEND', 'redis_x')
    with pytest.raises(ValueError, match='غير معروف'):
        build_memory_backend(tmp_path)


def test_selected_backend_normalizes(clean_env):
    clean_env.setenv('LOKY_MEMORY_BACKEND', '  MEM0  ')
    assert selected_backend() == 'mem0'
    clean_env.delenv('LOKY_MEMORY_BACKEND')
    assert selected_backend() == ''


# ---------------------------------------------------------------- غير جاهز
def test_mem0_unavailable_raises_backend_error(clean_env, tmp_path, monkeypatch):
    clean_env.setenv('LOKY_MEMORY_BACKEND', 'mem0')
    import loky_memory_mem0 as mm
    monkeypatch.setattr(mm, 'is_available', lambda: (False, 'غير مثبت'))
    with pytest.raises(MemoryBackendError, match='mem0'):
        build_memory_backend(tmp_path)


def test_graphiti_unavailable_raises_backend_error(clean_env, tmp_path, monkeypatch):
    clean_env.setenv('LOKY_MEMORY_BACKEND', 'graphiti')
    import loky_memory_graphiti as gm
    monkeypatch.setattr(gm, 'is_available', lambda: (False, 'غير مثبت'))
    with pytest.raises(MemoryBackendError, match='graphiti'):
        build_memory_backend(tmp_path)


# ---------------------------------------------------------------- التغليف
def _build_with(monkeypatch, tmp_path, backend, ctor):
    module = 'loky_memory_mem0' if backend == 'mem0' else 'loky_memory_graphiti'
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', backend)
    mod = __import__(module)
    monkeypatch.setattr(mod, 'is_available', lambda: (True, ''))
    return build_memory_backend(tmp_path, _mem0_ctor=ctor if backend == 'mem0' else None,
                                _graphiti_ctor=ctor if backend == 'graphiti' else None)


def test_mem0_wrapped_in_adapter(clean_env, tmp_path, monkeypatch):
    backend = _build_with(monkeypatch, tmp_path, 'mem0', FakeEngine)
    assert isinstance(backend, SemanticAdapter)


def test_graphiti_wrapped_in_adapter(clean_env, tmp_path, monkeypatch):
    backend = _build_with(monkeypatch, tmp_path, 'graphiti', FakeEngine)
    assert isinstance(backend, SemanticAdapter)


def test_full_contract_engine_passes_through(clean_env, tmp_path, monkeypatch):
    """محرك يطبق العقد الكامل (نمط graphiti المحلي) يمر كما هو بلا غلاف."""
    class FullEngine(FakeEngine):
        def observe(self, text, source='', kind='semantic', **kw):
            return self.add([text])

        def context_block(self, query, limit=5):
            return 'block'

        def stats(self):
            return {'total': 0}

        def consolidate(self):
            return {'merged': 0, 'total': 0}

        def forget(self, keyword):
            return 0

    backend = _build_with(monkeypatch, tmp_path, 'graphiti', FullEngine)
    assert not isinstance(backend, SemanticAdapter)
    assert isinstance(backend, FullEngine)


# ---------------------------------------------------------------- SemanticAdapter
def test_adapter_add_and_observe_delegate(clean_env, tmp_path, monkeypatch):
    engine = FakeEngine()
    adapter = _build_with(monkeypatch, tmp_path, 'mem0', lambda: engine)
    assert adapter.add(['الأمر كذا'], [{'kind': 'semantic'}]) == 1
    assert adapter.observe('ملاحظة', source='chat') == 1
    assert engine.added[1][1][0]['kind'] == 'semantic'


def test_adapter_rejects_secrets_before_storage(clean_env, tmp_path, monkeypatch):
    engine = FakeEngine()
    adapter = _build_with(monkeypatch, tmp_path, 'graphiti', lambda: engine)
    with pytest.raises(MemoryBackendError, match='سر'):
        adapter.add(['كلمة المرور هي 123456'])
    with pytest.raises(MemoryBackendError, match='سر'):
        adapter.observe('api_key=sk-abcdefghij')
    assert engine.added == []  # لا تخزين إطلاقًا


def test_adapter_search_and_context_block(clean_env, tmp_path, monkeypatch):
    engine = FakeEngine()
    adapter = _build_with(monkeypatch, tmp_path, 'mem0', lambda: engine)
    hits = adapter.search('المشروع', k=3)
    assert len(hits) == 1 and hits[0]['text'].startswith('معلومة')
    assert engine.searches[0][1] == 3
    block = adapter.context_block('المشروع', limit=3)
    assert block.startswith('[') and '(semantic)' in block
    # استعلام فارغ → بلا نداء ولا سياق
    assert adapter.search('') == []
    assert adapter.context_block('') == ''


def test_adapter_learn_from_correction(clean_env, tmp_path, monkeypatch):
    engine = FakeEngine()
    adapter = _build_with(monkeypatch, tmp_path, 'graphiti', lambda: engine)
    assert adapter.learn_from_correction('غلط', 'الصح كذا') == 1
    assert engine.added[0][1][0]['kind'] == 'procedural'
    # تصحيح فارغ → لا شيء
    assert adapter.learn_from_correction('غلط', '') == 0


def test_adapter_honest_noops_and_close(clean_env, tmp_path, monkeypatch):
    engine = FakeEngine()
    adapter = _build_with(monkeypatch, tmp_path, 'mem0', lambda: engine)
    assert adapter.consolidate() == {'merged': 0, 'total': -1}
    assert adapter.forget('كذا') == 0
    assert adapter.stats()['total'] == -1
    adapter.close()
    assert engine.closed is True


# ---------------------------------------------------------------- الحالة
def test_status_default(clean_env):
    status = memory_backend_status()
    assert status['selected'] == 'default'
    assert status['backend'] == 'SemanticMemory'
    assert status['available'] is True


def test_status_mem0_unavailable(clean_env, monkeypatch):
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', 'mem0')
    import loky_memory_mem0 as mm
    monkeypatch.setattr(mm, 'is_available', lambda: (False, 'غير مثبت'))
    status = memory_backend_status()
    assert status['available'] is False and (status['reason'] or '').strip() != ''


def test_status_unknown_choice(clean_env, monkeypatch):
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', 'nope')
    status = memory_backend_status()
    assert status['available'] is False and 'غير معروفة' in (status['reason'] or '')
