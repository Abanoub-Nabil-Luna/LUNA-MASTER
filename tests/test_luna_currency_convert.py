"""اختبارات luna_currency_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_currency_convert import (
    convert,
    convert_all,
    rate,
    supported,
)


def test_convert():
    assert convert(100, "USD", "EUR") == 110.0
    assert convert(110, "EUR", "USD") == 100.0
    assert convert(0, "USD", "EGP") == 0.0
    try:
        convert(100, "GBP", "USD")
        assert False
    except KeyError:
        pass
    try:
        convert(-1, "USD", "EUR")
        assert False
    except ValueError:
        pass


def test_rate():
    assert rate("USD", "USD") == 1.0
    assert rate("EUR", "USD") == 1.1
    try:
        rate("GBP", "USD")
        assert False
    except KeyError:
        pass


def test_supported():
    assert supported() == ["EGP", "EUR", "SAR", "USD"]


def test_convert_all():
    all_converted = convert_all(100, "USD")
    assert all_converted["EUR"] == 110.0
    assert all_converted["USD"] == 100.0
    assert len(all_converted) == 4
