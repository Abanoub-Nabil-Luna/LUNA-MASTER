# -*- coding: utf-8 -*-
"""اختبارات فهرس لوحة الأوامر — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_command_palette_index.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_command_palette_index", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def index(mod):
    idx = mod.CommandPaletteIndex()
    idx.register("فتح ملف", "open_file")
    idx.register("فتح مجلد", "open_folder")
    idx.register("حفظ الكل", "save_all")
    idx.register("تصدير PDF", "export_pdf")
    return idx


def test_prefix_matches(index):
    results = index.search("فتح")
    assert [item["name"] for item in results] == ["فتح مجلد", "فتح ملف"]


def test_prefix_case_insensitive(index):
    index.register("Open Settings", "open_settings")
    results = index.search("open s")
    assert any(item["name"] == "Open Settings" for item in results)


def test_fuzzy_one_edit(index):
    results = index.search("فتح ملفي")  # حرف زائد
    assert any(item["name"] == "فتح ملف" for item in results)


def test_prefix_before_fuzzy(index):
    index.register("فتح ملف قديم", "open_old")
    results = index.search("فتح ملف")
    names = [item["name"] for item in results]
    assert names.index("فتح ملف قديم") < names.index("فتح ملف")


def test_fuzzy_zero_prefix_only(index):
    assert [item["name"] for item in index.search("فتح م", fuzzy=0)] == []
    assert len(index.search("فتح ملف", fuzzy=0)) == 1


def test_context_filter(index):
    index.register("فتح ملف", "editor_open", context="editor")
    results = index.search("فتح ملف", context="editor")
    assert len(results) == 1
    assert results[0]["action"] == "editor_open"


def test_duplicate_rejected(index, mod):
    with pytest.raises(mod.PaletteError) as exc:
        index.register("فتح ملف", "again")
    assert "مكرر" in str(exc.value)
    # نفس الاسم بسياق آخر مسموح
    index.register("فتح ملف", "editor_open", context="editor")
    assert index.count() == 5


def test_register_validation(index, mod):
    for bad_name in ("", "أ", 42, None, " " * 81):
        with pytest.raises(mod.PaletteError):
            index.register(bad_name, "action")
    for bad_action in ("", "   ", None, 7):
        with pytest.raises(mod.PaletteError):
            index.register("اسم سليم", bad_action)
    with pytest.raises(mod.PaletteError):
        index.register("اسم سليم", "action", context="")


def test_search_validation(index, mod):
    for bad_query in ("", "   ", 42, None):
        with pytest.raises(mod.PaletteError):
            index.search(bad_query)
    for bad_fuzzy in (-1, 3, True, 1.5):
        with pytest.raises(mod.PaletteError):
            index.search("فتح", bad_fuzzy)


def test_distance_early_exit(mod):
    assert mod.edit_distance_limited("abc", "abc", 0) is True
    assert mod.edit_distance_limited("abc", "abd", 1) is True
    assert mod.edit_distance_limited("abc", "xyz", 1) is False
    assert mod.edit_distance_limited("kitten", "sitting", 3) is True
    assert mod.edit_distance_limited("kitten", "sitting", 2) is False
    assert mod.edit_distance_limited("أحمد", "أحمدة", 1) is True


def test_empty_index_search_raises(index, mod):
    empty = mod.CommandPaletteIndex()
    with pytest.raises(mod.PaletteError):
        empty.search("أي شيء")
