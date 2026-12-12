# -*- coding: utf-8 -*-
"""اختبارات الوحدة المركزية للأسرار — foundation.secrets (المرحلة الثانية)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules'))

from foundation.secrets import (  # noqa: E402
    TOKEN_PATTERNS,
    detect,
    looks_like_secret,
    scrub_text,
)


def test_detects_all_known_token_formats():
    samples = {
        'openai_or_compatible_key': 'sk-' + 'a' * 20,
        'groq_key': 'gsk_' + 'b' * 20,
        'google_api_key': 'AIza' + 'c' * 30,
        'aws_access_key': 'AKIA' + 'D' * 16,
        'github_token': 'ghp_' + 'e' * 36,
        'slack_token': 'xoxb-' + 'f' * 24,
    }
    for name, sample in samples.items():
        assert name in detect(f'token={sample}'), name


def test_scrub_redacts_seventeen_char_sk_token():
    assert scrub_text('sk-' + 'a' * 17) == '[redacted token]'


def test_scrub_preserves_scheme_word_for_bearer_and_basic():
    # سلوك safety_net المثبت: تخصيص Authorization يُنظَّف، ومخطط Bearer
    # كذلك (تنظيف مزدوج مقصود — الآمن على أي ترتيب معجمي).
    assert scrub_text('Authorization: Bearer abc123xyz45678901234') == \
        'Authorization: [redacted] [redacted]'
    assert scrub_text('Basic dXNlcjpwYXNzd29yZA==') == 'Basic [redacted]'


def test_scrub_canonical_markers_match_legacy_outputs():
    assert scrub_text('-----BEGIN RSA PRIVATE KEY-----xxxx-----END RSA PRIVATE KEY-----') \
        == '[redacted private key]'
    assert scrub_text('sk-' + 'a' * 24) == '[redacted token]'
    assert scrub_text('api_key = supersecretvalue123') == 'api_key = [redacted]'
    assert scrub_text('{"token": "abcdef123456"}') == '{"token": "[redacted]"}'
    assert scrub_text('https://u:p@example.com') == 'https://[redacted]@example.com'
    assert scrub_text('?apikey=v1234567890abcdef') == '?apikey=[redacted]'


def test_scrub_uniform_replacement_mode():
    out = scrub_text('sk-' + 'a' * 24 + ' password=hunter2hunter2',
                     replacement='[REDACTED]')
    assert out == '[REDACTED] password=[REDACTED]'


def test_scrub_max_chars_truncation():
    long_text = 'x' * 500 + ' sk-' + 'a' * 24
    out = scrub_text(long_text, max_chars=100)
    assert len(out) == 100
    assert out.endswith('[log entry truncated]')


def test_scrub_never_leaks_token_in_output():
    secrets = ['sk-' + 'a' * 24, 'gsk_' + 'b' * 24, 'AKIA' + 'C' * 16,
               'ghp_' + 'd' * 36, 'xoxb-' + 'e' * 24]
    for secret in secrets:
        assert secret not in scrub_text(f'leak {secret} leak')


def test_token_patterns_names_are_stable_contract():
    names = [name for name, _ in TOKEN_PATTERNS]
    assert names == ['private_key', 'openai_or_compatible_key', 'groq_key',
                     'google_api_key', 'aws_access_key', 'github_token',
                     'slack_token', 'bearer_token']


def test_looks_like_secret_rejects_memory_policy_samples():
    """سياسة الذاكرة: ذكر الكلمة يكفي للرفض — عربي وإنجليزي وتوكينات عارية."""
    for sample in ['my password is hunter2',
                   'كلمة المرور هي 123456',
                   'مفتاح api الخاص بي',
                   'رقم البطاقة 1234',
                   'token: gsk_abcdefghij',
                   'sk-abcdefghij',
                   'api_key=supersecretvalue']:
        assert looks_like_secret(sample), sample


def test_looks_like_secret_allows_normal_content():
    for sample in ['اسمي أبنوب وأنا مطور من القاهرة',
                   'عند اجتماع غدًا الساعة عشرة',
                   'forgot my umbrella yesterday']:
        assert not looks_like_secret(sample), sample
