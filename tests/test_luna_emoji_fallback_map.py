# -*- coding: utf-8 -*-
"""اختبارات خريطة بديل الإيموجي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_emoji_fallback_map.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_emoji_fallback_map", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_known_fallbacks(mod):
    mapping = mod.EmojiFallbackMap()
    assert mapping.convert_char("\u2705") == "[OK]"
    assert mapping.convert_char("\u274c") == "[X]"
    assert mapping.convert_char("\u2b50") == "[*]"


def test_variant_selectors_handled(mod):
    mapping = mod.EmojiFallbackMap()
    assert mapping.transform("\u26a0\ufe0f تحذير") == "[!] تحذير"
    assert mapping.transform("\u2139\ufe0f معلومة") == "[i] معلومة"


def test_described_only_chars(mod):
    mapping = mod.EmojiFallbackMap()
    result = mapping.convert_char("\u2757")
    assert result == "[علامة تعجب حمراء]"
    assert result.startswith("[") and result.endswith("]")


def test_unknown_symbol_tracked_passthrough(mod):
    mapping = mod.EmojiFallbackMap()
    assert mapping.transform("نص \u2755 غريب") == "نص \u2755 غريب"
    assert "\u2755" in mapping.unknown_seen()
    assert mapping.stats()["unknown_unique"] == 1


def test_plain_text_untouched(mod):
    mapping = mod.EmojiFallbackMap()
    text = "مرحبًا بالعالم 123 abc"
    assert mapping.transform(text) == text
    assert mapping.unknown_seen() == []


def test_transform_mixed(mod):
    mapping = mod.EmojiFallbackMap()
    result = mapping.transform("\u2705 تم \U0001f680 \u274c فشل")
    assert result == "[OK] تم [إطلاق] [X] فشل"


def test_convert_char_single_char_only(mod):
    mapping = mod.EmojiFallbackMap()
    for bad in ("", "ab", 42, None):
        with pytest.raises(mod.EmojiFallbackError):
            mapping.convert_char(bad)


def test_transform_non_string_rejected(mod):
    with pytest.raises(mod.EmojiFallbackError):
        mod.EmojiFallbackMap().transform(123)


def test_stats_shape(mod):
    mapping = mod.EmojiFallbackMap()
    stats = mapping.stats()
    assert stats["known_fallbacks"] == len(mod.FALLBACKS)
    assert stats["described"] == len(mod.DESCRIPTIONS)
    assert stats["unknown_unique"] == 0


def test_unknown_dedup_preserves_order(mod):
    mapping = mod.EmojiFallbackMap()
    mapping.transform("\u2755 \u2755 \U0001f914 \u2755")
    assert mapping.unknown_seen() == ["\u2755", "\U0001f914"]
