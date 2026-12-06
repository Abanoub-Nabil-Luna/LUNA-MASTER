# -*- coding: utf-8 -*-
"""المحركات الاختيارية الجديدة: ddgs وKokoro وWhisperX.

الضمانات: اختيار صريح عبر متغيرات البيئة، لا تنزيل أوزان تلقائي، ولا fallback خفي.
"""
import sys

import pytest

import lok_web
import loky_speech
from loky_speech import synthesize_kokoro, _transcribe_whisperx


def test_ddgs_provider_registered_and_aliased():
    assert 'ddgs' in lok_web.PROVIDERS
    assert lok_web.SOURCE_ALIASES.get('ddgs') == 'ddgs'


def test_ddgs_provider_fails_soft_without_package(monkeypatch):
    monkeypatch.setitem(sys.modules, 'ddgs', None)  # يجعل from ddgs import يرفع ImportError
    assert lok_web._p_ddgs('اختبار', 5) == []


def test_kokoro_requires_local_model_path(monkeypatch):
    monkeypatch.delenv('LOKY_KOKORO_MODEL_PATH', raising=False)
    with pytest.raises(RuntimeError, match='LOKY_KOKORO_MODEL_PATH'):
        synthesize_kokoro('مرحبا', 'out.wav')


def test_whisperx_requires_local_model_path(monkeypatch):
    monkeypatch.delenv('LOKY_WHISPERX_MODEL_PATH', raising=False)
    with pytest.raises(RuntimeError, match='LOKY_WHISPERX_MODEL_PATH'):
        _transcribe_whisperx([], language='ar')


def test_kokoro_rejects_missing_model_dir(monkeypatch, tmp_path):
    monkeypatch.setenv('LOKY_KOKORO_MODEL_PATH', str(tmp_path / 'not-there'))
    with pytest.raises(RuntimeError, match='غير موجود'):
        synthesize_kokoro('مرحبا', 'out.wav')
