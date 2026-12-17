# -*- coding: utf-8 -*-
"""قواعد تحليل الأرقام العربية (S-ADJ) — أرقام هندية وفواصل.

نصوص المستخدمين تحمل أرقامًا هندية (٠-٩) وفواصل عربية؛
هذه القواعد تحللها إلى أعداد صحيحة/عشرية، تدعم فاصل
الآلاف (٬) والعشرية (٫)، وترفض المختلط التالف — حتمية بلا I/O.

العقد:
- الأرقام الهندية ٠-٩ (0660-0669) تعادل 0-9.
- فاصل الآلاف ٬ (066C) يُسقط بعد التحقق من موضعه (مجموعات 3).
- الفاصلة العشرية ٫ (066B) واحدة؛ جزءان حولها إلزامي.
- ناقص واحد في البداية مسموح؛ غير ذلك ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["ArabicNumberParsingRules", "ParseError",
           "ARABIC_DIGITS", "THOUSANDS_SEP", "DECIMAL_SEP"]


_ARABIC_DIGIT_STRING = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
ARABIC_DIGITS = {digit: str(index) for index, digit in enumerate(_ARABIC_DIGIT_STRING)}
THOUSANDS_SEP = "\u066c"
DECIMAL_SEP = "\u066b"


class ParseError(ValueError):
    """رقم عربي تالف — رسائل عربية."""


class ArabicNumberParsingRules:
    """محلل أرقام عربية — حتمي."""

    @staticmethod
    def _to_western(text: str) -> str:
        converted = []
        for char in text:
            if char in ARABIC_DIGITS:
                converted.append(ARABIC_DIGITS[char])
            elif char in "0123456789":
                converted.append(char)
            else:
                converted.append(char)
        return "".join(converted)

    @staticmethod
    def parse_int(text: object) -> int:
        """يحلل عددًا صحيحًا (هندي أو غربي) — التالف يرفض."""
        if not isinstance(text, str):
            raise ParseError(f"النص سلسلة: {text!r}")
        raw = text.strip()
        if not raw:
            raise ParseError("النص فارغ")
        negative = raw.startswith("-")
        body = raw[1:] if negative else raw
        if not body:
            raise ParseError(f"لا أرقام: {text!r}")
        western = ArabicNumberParsingRules._to_western(body)
        if THOUSANDS_SEP in western:
            groups = western.split(THOUSANDS_SEP)
            if len(groups) < 2 or not all(groups) \
                    or (len(groups[0]) not in (1, 2, 3)) \
                    or any(len(group) != 3 for group in groups[1:]):
                raise ParseError(f"مواضع فاصل الآلاف خاطئة: {text!r}")
            western = "".join(groups)
        if not all(char in "0123456789" for char in western):
            raise ParseError(f"أرقام فقط للصحيح: {text!r}")
        value = int(western)
        return -value if negative else value

    @staticmethod
    def parse_float(text: object) -> float:
        """يحلل عددًا عشريًا بفاصل ٫ — التالف يرفض."""
        if not isinstance(text, str):
            raise ParseError(f"النص سلسلة: {text!r}")
        raw = text.strip()
        if not raw:
            raise ParseError("النص فارغ")
        negative = raw.startswith("-")
        body = raw[1:] if negative else raw
        western = ArabicNumberParsingRules._to_western(body)
        western = western.replace(THOUSANDS_SEP, "")
        western = western.replace(DECIMAL_SEP, ".")
        if western.count(".") > 1:
            raise ParseError(f"فاصل عشري واحد: {text!r}")
        if "." in western:
            integer_part, fraction_part = western.split(".", 1)
        else:
            integer_part, fraction_part = western, ""
        if not integer_part or not fraction_part:
            raise ParseError(f"جزءان حول العلامة العشرية: {text!r}")
        if not all(char in "0123456789" for char in integer_part + fraction_part):
            raise ParseError(f"أرقام فقط: {text!r}")
        value = float(f"{integer_part}.{fraction_part}")
        return -value if negative else value
