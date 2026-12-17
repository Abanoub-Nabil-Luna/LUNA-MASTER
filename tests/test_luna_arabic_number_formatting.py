# -*- coding: utf-8 -*-
"""اختبارات تنسيق الأرقام العربية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_arabic_number_formatting.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_arabic_number_formatting", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_group_thousands(mod):
    assert mod.group_thousands(0) == "0"
    assert mod.group_thousands(999) == "999"
    assert mod.group_thousands(1000) == "1,000"
    assert mod.group_thousands(1234567) == "1,234,567"
    assert mod.group_thousands(-9876543) == "-9,876,543"


def test_group_thousands_rejects(mod):
    for bad in (1.5, "ألف", True, None):
        with pytest.raises(mod.FormatError):
            mod.group_thousands(bad)


def test_format_percent(mod):
    assert mod.format_percent(0) == "0.0%"
    assert mod.format_percent(0.5) == "50.0%"
    assert mod.format_percent(1) == "100.0%"
    assert mod.format_percent(0.1234, decimals=2) == "12.34%"
    assert mod.format_percent(0.9999, decimals=0) == "100%"


def test_format_percent_rejects(mod):
    for bad in (-0.1, 1.1, "نصف", True):
        with pytest.raises(mod.FormatError):
            mod.format_percent(bad)
    with pytest.raises(mod.FormatError):
        mod.format_percent(0.5, decimals=5)


def test_format_duration(mod):
    assert mod.format_duration(0) == "0 ثانية"
    assert mod.format_duration(45) == "45 ثانية"
    assert mod.format_duration(90) == "1 دقيقة و30 ثانية"
    assert mod.format_duration(3661) == "1 ساعة و1 دقيقة و1 ثانية"
    assert mod.format_duration(7200) == "2 ساعة"


def test_format_duration_rejects(mod):
    for bad in (-1, "دقيقتان", True, None):
        with pytest.raises(mod.FormatError):
            mod.format_duration(bad)


def test_format_bytes(mod):
    assert mod.format_bytes(0) == "0 B"
    assert mod.format_bytes(1023) == "1023 B"
    assert mod.format_bytes(1024) == "1.0 KiB"
    assert mod.format_bytes(1536) == "1.5 KiB"
    assert mod.format_bytes(1048576) == "1.0 MiB"
    assert mod.format_bytes(1024 ** 4) == "1.0 TiB"


def test_format_bytes_rejects(mod):
    for bad in (-5, "حجم", True, 1.5):
        with pytest.raises(mod.FormatError):
            mod.format_bytes(bad)


def test_large_bytes_cap_at_tib(mod):
    huge = mod.format_bytes(1024 ** 5 * 3)
    assert huge.endswith("TiB") and "3072.0" in huge
