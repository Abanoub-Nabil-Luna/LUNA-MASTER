# -*- coding: utf-8 -*-
"""قلب مزود التعرف (P4-2b) — قرار المالك D-06/1: Gemini أساسي + Whisper محلي بديل.

هذه الاختبارات تغطي خطوة تحويل الكلام إلى نص في مسار المحادثة الصوتية الطبيعية المستمرة (LOKY-023).

ما يُختبر هنا بلا شبكة:
- حاوية WAV حقيقية تُبنى وتُفك بالـwave القياسي (ليست بيانات مزيفة).
- خريطة القرار كاملة: auto (بمفتاح/بدون) · gemini الصريح (نجاح/فشل/بلا مفتاح) · local الصريح.
- شكل الطلب الفعلي لـ Gemini (نقطة الشبكة الوحيدة): transport مُبرمَج — موثق هنا
  كأول Mock معلن، لأن نداء السحابة الحقيقي يحتاج مفتاحًا وصوتًا حقيقيين (فجوة جهازية موثقة).
"""
from __future__ import annotations

import base64
import io
import math
import sys
import wave
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import loky_speech
from loky_speech import transcribe, transcribe_gemini, _wav_bytes


def _tone(seconds: float = 0.2) -> list[float]:
    """نغمة 220Hz حقيقية الشكل — تكفي لبناء حاوية صوت صالحة."""
    n = int(loky_speech.SAMPLE_RATE * seconds)
    return [0.3 * math.sin(2 * math.pi * 220 * i / loky_speech.SAMPLE_RATE) for i in range(n)]


# ------------------------------------------------------------------ حاوية WAV حقيقية

def test_wav_bytes_is_a_real_container():
    raw = _wav_bytes(_tone(0.2))
    with wave.open(io.BytesIO(raw), 'rb') as w:
        assert w.getnchannels() == 1
        assert w.getsampwidth() == 2
        assert w.getframerate() == loky_speech.SAMPLE_RATE
        assert w.getnframes() >= int(loky_speech.SAMPLE_RATE * 0.1)
    assert len(raw) > 44  # ترويسة WAV + بيانات فعلية


# ------------------------------------------------------------------ خريطة القرار: auto

def test_auto_without_key_goes_local(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'auto')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: '')
    monkeypatch.setattr(loky_speech, '_transcribe_local',
                        lambda s, language='ar': 'نص محلي حقيقي')
    assert transcribe(_tone()) == 'نص محلي حقيقي'


def test_auto_with_key_prefers_gemini_and_skips_local(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'auto')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key')
    monkeypatch.setattr(loky_speech, 'transcribe_gemini',
                        lambda s, language='ar': 'نص من جيميناي')

    def _no_local(samples, language='ar'):
        raise AssertionError('المسار المحلي لا يُستدعى حين نجح Gemini في auto')

    monkeypatch.setattr(loky_speech, '_transcribe_local', _no_local)
    assert transcribe(_tone()) == loky_speech.fix_transcript('نص من جيميناي')


def test_auto_falls_back_to_local_when_gemini_fails(monkeypatch):
    """جوهر D-06/1: فشل السحابة لا يوقف الميكروفون — Whisper المحلي يتولى فورًا."""
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'auto')
    order = []
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key')

    def _boom(samples, language='ar'):
        order.append('gemini')
        raise RuntimeError('انقطاع شبكة')

    monkeypatch.setattr(loky_speech, 'transcribe_gemini', _boom)
    monkeypatch.setattr(loky_speech, '_transcribe_local',
                        lambda s, language='ar': order.append('local') or 'بديل محلي')
    assert transcribe(_tone()) == 'بديل محلي'
    assert order == ['gemini', 'local']  # جيميناي أولًا ثم المحلي — بالترتيب


# ------------------------------------------------------------------ الوضع الصريح: gemini

def test_gemini_explicit_without_key_raises(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'gemini')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: '')
    with pytest.raises(RuntimeError, match='GEMINI_API_KEY'):
        transcribe(_tone())


def test_gemini_explicit_failure_propagates_no_silent_fallback(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'gemini')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key')
    monkeypatch.setattr(loky_speech, 'transcribe_gemini',
                        lambda s, language='ar': (_ for _ in ()).throw(RuntimeError('فشل صريح')))

    def _no_local(samples, language='ar'):
        raise AssertionError('الوضع الصريح gemini لا يرجع مخفيًا للمحلي')

    monkeypatch.setattr(loky_speech, '_transcribe_local', _no_local)
    with pytest.raises(RuntimeError, match='فشل صريح'):
        transcribe(_tone())


def test_gemini_empty_transcript_raises(monkeypatch):
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key')
    monkeypatch.setattr(loky_speech, '_http_post_json',
                        lambda url, headers, payload, timeout=30.0: {'candidates': []})
    with pytest.raises(RuntimeError, match='فارغ'):
        transcribe_gemini(_tone(0.1), 'ar')


def test_gemini_missing_key_raises(monkeypatch):
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: '')
    with pytest.raises(RuntimeError, match='GEMINI_API_KEY'):
        transcribe_gemini(_tone(0.1), 'ar')


# ------------------------------------------------------------------ الوضع الصريح: local

def test_local_explicit_never_calls_gemini(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'local')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key')  # المفتاح موجود ومع ذلك

    def _no_gemini(samples, language='ar'):
        raise AssertionError('local الصريح لا يمس السحابة إطلاقًا')

    monkeypatch.setattr(loky_speech, 'transcribe_gemini', _no_gemini)
    monkeypatch.setattr(loky_speech, '_transcribe_local',
                        lambda s, language='ar': 'محلي صرف')
    assert transcribe(_tone()) == 'محلي صرف'


def test_unknown_provider_value_treated_as_auto(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'قيمة-غير-معروفة')
    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: '')
    monkeypatch.setattr(loky_speech, '_transcribe_local',
                        lambda s, language='ar': 'سلوك auto الاحتياطي')
    assert transcribe(_tone()) == 'سلوك auto الاحتياطي'


# ------------------------------------------------------------------ شكل طلب Gemini الفعلي

def test_transcribe_gemini_request_shape_header_and_key_never_in_url(monkeypatch):
    captured = {}

    def fake_transport(url, headers, payload, timeout=30.0):
        captured.update(url=url, headers=headers, payload=payload)
        return {'candidates': [{'content': {'parts': [{'text': 'اتفضل يا لونا'}]}}]}

    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'test-key-123')
    out = transcribe_gemini(_tone(0.1), 'ar', transport=fake_transport)
    assert out == 'اتفضل يا لونا'
    assert ':generateContent' in captured['url']
    assert captured['headers'].get('x-goog-api-key') == 'test-key-123'
    assert 'test-key-123' not in captured['url']  # المفتاح في الهيدر مش الرابط
    parts = captured['payload']['contents'][0]['parts']
    inline = next(p['inline_data'] for p in parts if 'inline_data' in p)
    assert inline['mime_type'] == 'audio/wav'
    with wave.open(io.BytesIO(base64.b64decode(inline['data'])), 'rb') as w:
        assert w.getnframes() >= int(loky_speech.SAMPLE_RATE * 0.05)  # صوت حقيقي داخل الطلب
    assert any('انسخ' in p.get('text', '') for p in parts if 'text' in p)


def test_gemini_model_and_base_url_from_env(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_GEMINI_MODEL', 'gemini-test-model')
    monkeypatch.setenv('LOKY_GEMINI_BASE_URL', 'https://example.invalid/v1beta/')
    captured = {}

    def fake_transport(url, headers, payload, timeout=30.0):
        captured['url'] = url
        return {'candidates': [{'content': {'parts': [{'text': 'x'}]}}]}

    monkeypatch.setattr(loky_speech, 'gemini_key', lambda: 'k')
    transcribe_gemini(_tone(0.05), 'ar', transport=fake_transport)
    assert captured['url'] == 'https://example.invalid/v1beta/models/gemini-test-model:generateContent'


def test_qwencleo_explicit_provider_uses_local_adapter(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'qwencleo')
    calls = []

    class FakeQwenCleo:
        def transcribe(self, samples, *, sample_rate, language):
            calls.append((sample_rate, language))
            return 'عايز افتح البرنامج'

    monkeypatch.setattr(loky_speech, '_get_qwencleo_asr', lambda: FakeQwenCleo())
    monkeypatch.setattr(
        loky_speech,
        '_transcribe_local',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('QwenCleo must not silently fall back')),
    )
    assert transcribe(_tone(), 'ar') == 'عايز افتح البرنامج'
    assert calls == [(loky_speech.SAMPLE_RATE, 'Arabic')]


def test_qwencleo_explicit_failure_is_not_hidden_by_whisper(monkeypatch):
    monkeypatch.setenv('LOKY_ASR_PROVIDER', 'qwencleo')

    class BrokenQwenCleo:
        def transcribe(self, *args, **kwargs):
            raise RuntimeError('local checkpoint error')

    monkeypatch.setattr(loky_speech, '_get_qwencleo_asr', lambda: BrokenQwenCleo())
    monkeypatch.setattr(
        loky_speech,
        '_transcribe_local',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('no hidden fallback')),
    )
    with pytest.raises(RuntimeError, match='local checkpoint error'):
        transcribe(_tone(), 'ar')
