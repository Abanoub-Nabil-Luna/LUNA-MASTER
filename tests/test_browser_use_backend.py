# -*- coding: utf-8 -*-
"""اختبارات وكيل المتصفح browser-use — بأجسام مزيّفة (fakes) بلا شبكة."""
import sys
import types

from modules.core.loky_browser_use import run_browser_task


class _FakeHistory:
    def __init__(self, text):
        self._text = text

    def final_result(self):
        return self._text


class _FakeAgent:
    calls = []

    def __init__(self, task=None, llm=None):
        _FakeAgent.calls.append(task)

    def run(self, max_steps=10):
        return _FakeHistory('نتيجة بعد ' + str(max_steps) + ' خطوات')


def _install_fake(monkeypatch):
    fake = types.ModuleType('browser_use')
    fake.Agent = _FakeAgent
    monkeypatch.setitem(sys.modules, 'browser_use', fake)


def test_empty_task_rejected_without_any_run(monkeypatch):
    _install_fake(monkeypatch)
    _FakeAgent.calls = []
    out = run_browser_task('   ')
    assert out['ok'] is False
    assert out['error']
    assert _FakeAgent.calls == []


def test_missing_library_reported_honestly(monkeypatch):
    monkeypatch.setitem(sys.modules, 'browser_use', None)
    # بيئة الاختبار لا تحتوي browser-use: يجب إعلان الغياب لا ادعاء تنفيذ.
    out = run_browser_task('افتح مثال')
    assert out['ok'] is False
    assert 'browser-use' in out['error']


def test_success_with_fake_agent(monkeypatch):
    _install_fake(monkeypatch)
    _FakeAgent.calls = []
    out = run_browser_task('ابحث عن أخبار', llm=object(), max_steps=5)
    assert out['ok'] is True
    assert '5 خطوات' in out['result']
    assert out['steps'] == 5
    assert _FakeAgent.calls == ['ابحث عن أخبار']


def test_max_steps_clamped_to_cap(monkeypatch):
    _install_fake(monkeypatch)
    out = run_browser_task('مهمة', llm=object(), max_steps=999)
    assert out['ok'] is True
    assert out['steps'] == 30


def test_agent_failure_reported_not_hidden(monkeypatch):
    class _Boom:
        def __init__(self, **kwargs):
            raise RuntimeError('فشل التهيئة')

    fake = types.ModuleType('browser_use')
    fake.Agent = _Boom
    monkeypatch.setitem(sys.modules, 'browser_use', fake)
    out = run_browser_task('مهمة', llm=object())
    assert out['ok'] is False
    assert 'فشل التهيئة' in out['error']
