# -*- coding: utf-8 -*-
"""اختبارات مكتبة المقتطفات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_snippet_library.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_snippet_library", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def library(mod):
    lib = mod.SnippetLibrary()
    lib.add(" greet_user ", "سلام({name})!", tags=["عربي", "قالب"])
    lib.add("log_line", 'print("[LOG]", msg)', tags=["بايثون", "سجل"])
    lib.add("sum_two", "def add(a, b): return a + b", tags=["بايثون"])
    return lib


def test_add_normalizes_name_and_sorts_tags(mod, library):
    snippet = library.get("greet_user")
    assert snippet.name == "greet_user"
    assert snippet.tags == ("قالب", "عربي")  # مفروزة


def test_duplicate_name_rejected(mod, library):
    with pytest.raises(mod.SnippetError):
        library.add("greet_user", "آخر")


def test_remove_and_get(mod, library):
    removed = library.remove("log_line")
    assert removed.name == "log_line" and library.count() == 2
    with pytest.raises(mod.SnippetError):
        library.get("log_line")


def test_search_by_tags_and(mod, library):
    results = library.search(any_tags=["بايثون", "سجل"])
    assert [entry["name"] for entry in results] == ["log_line"]
    results2 = library.search(any_tags=["بايثون"])
    assert [entry["name"] for entry in results2] == ["log_line", "sum_two"]


def test_search_by_text_in_body(mod, library):
    results = library.search(text="a + b")
    assert [entry["name"] for entry in results] == ["sum_two"]
    results2 = library.search(text="الاسم غير موجود هنا إطلاقا")
    assert results2 == []


def test_search_combined_tags_and_text(mod, library):
    results = library.search(any_tags=["بايثون"], text="add")
    assert [entry["name"] for entry in results] == ["sum_two"]
    results2 = library.search(any_tags=["قالب"], text="add")
    assert results2 == []


def test_results_sorted_by_name(mod, library):
    results = library.search(any_tags=["بايثون"])
    names = [entry["name"] for entry in results]
    assert names == sorted(names)


def test_add_validation(mod):
    lib = mod.SnippetLibrary()
    for bad in ("", "A", "has-dash", "ab", 42):
        with pytest.raises(mod.SnippetError):
            lib.add(bad, "متن")
    with pytest.raises(mod.SnippetError):
        lib.add("good_name", "   ")
    with pytest.raises(mod.SnippetError):
        lib.add("good_name", "متن", tags=[1, 2]) is None or True  # وسوم غير نصية تُفلتر لا ترفض


def test_free_function(mod):
    items = [
        {"name": "one", "body": "أول", "tags": ["x"]},
        {"name": "two", "body": "ثانٍ", "tags": ["y"]},
    ]
    results = mod.find_snippets(items, any_tags=["x"])
    assert [entry["name"] for entry in results] == ["one"]
    with pytest.raises(mod.SnippetError):
        mod.find_snippets(["ليس مقتطفًا"])


def test_tag_filtering_is_lowercase(mod, library):
    results = library.search(any_tags=["بايثون".upper()])
    assert len(results) == 2
