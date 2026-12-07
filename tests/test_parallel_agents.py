# -*- coding: utf-8 -*-
"""اختبارات التشغيل المتوازي: قراءة فقط، ترتيب النتائج، ومرفض الكتابة."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_parallel_agents as P  # noqa: E402


class _FakeTool:
    def __init__(self, name, fn, risk='read', permission='', always_confirm=False):
        self.name = name
        self.fn = fn
        self.risk = risk
        self.permission = permission
        self.always_confirm = always_confirm


def _tools():
    return {
        'now': _FakeTool('now', lambda a: 'الاثنين'),
        'search': _FakeTool('search', lambda a: f'نتائج {a.get("query", "")}'),
        'writer': _FakeTool('writer', lambda a: 'wrote', risk='write'),
        'confirming': _FakeTool('confirming', lambda a: 'ok', always_confirm=True),
    }


def test_disabled_by_default(monkeypatch):
    monkeypatch.delenv('LOKY_PARALLEL_AGENTS', raising=False)
    with pytest.raises(P.ParallelAgentsError):
        P.run_read_tools_parallel(_tools(), [{'tool': 'now', 'args': {}}])


def test_parallel_read_only_order_preserved(monkeypatch):
    monkeypatch.setenv('LOKY_PARALLEL_AGENTS', '1')
    results = P.run_read_tools_parallel(
        _tools(),
        [{'tool': 'search', 'args': {'query': 'أ'}},
         {'tool': 'now', 'args': {}},
         {'tool': 'search', 'args': {'query': 'ب'}}],
        max_workers=3,
    )
    assert [r['tool'] for r in results] == ['search', 'now', 'search']
    assert all(r['ok'] for r in results)
    assert results[0]['result'] == 'نتائج أ' and results[2]['result'] == 'نتائج ب'


def test_write_tools_refused(monkeypatch):
    monkeypatch.setenv('LOKY_PARALLEL_AGENTS', '1')
    with pytest.raises(P.ParallelAgentsError):
        P.run_read_tools_parallel(_tools(), [{'tool': 'writer', 'args': {}}])
    with pytest.raises(P.ParallelAgentsError):
        P.run_read_tools_parallel(_tools(), [{'tool': 'confirming', 'args': {}}])


def test_unknown_tool_and_limit(monkeypatch):
    monkeypatch.setenv('LOKY_PARALLEL_AGENTS', '1')
    with pytest.raises(P.ParallelAgentsError):
        P.run_read_tools_parallel(_tools(), [{'tool': 'ghost', 'args': {}}])
    with pytest.raises(P.ParallelAgentsError):
        P.run_read_tools_parallel(_tools(), [{'tool': 'now', 'args': {}}] * 13)
