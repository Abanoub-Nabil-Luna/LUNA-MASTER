# -*- coding: utf-8 -*-
"""اختبارات فكّ مؤشرات JSON (luna_json_pointer_resolver) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_json_pointer_resolver.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_json_pointer_resolver", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def doc():
    return {"a": {"b": [10, 20]}, "x/y": 1, "a~b": 2}


def test_root_pointer(mod, doc):
    assert mod.resolve_pointer(doc, "") == doc


def test_nested_dict_pointer(mod, doc):
    assert mod.resolve_pointer(doc, "/a") == {"b": [10, 20]}


def test_list_index_pointer(mod, doc):
    assert mod.resolve_pointer(doc, "/a/b/1") == 20


def test_slash_in_key(mod, doc):
    assert mod.resolve_pointer(doc, "/x~1y") == 1


def test_tilde_in_key(mod, doc):
    assert mod.resolve_pointer(doc, "/a~0b") == 2


def test_parse_pointer_tokens(mod):
    assert mod.parse_pointer("") == []
    assert mod.parse_pointer("/a/b/1") == ["a", "b", "1"]
    assert mod.parse_pointer("/x~1y") == ["x/y"]


def test_escape_roundtrip(mod):
    assert mod.unescape_token(mod.escape_token("a~b/c")) == "a~b/c"


def test_exists_true_false(mod, doc):
    assert mod.pointer_exists(doc, "/a/b/0") is True
    assert mod.pointer_exists(doc, "/a/missing") is False


def test_reject_missing_key(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/a/missing")


def test_reject_out_of_range(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/a/b/5")


def test_reject_non_digit_index(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/a/b/x")


def test_reject_append_marker(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/a/b/-")


def test_reject_no_leading_slash(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "a/b")


def test_reject_bad_escape(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/a~2b")


def test_reject_trailing_tilde(mod):
    with pytest.raises(mod.PointerError):
        mod.unescape_token("abc~")


def test_reject_non_string_pointer(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, 5)


def test_reject_descend_scalar(mod, doc):
    with pytest.raises(mod.PointerError):
        mod.resolve_pointer(doc, "/x~1y/deeper")


def test_error_is_value_error(mod):
    assert issubclass(mod.PointerError, ValueError)

