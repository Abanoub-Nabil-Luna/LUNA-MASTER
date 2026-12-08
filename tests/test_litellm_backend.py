# -*- coding: utf-8 -*-
"""اختبارات بوابة litellm الاختيارية: تفويض صريح + آخر احتياط + قاطع دائرة (fakes فقط — لا شبكة)."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import loky_litellm_backend as B  # noqa: E402
import loky_providers as P  # noqa: E402


def _litellm_spec_only():
    return [P.ProviderSpec('litellm', 'litellm', '', 'ollama/qwen2.5:7b', '')]


def _fake_ok(model, messages, temperature=0.7, max_tokens=2048, timeout=60.0):
    _fake_ok.calls.append({'model': model, 'messages': messages,
                           'temperature': temperature, 'max_tokens': max_tokens, 'timeout': timeout})
    return 'تمام'


_fake_ok.calls = []


def test_no_litellm_spec_without_explicit_opt_in(monkeypatch):
    monkeypatch.delenv('LOKY_PROVIDER_BACKEND', raising=False)
    names = [s.name for s in P.default_specs()]
    assert 'litellm' not in names


def test_litellm_spec_appended_last_on_opt_in(monkeypatch):
    monkeypatch.setenv('LOKY_PROVIDER_BACKEND', 'litellm')
    monkeypatch.setenv('LOKY_LITELLM_MODEL', 'groq/llama-3.3-70b')
    specs = P.default_specs()
    assert specs[-1].name == 'litellm' and specs[-1].kind == 'litellm'
    assert specs[-1].model == 'groq/llama-3.3-70b'
    # الأساسي D-06/1 (gemini) يبقى أولًا دون تغيير
    assert specs[0].name == 'gemini'


def test_litellm_spec_available_without_key():
    router = P.ProviderRouter(specs=_litellm_spec_only(), env={})
    assert router.available(_litellm_spec_only()[0])


def test_call_routes_to_injected_backend():
    router = P.ProviderRouter(specs=_litellm_spec_only(), env={}, litellm_completion=_fake_ok)
    _fake_ok.calls = []
    out = router._call(_litellm_spec_only()[0], [{'role': 'user', 'content': 'سلام'}], 0.5, 128, 30.0)
    assert out == 'تمام'
    assert _fake_ok.calls[0]['model'] == 'ollama/qwen2.5:7b'
    assert _fake_ok.calls[0]['max_tokens'] == 128


def test_failure_raises_provider_error():
    def boom(model, messages, **kwargs):
        raise B.LiteLLMBackendError('فشل استدعاء litellm: ConnectionError')

    router = P.ProviderRouter(specs=_litellm_spec_only(), env={}, litellm_completion=boom)
    with pytest.raises(P.ProviderError):
        router.chat([{'role': 'user', 'content': 'سلام'}])


def test_circuit_breaker_after_failure():
    def boom(model, messages, **kwargs):
        raise B.LiteLLMBackendError('فشل استدعاء litellm: RateLimitError')

    router = P.ProviderRouter(specs=_litellm_spec_only(), env={}, litellm_completion=boom)
    with pytest.raises(P.ProviderError):
        router.chat([{'role': 'user', 'content': 'سلام'}])
    assert router.stats['litellm']['fail'] == 1
    assert router._down_until.get('litellm', 0) > router.clock()


def test_backend_completion_extracts_content(monkeypatch):
    fake = types.ModuleType('litellm')
    fake.telemetry = True
    captured = {}

    def fake_completion(**kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(
            choices=[types.SimpleNamespace(message=types.SimpleNamespace(content='  رد المحلي  '))])

    fake.completion = fake_completion
    monkeypatch.setitem(sys.modules, 'litellm', fake)
    monkeypatch.setenv('LOKY_PROVIDER_BACKEND', 'litellm')
    out = B.completion('ollama/qwen2.5:7b', [{'role': 'user', 'content': 'سلام'}], max_tokens=99)
    assert out == 'رد المحلي'
    assert captured['model'] == 'ollama/qwen2.5:7b' and captured['max_tokens'] == 99
    assert captured.get('num_retries') == 0
    # التليمتري مُعطَّل قبل الاستدعاء
    assert fake.telemetry is False


def test_backend_normalizes_errors(monkeypatch):
    fake = types.ModuleType('litellm')
    fake.telemetry = True

    def fake_completion(**kwargs):
        raise ValueError('secret-key-in-error')

    fake.completion = fake_completion
    monkeypatch.setitem(sys.modules, 'litellm', fake)
    with pytest.raises(B.LiteLLMBackendError) as exc:
        B.completion('x', [])
    # الخطأ يطبع باسم النوع فقط — لا محتوى الاستثناء الأصلي
    assert 'secret-key-in-error' not in str(exc.value)
    assert 'ValueError' in str(exc.value)


def test_backend_refuses_when_not_installed(monkeypatch):
    monkeypatch.delitem(sys.modules, 'litellm', raising=False)
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == 'litellm':
            raise ImportError('no litellm')
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', fake_import)
    ok, reason = B.is_available()
    assert ok is False and 'requirements-optional' in reason
