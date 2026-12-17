# -*- coding: utf-8 -*-
"""اختبارات بصمات النصوص (luna_text_checksum_verifier) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_text_checksum_verifier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_checksum_verifier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_empty_text_is_fnv_basis(mod):
    assert mod.checksum("") == "cbf29ce484222325"


def test_checksum_deterministic(mod):
    first = mod.checksum("لونا — مساعدك الشخصي")
    second = mod.checksum("لونا — مساعدك الشخصي")
    assert first == second


def test_checksum_length_and_case(mod):
    digest = mod.checksum("anything")
    assert len(digest) == 16
    assert digest == digest.lower()


def test_different_texts_differ(mod):
    assert mod.checksum("نص أ") != mod.checksum("نص ب")


def test_similar_texts_differ(mod):
    assert mod.checksum("abc") != mod.checksum("abd")


def test_simple_sum_known_value(mod):
    assert mod.simple_sum("abc") == str((97 + 98 + 99) % 65536)


def test_simple_sum_empty(mod):
    assert mod.simple_sum("") == "0"


def test_simple_sum_wraps(mod):
    total = ord("ا") * 2
    assert mod.simple_sum("اا") == str(total % 65536)


def test_verify_accepts_case_insensitive(mod):
    digest = mod.checksum("تقرير")
    assert mod.verify("تقرير", digest.upper()) is True


def test_verify_rejects_mismatch(mod):
    assert mod.verify("تقرير", "0" * 16) is False


def test_verify_rejects_non_string_expected(mod):
    assert mod.verify("تقرير", 123) is False


def test_verify_or_raise_passes(mod):
    digest = mod.checksum("سلام")
    assert mod.verify_or_raise("سلام", digest) is None


def test_verify_or_raise_message(mod):
    with pytest.raises(mod.ChecksumError) as excinfo:
        mod.verify_or_raise("سلام", "deadbeef")
    assert "لا تطابق" in str(excinfo.value)


def test_reject_non_string_text(mod):
    with pytest.raises(mod.ChecksumError):
        mod.checksum(None)
    with pytest.raises(mod.ChecksumError):
        mod.simple_sum(b"bytes")


def test_error_is_value_error(mod):
    assert issubclass(mod.ChecksumError, ValueError)

