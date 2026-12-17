# -*- coding: utf-8 -*-
"""اختبارات veio_update_size_label — عقد تسمية الحجم محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_update_size_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_update_size_label", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_zero(mod):
    assert mod.format_update_size(0) == "0 B"


def test_bytes(mod):
    assert mod.format_update_size(512) == "512 B"
    assert mod.format_update_size(1023) == "1023 B"


def test_kb_exact(mod):
    assert mod.format_update_size(1024) == "1 KB"


def test_kb_fraction(mod):
    assert mod.format_update_size(1536) == "1.5 KB"


def test_kb_strip_trailing(mod):
    assert mod.format_update_size(10240) == "10 KB"


def test_mb_exact(mod):
    assert mod.format_update_size(1048576) == "1 MB"


def test_mb_fraction(mod):
    assert mod.format_update_size(5767168) == "5.5 MB"


def test_mb_upper_boundary_rounding(mod):
    assert mod.format_update_size(1073741823) == "1024 MB"


def test_gb_exact(mod):
    assert mod.format_update_size(1073741824) == "1 GB"


def test_gb_two_decimals(mod):
    assert mod.format_update_size(2500000000) == "2.33 GB"


def test_gb_strip_trailing(mod):
    assert mod.format_update_size(1610612736) == "1.5 GB"


def test_bool_rejected(mod):
    with pytest.raises(mod.UpdateSizeLabelError) as ei:
        mod.format_update_size(True)
    assert "عددًا صحيحًا" in str(ei.value)


def test_negative_rejected(mod):
    with pytest.raises(mod.UpdateSizeLabelError) as ei:
        mod.format_update_size(-1)
    assert "سالبة" in str(ei.value)


def test_non_int_rejected(mod):
    for bad in ("abc", 3.5, None, [1024]):
        with pytest.raises(mod.UpdateSizeLabelError):
            mod.format_update_size(bad)
