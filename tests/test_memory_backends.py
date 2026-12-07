# -*- coding: utf-8 -*-
"""اختبارات محركات الذاكرة: المصنع الافتراضي + محول mem0 المحلي الصارم."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_memory_mem0 as M  # noqa: E402
import loky_vector_memory as VM  # noqa: E402


def test_default_backend_is_vector_index(monkeypatch):
    monkeypatch.delenv('LOKY_MEMORY_BACKEND', raising=False)
    monkeypatch.setenv('LOKY_VECTOR_EMBED_MODEL_PATH', '/tmp/fake-model')
    backend = VM.build_memory_backend()
    assert isinstance(backend, VM.VectorMemoryIndex)


def test_default_backend_requires_model_path(monkeypatch):
    monkeypatch.delenv('LOKY_MEMORY_BACKEND', raising=False)
    monkeypatch.delenv('LOKY_VECTOR_EMBED_MODEL_PATH', raising=False)
    with pytest.raises(VM.VectorMemoryError):
        VM.build_memory_backend()


class _FakeMem0:
    calls = []

    @classmethod
    def from_config(cls, cfg):
        assert isinstance(cfg, dict) and 'llm' in cfg
        return cls()

    def add(self, text, user_id='default', metadata=None):
        _FakeMem0.calls.append((text, user_id, metadata))
        return {'id': 'x'}

    def search(self, query, user_id='default', limit=5):
        return [{'memory': f'حول {query}', 'score': 0.9}]


def test_mem0_backend_local_only(monkeypatch):
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', 'mem0')
    monkeypatch.setenv('LOKY_MEM0_LLM_BASE_URL', 'http://127.0.0.1:11434')
    fake = types.ModuleType('mem0')
    fake.Memory = _FakeMem0
    monkeypatch.setitem(sys.modules, 'mem0', fake)
    backend = VM.build_memory_backend()
    assert isinstance(backend, M.Mem0Memory)
    added = backend.add(['أنا أبانوب أسكن القاهرة'])
    assert added == 1
    results = backend.search('أين أسكن؟', k=3)
    assert results and 'القاهرة' in results[0]['text']


def test_mem0_refuses_without_local_config(monkeypatch):
    monkeypatch.delenv('LOKY_MEM0_CONFIG_PATH', raising=False)
    monkeypatch.delenv('LOKY_MEM0_LLM_BASE_URL', raising=False)
    fake = types.ModuleType('mem0')
    fake.Memory = _FakeMem0
    monkeypatch.setitem(sys.modules, 'mem0', fake)
    with pytest.raises(M.Mem0MemoryError):
        M.Mem0Memory().add(['test'])
