"""Tests for the communication formatter."""

from modules.generated.communication.formatter_communication import compact_list, format_range, format_value


def test_format_value_integer_and_float():
    assert format_value(1500) == "1,500"
    assert format_value(3.5) == "3.5"


def test_format_value_unit_and_none():
    assert format_value(7, "جنيه") == "7 جنيه"
    assert format_value(None) == "غير متاح"


def test_format_range_orders_and_units():
    assert format_range(30, 10, "دقيقة") == "من 10 إلى 30 دقيقة"
    assert format_range(None, 5) == "غير متاح"


def test_compact_list_short_and_long():
    assert compact_list(["أ", "ب"]) == "أ، ب"
    out = compact_list(["أ", "ب", "ج", "د", "هـ"])
    assert out.startswith("أ، ب، ج") and "(5)" in out
    assert compact_list([]) == "لا شيء"
