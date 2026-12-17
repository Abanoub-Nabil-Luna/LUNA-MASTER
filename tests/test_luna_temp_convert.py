"""اختبارات luna_temp_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_temp_convert import (
        comfort_label,
        convert,
        convert_rounded,
        from_celsius,
        is_below_freezing,
        is_boiling,
        to_celsius,
)


def test_to_celsius():
        assert to_celsius(212, "f") == 100.0
        assert to_celsius(32, "f") == 0.0
        assert to_celsius(273.15, "k") == 0.0
        assert to_celsius(25, "c") == 25


def test_to_celsius_negative_kelvin():
        try:
                to_celsius(-1, "k")
                assert False, "expected ValueError"
        except ValueError:
            pass


def test_from_celsius():
        assert from_celsius(100, "f") == 212.0
        assert from_celsius(0, "k") == 273.15


def test_from_celsius_below_zero():
        try:
                from_celsius(-300, "k")
                assert False, "expected ValueError"
        except ValueError:
            pass


def test_convert_roundtrip():
        assert convert(100, "f", "c") == 100.0
        assert convert(0, "c", "f") == 32.0


def test_convert_rounded():
        assert convert_rounded(100, "c", "f") == 212.0
        assert convert_rounded(37, "c", "f") == 98.6


def test_freezing_boiling():
        assert is_below_freezing(30, "f") is True
        assert is_below_freezing(50, "f") is False
        assert is_boiling(212, "f") is True
        assert is_boiling(90, "c") is False


def test_comfort_label():
        assert comfort_label(5) == "بارد"
        assert comfort_label(20) == "معتدل"
        assert comfort_label(30) == "دافئ"
        assert comfort_label(40) == "حار"
