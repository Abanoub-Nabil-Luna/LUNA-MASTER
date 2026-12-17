# -*- coding: utf-8 -*-
"""اختبارات تسمية الجلسات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_session_naming.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_session_naming", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_names_all_types(mod):
    assert mod.generate_session_name("log", 1) == "سجل-01"
    assert mod.generate_session_name("review", 12) == "مراجعة-12"
    assert mod.generate_session_name("experiment", 3) == "تجربة-03"
    assert mod.generate_session_name("misc", 99) == "متنوع-99"


def test_generated_padding_deterministic(mod):
    assert mod.generate_session_name("log", 7) == "سجل-07"
    assert mod.generate_session_name("log", 70) == "سجل-70"


def test_generated_validation(mod):
    for bad_type in ("secret", "LOG", "", 42):
        with pytest.raises(mod.SessionNamingError):
            mod.generate_session_name(bad_type, 1)
    for bad_counter in (0, 100, -1, True, "خمسة", 1.5):
        with pytest.raises(mod.SessionNamingError):
            mod.generate_session_name("log", bad_counter)


def test_manual_name_normalization(mod):
    assert mod.validate_manual_name("  جلسة   مراجعة  ") == "جلسة مراجعة"
    assert mod.validate_manual_name("ab") == "ab"


def test_manual_name_rejections(mod):
    for bad in ("", "   ", "أ", "x" * 41, "نص\u0000بمحرف"):
        with pytest.raises(mod.SessionNamingError):
            mod.validate_manual_name(bad)


def test_ensure_unique_free_name_passes(mod):
    assert mod.ensure_unique(["سجل-01"], "سجل-02") == "سجل-02"


def test_ensure_unique_appends_counter(mod):
    assert mod.ensure_unique(["سجل-01"], "سجل-01") == "سجل-01-2"
    assert mod.ensure_unique(["سجل-01", "سجل-01-2"], "سجل-01") == "سجل-01-3"


def test_ensure_unique_case_insensitive(mod):
    assert mod.ensure_unique(["Review"], "review") == "review-2"


def test_ensure_unique_validation(mod):
    with pytest.raises(mod.SessionNamingError):
        mod.ensure_unique(["سجل-01"], "")
    with pytest.raises(mod.SessionNamingError):
        mod.ensure_unique("ليست قائمة", "اسم")
