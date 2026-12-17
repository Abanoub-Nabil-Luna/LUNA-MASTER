# -*- coding: utf-8 -*-
"""اختبارات تقدير التوكنات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_token_counter_estimate.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_token_counter_estimate", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_empty_text_zero_tokens(mod):
    estimate = mod.estimate_tokens("")
    assert estimate.tokens == 0 and estimate.exceeded is False


def test_arabic_uses_arabic_rate(mod):
    estimate = mod.estimate_tokens("سلام" * 10)  # 40 محرفًا عربيًا
    assert estimate.arabic_chars == 40
    assert estimate.tokens == 16  # floor(40 / 2.5)


def test_latin_uses_latin_rate(mod):
    estimate = mod.estimate_tokens("a" * 40)
    assert estimate.latin_chars == 40
    assert estimate.tokens == 10


def test_digits_count_latin(mod):
    estimate = mod.estimate_tokens("7" * 20)
    assert estimate.latin_chars == 20 and estimate.tokens == 5


def test_punctuation_falls_to_other(mod):
    estimate = mod.estimate_tokens("!!!" * 9)  # 27 محرفًا غير مصنف
    assert estimate.other_chars == 27
    assert estimate.tokens == 9  # floor(27 / 3)


def test_mixed_text_segments_separately(mod):
    estimate = mod.estimate_tokens("مرحبا" + "x" * 8)  # 5 عربي + 8 لاتيني
    assert estimate.arabic_chars == 5 and estimate.latin_chars == 8
    assert estimate.tokens == 4  # floor(2.0) + floor(2.0)


def test_limit_and_exceeded(mod):
    estimate = mod.estimate_tokens("a" * 100, limit=20)
    assert estimate.tokens == 25 and estimate.exceeded is True
    assert estimate.suggest_clip_ratio == 0.8
    under = mod.estimate_tokens("a" * 40, limit=20)
    assert under.exceeded is False and under.suggest_clip_ratio == 0.0


def test_check_limit(mod):
    estimate = mod.estimate_tokens("a" * 100)
    report = mod.check_limit(estimate, 10)
    assert report["exceeded"] is True and report["clip_ratio"] == 0.4
    ok_report = mod.check_limit(estimate, 100)
    assert ok_report["exceeded"] is False and ok_report["clip_ratio"] == 1.0
    with pytest.raises(ValueError):
        mod.check_limit("ليس تقديرًا", 10)
    with pytest.raises(ValueError):
        mod.check_limit(estimate, 0)


def test_validation(mod):
    for bad in (42, None, [1]):
        with pytest.raises(ValueError):
            mod.estimate_tokens(bad)
    for bad_limit in (-1, "عشرون", True, 2.5):
        with pytest.raises(ValueError):
            mod.estimate_tokens("نص", limit=bad_limit)


def test_dict_shape(mod):
    payload = mod.estimate_tokens("نص", limit=100).to_dict()
    assert set(payload) == {"tokens", "arabic_chars", "latin_chars", "other_chars",
                            "limit", "exceeded", "suggest_clip_ratio"}


def test_deterministic(mod):
    text = "نص مختلط hello"
    assert mod.estimate_tokens(text).tokens == mod.estimate_tokens(text).tokens
