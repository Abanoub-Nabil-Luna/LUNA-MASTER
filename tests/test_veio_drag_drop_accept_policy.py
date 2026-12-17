# -*- coding: utf-8 -*-
"""اختبارات سياسة السحب والإفلات (veio_drag_drop_accept_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_drag_drop_accept_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_drag_drop_accept_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _file(name, size):
    return {"name": name, "size_bytes": size}


def test_single_image_accepted(mod):
    decision = mod.decide_drop([_file("photo.PNG", 1000)])
    assert decision == {"accept": True, "reasons": [], "total_bytes": 1000}


def test_extension_case_insensitive(mod):
    assert mod.decide_drop([_file("a.JpG", 10)])["accept"] is True


def test_too_many_files_rejected(mod):
    files = [_file("a.png", 1) for _ in range(11)]
    decision = mod.decide_drop(files, 10)
    assert decision["accept"] is False
    assert decision["reasons"] == ["count"]


def test_bad_extension_rejected(mod):
    decision = mod.decide_drop([_file("virus.exe", 10)])
    assert decision["reasons"] == ["extension"]


def test_missing_extension_rejected(mod):
    decision = mod.decide_drop([_file("README", 10)])
    assert decision["reasons"] == ["extension"]


def test_hidden_file_no_extension_rejected(mod):
    decision = mod.decide_drop([_file(".gitignore", 10)])
    assert decision["reasons"] == ["extension"]


def test_oversize_each_rejected(mod):
    decision = mod.decide_drop([_file("big.png", 60_000_000)])
    assert decision["reasons"] == ["each_size"]


def test_total_overflow_rejected(mod):
    files = [_file("a.png", 120_000_000), _file("b.png", 120_000_000)]
    decision = mod.decide_drop(files)
    assert decision["reasons"] == ["total_size"]


def test_reason_order_fixed(mod):
    files = [_file("a.exe", 999_999_999) for _ in range(12)]
    decision = mod.decide_drop(files)
    assert decision["reasons"] == ["count", "extension", "each_size", "total_size"]


def test_first_reject_reason(mod):
    files = [_file("a.exe", 10)]
    assert mod.first_reject_reason(files) == "extension"
    assert mod.first_reject_reason([_file("a.png", 1)]) == ""


def test_custom_extension_whitelist(mod):
    decision = mod.decide_drop([_file("notes.txt", 5)], allowed_extensions=frozenset([".txt"]))
    assert decision["accept"] is True


def test_empty_batch_accepted(mod):
    decision = mod.decide_drop([])
    assert decision == {"accept": True, "reasons": [], "total_bytes": 0}


def test_reject_missing_keys(mod):
    with pytest.raises(mod.DropPolicyError):
        mod.decide_drop([{"name": "a.png"}])


def test_reject_negative_size(mod):
    with pytest.raises(mod.DropPolicyError):
        mod.decide_drop([_file("a.png", -1)])


def test_reject_bool_size(mod):
    with pytest.raises(mod.DropPolicyError):
        mod.decide_drop([_file("a.png", True)])


def test_reject_non_list(mod):
    with pytest.raises(mod.DropPolicyError):
        mod.decide_drop("a.png")


def test_error_is_value_error(mod):
    assert issubclass(mod.DropPolicyError, ValueError)
