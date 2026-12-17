# -*- coding: utf-8 -*-
"""اختبارات خريطة أنواع الشبكة (veio_network_kind_map) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_network_kind_map.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_network_kind_map", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_map_size(mod):
    assert len(mod.KIND_LABELS) == 5


def test_wifi(mod):
    assert mod.label_for_kind("wifi") == "لاسلكي"


def test_ethernet(mod):
    assert mod.label_for_kind("ethernet") == "سلكي"


def test_loopback(mod):
    assert mod.label_for_kind("loopback") == "محلي"


def test_vpn(mod):
    assert mod.label_for_kind("vpn") == "شبكة خاصة"


def test_cellular(mod):
    assert mod.label_for_kind("cellular") == "خلوي"


def test_case_insensitive(mod):
    assert mod.label_for_kind("WIFI") == "لاسلكي"
    assert mod.label_for_kind("Vpn") == "شبكة خاصة"


def test_whitespace_trimmed(mod):
    assert mod.label_for_kind("  wifi  ") == "لاسلكي"


def test_unknown_falls_back(mod):
    assert mod.label_for_kind("satellite") == "غير معروف"
    assert mod.label_for_kind("satellite") == mod.FALLBACK_LABEL


def test_empty_falls_back(mod):
    assert mod.label_for_kind("") == "غير معروف"


def test_all_labels_arabic(mod):
    for label in mod.KIND_LABELS.values():
        assert label != ""


def test_reject_non_string(mod):
    with pytest.raises(mod.NetworkKindError):
        mod.label_for_kind(3)


def test_reject_none(mod):
    with pytest.raises(mod.NetworkKindError):
        mod.label_for_kind(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.NetworkKindError, ValueError)
