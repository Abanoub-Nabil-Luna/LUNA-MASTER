# -*- coding: utf-8 -*-
"""قواعد التنسيق المحلي (S-ADJ) — اختلافات عربية/لاتينية معلنة.

التطبيق يخدم العربية والإنجليزية؛ هذه القواعد تحدد لكل لغة:
اتجاه، فواصل أرقام، علامة عشرية، وأول أسبوع — مع فحص صارم للرموز
المعروفة فقط — حتمية بلا I/O.

العقد:
- اللغات: ar (RTL، فاصلة عشرية «٫» إن اختير الأصيل وإلا «.»)، en (LTR).
- الرموز المسموحة: ar | en — غير ذلك رفض صريح (لا افتراض صامت).
- قرارات: {direction, decimal, thousands, first_weekday, digits}.
- digits: arabic_indic للأصيل، latin للافتراضي — قابلة للاختيار صراحة.
"""
from __future__ import annotations

__all__ = ["LocaleError", "locale_rules", "format_number_for_locale", "SUPPORTED"]

SUPPORTED = ("ar", "en")

_ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"


class LocaleError(ValueError):
    """لغة أو إعداد محلي غير معروف — رسائل عربية."""


def locale_rules(language: object, native_digits: bool = False) -> "dict":
    """قواعد لغة — رمز غير مدعوم يرفض مبكرًا."""
    code = str(language).strip().lower() if isinstance(language, str) else ""
    if code not in SUPPORTED:
        raise LocaleError(f"لغة غير مدعومة: {language!r}")
    if code == "ar":
        return {
            "language": "ar",
            "direction": "rtl",
            "decimal": "٫" if native_digits else ".",
            "thousands": "٬" if native_digits else ",",
            "first_weekday": "السبت",
            "digits": "arabic_indic" if native_digits else "latin",
        }
    return {
        "language": "en",
        "direction": "ltr",
        "decimal": ".",
        "thousands": ",",
        "first_weekday": "Sunday",
        "digits": "latin",
    }


def _to_digits(value: object, code: str, native_digits: bool) -> str:
    if not isinstance(value, int) or isinstance(value, bool):
        raise LocaleError(f"مطلوب عدد صحيح: {value!r}")
    text = str(abs(value))
    groups: "list" = []
    while text:
        groups.append(text[-3:])
        text = text[:-3]
    separator = locale_rules(code, native_digits)["thousands"]
    joined = separator.join(reversed(groups))
    return ("-" if value < 0 else "") + joined


def format_number_for_locale(value: object, language: object,
                             native_digits: bool = False) -> str:
    """ينسّق عددًا صحيحًا للغة — مع تحويل الأرقام للأصيل عند الطلب."""
    code = str(language).strip().lower() if isinstance(language, str) else ""
    if code not in SUPPORTED:
        raise LocaleError(f"لغة غير مدعومة: {language!r}")
    grouped = _to_digits(value, code, native_digits)
    if code == "ar" and native_digits:
        return "".join(_ARABIC_INDIC[int(char)] if char.isdigit() else char for char in grouped)
    return grouped


def pick_message(key: object, messages: object, language: object) -> str:
    """يلتقط رسالة للغة من قاموس {لغة: {مفتاح: نص}} — الغائب يرفض."""
    code = str(language).strip().lower() if isinstance(language, str) else ""
    if code not in SUPPORTED:
        raise LocaleError(f"لغة غير مدعومة: {language!r}")
    if not isinstance(messages, dict) or code not in messages:
        raise LocaleError(f"لا رسائل للغة: {code}")
    table = messages[code]
    if not isinstance(table, dict):
        raise LocaleError(f"جدول رسائل تالف للغة: {code}")
    key_text = str(key).strip()
    if key_text not in table:
        raise LocaleError(f"مفتاح رسالة غائب: {key_text!r}")
    return str(table[key_text])
