# -*- coding: utf-8 -*-
"""اختبارات LOKY-052/116 — الترجمة offline (بلا argostranslate ولا شبكة)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
INTEGRATION = REPO / "modules" / "integration"
for p in (str(REPO), str(INTEGRATION)):
    if p not in sys.path:
        sys.path.insert(0, p)

import loky_translation as lt  # noqa: E402


class FakeArgos:
    @staticmethod
    def translate(text, source, target):
        assert source == "en" and target == "ar"
        return "[معرَّب] " + text


def test_feature_identity():
    assert "LOKY-052" in (lt.__doc__ or "")
    assert "LOKY-116" in (lt.__doc__ or "")


def test_normalize_lang_code():
    assert lt.normalize_lang_code("ar-EG") == "ar"
    assert lt.normalize_lang_code(" EN ") == "en"
    assert lt.normalize_lang_code("") is None


def test_parse_direction_variants():
    assert lt.parse_direction("en→ar") == {"source": "en", "target": "ar"}
    assert lt.parse_direction("en | ar-EG") == {"source": "en", "target": "ar"}
    assert lt.parse_direction("en->ar") == {"source": "en", "target": "ar"}
    assert lt.parse_direction("en ar") is None
    assert lt.parse_direction("") is None


def test_translate_without_dep_is_honest():
    out = lt.translate_text("hello", "en", "ar", translator=lambda: None)
    assert out["status"] == "unavailable_needs_setup"
    assert any("argospm" in s for s in out["setup"])


def test_translate_with_injected_translator():
    out = lt.translate_text("hello world", "en", "ar", translator=FakeArgos)
    assert out["status"] == "ok" and out["engine"] == "argos"
    assert out["text"] == "[معرَّب] hello world"


def test_translate_same_direction_is_identity():
    out = lt.translate_text("نص", "ar", "ar-EG", translator=None)
    assert out["status"] == "ok" and out["engine"] == "identity"


def test_translate_invalid_direction():
    out = lt.translate_text("x", "", "", translator=FakeArgos)
    assert out["status"] == "error_invalid_direction"


def test_glossary_longest_first_and_counts():
    g = {"machine learning": "تعلّم آلة", "learning": "تعلّم"}
    out = lt.apply_glossary("machine learning and learning", g)
    assert out["text"] == "تعلّم آلة and تعلّم"
    assert len(out["applied"]) == 2


def test_translate_lines_preserves_structure():
    text = "hello\n\nworld"
    out = lt.translate_lines(text, "en", "ar", translator=FakeArgos)
    assert out["status"] == "ok"
    assert out["lines"][1] == ""  # السطر الفارغ اتمرّر زي ما هو
    assert out["lines"][0].startswith("[معرَّب]")
