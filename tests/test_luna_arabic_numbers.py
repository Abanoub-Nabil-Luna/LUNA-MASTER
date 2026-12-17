"""اختبارات التنسيق الرقمي العربي: أرقام، تجميع، نسب دقيقة، وأخطاء."""

import pytest

from modules.core.luna_arabic_numbers import (
    ArabicNumberError,
    format_number,
    group_thousands,
    percent_from_fraction,
    render_summary,
    to_arabic_digits,
)


# -- التحويل والتجميع ---------------------------------------------------------

def test_to_arabic_digits_only_touches_digits():
    assert to_arabic_digits("2024 م") == "٢٠٢٤ م"
    assert to_arabic_digits("abc") == "abc"
    with pytest.raises(ArabicNumberError):
        to_arabic_digits(5)  # type: ignore[arg-type]


def test_group_thousands_from_right():
    assert group_thousands("1234567") == "1٬234٬567"
    assert group_thousands("42") == "42"
    assert group_thousands("1000") == "1٬000"
    with pytest.raises(ArabicNumberError) as signed:
        group_thousands("-42")
    assert signed.value.code == "digits_invalid"


# -- تنسيق الأعداد ------------------------------------------------------------

def test_format_integers_with_grouping_and_arabic_digits():
    assert format_number(1234567) == "١٬٢٣٤٬٥٦٧"
    assert format_number(1234567, arabic_digits=False) == "1٬234٬567"
    assert format_number(-950) == "−٩٥٠"
    assert format_number(0) == "٠"


def test_format_decimals_exact_places_and_rounding():
    assert format_number(1.5, decimals=2) == "١٫٥٠"
    assert format_number(-2.375, decimals=2) == "−٢٫٣٨"   # نصفًا لأعلى بالقيمة المطلقة
    assert format_number(0.001, decimals=2) == "٠٫٠٠"
    assert format_number(9.999, decimals=2) == "١٠٫٠٠"
    with pytest.raises(ArabicNumberError) as too_many:
        format_number(1.0, decimals=7)
    assert too_many.value.code == "decimals_invalid"
    with pytest.raises(ArabicNumberError) as wrong_type:
        format_number("5")  # type: ignore[arg-type]
    assert wrong_type.value.code == "value_invalid"


# -- النسب المئوية ------------------------------------------------------------

def test_percent_exact_reduction_and_rounding():
    assert percent_from_fraction(1, 2) == "٥٠٫٠٪"
    assert percent_from_fraction(1, 3) == "٣٣٫٣٪"     # 33.333 -> 33.3
    assert percent_from_fraction(2, 3) == "٦٦٫٧٪"     # 66.666 -> 66.7
    assert percent_from_fraction(0, 7) == "٠٫٠٪"
    assert percent_from_fraction(7, 7) == "١٠٠٫٠٪"
    assert percent_from_fraction(1, 8, decimals=0) == "١٣٪"  # 12.5 -> 13 نصفًا لأعلى


def test_percent_honest_error_codes():
    with pytest.raises(ArabicNumberError) as zero:
        percent_from_fraction(1, 0)
    assert zero.value.code == "zero_denominator"
    with pytest.raises(ArabicNumberError) as above:
        percent_from_fraction(5, 4)
    assert above.value.code == "fraction_above_one"
    with pytest.raises(ArabicNumberError) as negative:
        percent_from_fraction(-1, 4)
    assert negative.value.code == "negative_fraction"


# -- الملخص الحتمي ------------------------------------------------------------

def test_render_summary_deterministic_arabic():
    once = render_summary("التقدم", 37, 60)
    assert once == render_summary("التقدم", 37, 60)
    assert once == "التقدم: ٣٧ / ٦٠ (٦١٫٧٪)"
    with pytest.raises(ArabicNumberError) as bad_label:
        render_summary("  ", 1, 2)
    assert bad_label.value.code == "label_invalid"
