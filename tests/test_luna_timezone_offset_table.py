# -*- coding: utf-8 -*-
"""اختبارات جدول الإزاحات الزمنية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_timezone_offset_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_timezone_offset_table", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parse_positive(mod):
    assert mod.TimezoneOffsetTable.parse("+02:00") == 120
    assert mod.TimezoneOffsetTable.parse("02:30") == 150
    assert mod.TimezoneOffsetTable.parse("+14:00") == 840


def test_parse_negative(mod):
    assert mod.TimezoneOffsetTable.parse("-05:30") == -330
    assert mod.TimezoneOffsetTable.parse("-12:00") == -720


def test_zero_variants(mod):
    assert mod.TimezoneOffsetTable.parse("+00:00") == 0
    assert mod.TimezoneOffsetTable.parse("-00:00") == 0


def test_parse_validation(mod):
    for bad in ("", "+2:00", "0200", "+02:0", "+2b:00", "+24:00", "+02:60",
                "+0200:00", 120, None, "++02:00"):
        with pytest.raises(mod.TimezoneError):
            mod.TimezoneOffsetTable.parse(bad)


def test_format_roundtrip(mod):
    for text in ("+02:00", "-05:30", "+00:00", "-11:45", "+23:59"):
        parsed = mod.TimezoneOffsetTable.parse(text)
        assert mod.TimezoneOffsetTable.format(parsed) == text


def test_format_negative_zero_is_positive(mod):
    assert mod.TimezoneOffsetTable.format(0) == "+00:00"


def test_format_validation(mod):
    for bad in (1440, -1440, True, "دقيقتان", 90.5):
        with pytest.raises(mod.TimezoneError):
            mod.TimezoneOffsetTable.format(bad)


def test_difference(mod):
    # القاهرة +02:00 ونيويورك -05:00 ⇒ فرق 7 ساعات
    assert mod.TimezoneOffsetTable.difference("+02:00", "-05:00") == 420
    assert mod.TimezoneOffsetTable.difference("-05:00", "+02:00") == -420


def test_convert_clock(mod):
    # 12:00 بالقاهرة (+02:00) في نيويورك (-05:00) ⇒ 05:00
    result = mod.TimezoneOffsetTable.convert_clock(12 * 60, "+02:00", "-05:00")
    assert result == 5 * 60


def test_convert_clock_wraps_day(mod):
    # 23:00 في +02:00 إلى -05:00 ⇒ 16:00 نفس اليوم؛ والمعكوس يلتف
    result = mod.TimezoneOffsetTable.convert_clock(23 * 60, "-05:00", "+02:00")
    assert result == (23 * 60 + 420) % 1440  # 06:00 اليوم التالي بلف


def test_convert_clock_validation(mod):
    for bad in (-1, 1440, True, "ظهيرة"):
        with pytest.raises(mod.TimezoneError):
            mod.TimezoneOffsetTable.convert_clock(bad, "+00:00", "+00:00")


def test_max_constant(mod):
    assert mod.MAX_OFFSET_MINUTES == 1439
