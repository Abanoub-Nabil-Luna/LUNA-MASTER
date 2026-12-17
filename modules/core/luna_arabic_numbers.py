"""Deterministic Arabic numerals and percent formatting (pure, exact).

Formats integers, decimals, exact fractions, and percentages the way LUNA's
Arabic reports need them: أرقام عربية-هندية اختياريًا، فواصل آلاف ثابتة،
نسب مئوية من كسور حقيقية بدقة محسوبة لا تقديرات، وسالبية صريحة بعلامة
سليمة. لا اعتماد على إعدادات بيئة — كل تنسيق حتمي قابل للاختبار.

Design:
- to_arabic_digits: تحويل حتمي للأرقام العربية-الهندية؛
- group_thousands: تجميع آلاف بفاصل ثابت مع دعم السالب؛
- format_number: عدد صحيح/عشري بعدد منازل محدد (قص محسوب لا تقريب خفي
  — يُقرّب نصفًا لأعلى بالقيمة المطلقة)؛
- percent_from_fraction: نسبة مئوية من كسر بسط/مقام بمنازل صريحة، ومقام
  صفري يرفع خطأ بدل قيمة ملفّقة؛
- render_summary: سطر ملخص عربي حتمي.
"""
from __future__ import annotations

import math

# حدود صارمة.
_MAX_DECIMALS = 6
_MAX_DIGITS = 18

_ARABIC_DIGITS = {"0": "٠", "1": "١", "2": "٢", "3": "٣", "4": "٤", "5": "٥", "6": "٦", "7": "٧", "8": "٨", "9": "٩"}
_GROUP_SEPARATOR = "٬"
_DECIMAL_SEPARATOR = "٫"
_MINUS = "−"


class ArabicNumberError(ValueError):
    """خطأ تنسيق رقمي: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def to_arabic_digits(text: str) -> str:
    """يحول كل الأرقام الغربية في النص إلى أرقام عربية-هندية."""
    if not isinstance(text, str):
        raise ArabicNumberError("text_invalid", "المدخل يجب أن يكون نصًا")
    return "".join(_ARABIC_DIGITS.get(char, char) for char in text)


def group_thousands(digits: str) -> str:
    """يجمع أرقامًا صحيحة (بلا إشارة) في مجموعات ثلاثية من اليمين."""
    if not isinstance(digits, str) or not digits.isdigit():
        raise ArabicNumberError("digits_invalid", "التجميع يتطلب أرقامًا صحيحة فقط بلا إشارة")
    if len(digits) > _MAX_DIGITS:
        raise ArabicNumberError("too_many_digits", "عدد الأرقام يتجاوز السقف: " + str(_MAX_DIGITS))
    groups: list[str] = []
    while len(digits) > 3:
        groups.insert(0, digits[-3:])
        digits = digits[:-3]
    groups.insert(0, digits)
    return _GROUP_SEPARATOR.join(groups)


def _round_half_up(value: int, decimals: int) -> int:
    """يقرب عددًا صحيحًا مضروبًا نصفًا لأعلى بالقيمة المطلقة."""
    if value >= 0:
        return (value + 10 ** decimals // 2) // 10 ** decimals
    return -((-value + 10 ** decimals // 2) // 10 ** decimals)


def format_number(value: int | float, decimals: int = 0, arabic_digits: bool = True) -> str:
    """ينسق عددًا: تجميع آلاف، منازل عشرية محسوبة، وإشارة سالب سليمة."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ArabicNumberError("value_invalid", "القيمة عدد حقيقي")
    if not isinstance(decimals, int) or isinstance(decimals, bool) or not (0 <= decimals <= _MAX_DECIMALS):
        raise ArabicNumberError("decimals_invalid", "المنازل عدد صحيح بين 0 و " + str(_MAX_DECIMALS))
    scaled = round(value * (10 ** decimals))
    # تعويض اختلاف تقريب float: نستخدم تقريبًا نصفًا لأعلى على القيمة المطلقة.
    scaled_exact = int(math.floor(abs(value) * (10 ** decimals) + 0.5))
    scaled = scaled_exact if value >= 0 else -scaled_exact
    negative = scaled < 0
    magnitude = abs(scaled)
    whole = magnitude // (10 ** decimals) if decimals else magnitude
    fractional = magnitude % (10 ** decimals) if decimals else 0
    whole_text = group_thousands(str(whole))
    if negative and whole == 0 and fractional == 0:
        negative = False  # صفر لا يحمل إشارة
    text = whole_text
    if decimals:
        text += _DECIMAL_SEPARATOR + str(fractional).zfill(decimals)
    if arabic_digits:
        text = to_arabic_digits(text)
    if negative:
        text = _MINUS + text
    return text


def percent_from_fraction(numerator: int, denominator: int, decimals: int = 1) -> str:
    """نسبة مئوية من كسر حقيقي: دقيقة حتى المنزلة المطلوبة، والصفر مقامًا خطأ."""
    if not isinstance(numerator, int) or isinstance(numerator, bool):
        raise ArabicNumberError("numerator_invalid", "البسط عدد صحيح")
    if not isinstance(denominator, int) or isinstance(denominator, bool):
        raise ArabicNumberError("denominator_invalid", "المقام عدد صحيح")
    if denominator == 0:
        raise ArabicNumberError("zero_denominator", "لا نسبة لمقام صفري — لا قيمة ملفّقة")
    if denominator < 0 or numerator < 0:
        raise ArabicNumberError("negative_fraction", "نسب التقدم كسور غير سالبة")
    if numerator > denominator:
        raise ArabicNumberError("fraction_above_one", "الكسر يتجاوز الوحدة — تحقق من المدخلات")
    scaled = numerator * 100 * (10 ** decimals)
    rounded = (scaled + denominator // 2) // denominator
    whole = rounded // (10 ** decimals)
    fractional = rounded % (10 ** decimals)
    text = str(whole)
    if decimals:
        text += "." + str(fractional).zfill(decimals)
    text += "٪"
    return to_arabic_digits(text)


def render_summary(label: str, numerator: int, denominator: int) -> str:
    """سطر ملخص عربي حتمي: العدد والنسبة من كسر واحد صادق."""
    if not isinstance(label, str) or not label.strip():
        raise ArabicNumberError("label_invalid", "التسمية نص غير فارغ")
    percent = percent_from_fraction(numerator, denominator, decimals=1)
    return label + ": " + format_number(numerator) + " / " + format_number(denominator) + " (" + percent + ")"


__all__ = [
    "ArabicNumberError",
    "to_arabic_digits",
    "group_thousands",
    "format_number",
    "percent_from_fraction",
    "render_summary",
]
