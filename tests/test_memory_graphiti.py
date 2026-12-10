# -*- coding: utf-8 -*-
"""اختبارات طبقة الذاكرة الزمنية graphiti: اختيار صريح + تهيئة صارمة + واجهة موحدة (fakes فقط — لا شبكة)."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_memory_graphiti as G  # noqa: E402
import loky_vector_memory as VM  # noqa: E402


class _FakeGraphiti:
    """بديل graphiti محلي: نفس التوقيعات المستخدمة في GraphitiMemory بلا شبكة."""

    instances = []

    def __init__(self, uri, user, password):
        self.uri, self.user, self.password = uri, user, password
        self.episodes = []
        self.built = False
        _FakeGraphiti.instances.append(self)

    async def build_indices_and_constraints(self):
        self.built = True

    async def add_episode(self, **kwargs):
        self.episodes.append(kwargs)

    async def search(self, **kwargs):
        assert 'query' in kwargs
        return [types.SimpleNamespace(fact='المستخدم يسكن في القاهرة', valid_at='2026-12-08')]


@pytest.fixture
def fake_pkg(monkeypatch):
    monkeypatch.setenv('LOKY_GRAPHITI_URI', 'bolt://127.0.0.1:7687')
    monkeypatch.setenv('LOKY_GRAPHITI_USER', 'neo4j')
    monkeypatch.setenv('LOKY_GRAPHITI_PASSWORD', 'secret')
    _FakeGraphiti.instances = []
    fake = types.ModuleType('graphiti_core')
    fake.Graphiti = _FakeGraphiti
    nodes = types.ModuleType('graphiti_core.nodes')
    nodes.EpisodeType = types.SimpleNamespace(text='text')
    fake.nodes = nodes
    monkeypatch.setitem(sys.modules, 'graphiti_core', fake)
    monkeypatch.setitem(sys.modules, 'graphiti_core.nodes', nodes)


def test_factory_default_stays_local(monkeypatch):
    monkeypatch.delenv('LOKY_MEMORY_BACKEND', raising=False)
    monkeypatch.setenv('LOKY_VECTOR_EMBED_MODEL_PATH', '/tmp/fake-model')
    backend = VM.build_memory_backend()
    assert isinstance(backend, VM.VectorMemoryIndex)


def test_factory_routes_graphiti_only_on_explicit_opt_in(monkeypatch, fake_pkg):
    monkeypatch.delenv('LOKY_MEMORY_BACKEND', raising=False)
    monkeypatch.setenv('LOKY_VECTOR_EMBED_MODEL_PATH', '/tmp/fake-model')
    assert not isinstance(VM.build_memory_backend(), G.GraphitiMemory)
    monkeypatch.setenv('LOKY_MEMORY_BACKEND', 'graphiti')
    assert isinstance(VM.build_memory_backend(), G.GraphitiMemory)


def test_refuses_without_explicit_config(monkeypatch, fake_pkg):
    monkeypatch.delenv('LOKY_GRAPHITI_URI', raising=False)
    monkeypatch.delenv('LOKY_GRAPHITI_USER', raising=False)
    monkeypatch.delenv('LOKY_GRAPHITI_PASSWORD', raising=False)
    mem = G.GraphitiMemory()
    with pytest.raises(G.GraphitiMemoryError):
        mem.add(['hello'])


def test_add_and_search_roundtrip_with_fake_graphiti(fake_pkg):
    monkeypatch_backend = 'graphiti'
    import os
    os.environ['LOKY_MEMORY_BACKEND'] = monkeypatch_backend
    try:
        mem = VM.build_memory_backend()
    finally:
        os.environ.pop('LOKY_MEMORY_BACKEND', None)
    assert mem.add(['المستخدم يسكن في القاهرة']) == 1
    assert len(_FakeGraphiti.instances) == 1 and _FakeGraphiti.instances[0].built
    assert _FakeGraphiti.instances[0].episodes[0]['episode_body'].startswith('المستخدم')
    results = mem.search('أين يسكن المستخدم؟', k=3)
    assert results and 'القاهرة' in results[0]['text']
    assert results[0]['meta']['group_id'] == 'default'
    mem.close()


def test_empty_inputs_are_noops(fake_pkg):
    mem = G.GraphitiMemory()
    assert mem.add([]) == 0
    assert mem.search('   ') == []
    mem.close()


def test_is_available_reports_missing_package(monkeypatch):
    monkeypatch.delitem(sys.modules, 'graphiti_core', raising=False)
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == 'graphiti_core':
            raise ImportError('no graphiti')
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', fake_import)
    ok, reason = G.is_available()
    assert ok is False and 'requirements-optional' in reason
