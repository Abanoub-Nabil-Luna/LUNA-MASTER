# -*- coding: utf-8 -*-
"""اختبارات مفتاح الترتيب بعد أداة التعريف — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_leading_article_sort_key.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_leading_article_sort_key", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_article_dropped(mod):
    assert mod.article_sort_key("الخالدي") == "خالدي"


def test_plain_kept(mod):
    assert mod.article_sort_key("أحمد") == "أحمد"


def test_spaces_trimmed(mod):
    assert mod.article_sort_key("  سالم ") == "سالم"


def test_article_alone_kept(mod):
    assert mod.article_sort_key("ال") == "ال"


def test_single_removal_only(mod):
    assert mod.article_sort_key("الالوان") == "الوان"


def test_sort_ignores_article(mod):
    names = ["البدر", "أحمد", "الشمس"]
    ordered = sorted(names, key=mod.article_sort_key)
    assert ordered == ["أحمد", "البدر", "الشمس"]


def test_key_non_empty(mod):
    for name in ("الخالدي", "أحمد", "سالم"):
        assert mod.article_sort_key(name) != ""


def test_idempotent_on_plain(mod):
    assert mod.article_sort_key(mod.article_sort_key("سالم")) == "سالم"


def test_reject_non_str(mod):
    with pytest.raises(mod.ArticleSortKeyError):
        mod.article_sort_key(3)


def test_reject_none(mod):
    with pytest.raises(mod.ArticleSortKeyError):
        mod.article_sort_key(None)


def test_reject_empty(mod):
    with pytest.raises(mod.ArticleSortKeyError):
        mod.article_sort_key("")


def test_reject_spaces_only(mod):
    with pytest.raises(mod.ArticleSortKeyError):
        mod.article_sort_key("  ")


def test_error_is_value_error(mod):
    assert issubclass(mod.ArticleSortKeyError, ValueError)
