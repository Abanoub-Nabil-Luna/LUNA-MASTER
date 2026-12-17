# -*- coding: utf-8 -*-
"""اختبارات قواعد تسمية الملفات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_file_naming_convention.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_file_naming_convention", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_forbidden_chars_replaced(mod):
    result = mod.FileNamingConvention.sanitize('تقرير: نسخة*')
    assert ":" not in result and "*" not in result
    assert "_" in result


def test_slash_replaced(mod):
    result = mod.FileNamingConvention.sanitize("أ/ب")
    assert "/" not in result


def test_reserved_windows_names_prefixed(mod):
    for reserved in ("CON", "nul.txt", "Com1", "lpt9.doc"):
        result = mod.FileNamingConvention.sanitize(reserved)
        assert result.startswith("_")


def test_normal_names_untouched(mod):
    assert mod.FileNamingConvention.sanitize("تقرير-2026.md") == "تقرير-2026.md"


def test_trailing_dots_and_spaces_stripped(mod):
    assert mod.FileNamingConvention.sanitize("ملف. ") == "ملف"
    assert mod.FileNamingConvention.sanitize("  ملف.txt  ") == "ملف.txt"


def test_control_chars_rejected(mod):
    with pytest.raises(mod.NamingError):
        mod.FileNamingConvention.sanitize("ملف\u0007اسم")


def test_empty_after_sanitize_rejected(mod):
    for bad in ("", "   ", "...", "*?", 42, None):
        with pytest.raises(mod.NamingError):
            mod.FileNamingConvention.sanitize(bad)


def test_collision_suffixes(mod):
    existing = ["تقرير.md", "تقرير-2.md"]
    result = mod.FileNamingConvention.resolve_collision("تقرير.md", existing)
    assert result == "تقرير-3.md"


def test_collision_free_passes(mod):
    result = mod.FileNamingConvention.resolve_collision("جديد.txt", ["قديم.txt"])
    assert result == "جديد.txt"


def test_collision_without_extension(mod):
    result = mod.FileNamingConvention.resolve_collision("سجل", ["سجل", "سجل-2"])
    assert result == "سجل-3"


def test_split_extension(mod):
    assert mod.FileNamingConvention.split_extension("أرشيف.tar.gz") == {"stem": "أرشيف.tar", "ext": "gz"}
    assert mod.FileNamingConvention.split_extension("بلا_امتداد") == {"stem": "بلا_امتداد", "ext": ""}


def test_max_length_enforced(mod):
    name = "س" * 300 + ".txt"
    result = mod.FileNamingConvention.sanitize(name)
    assert len(result) <= mod.MAX_NAME_LEN
    assert result.endswith(".txt")


def test_constants(mod):
    assert mod.MAX_NAME_LEN == 255
    assert "|" in mod.FORBIDDEN_CHARS and "?" in mod.FORBIDDEN_CHARS


def test_existing_not_collection_rejected(mod):
    with pytest.raises(mod.NamingError):
        mod.FileNamingConvention.resolve_collision("اسم", "ليست مجموعة")
