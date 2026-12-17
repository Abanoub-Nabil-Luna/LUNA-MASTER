# -*- coding: utf-8 -*-
"""تحليل اتجاه النص المختلط (S-ADJ) — RTL/LTR بنسبة معلنة.

النصوص المختلطة (عربي/لاتيني) تحتاج قرار اتجاه واضح؛ هذا
المحلل يحسب نسبة المحارف القوية (عربية/عبرية مقابل لاتينية)
ويرد الاتجاه بعتبات معلنة — حتمي بلا ساعة ولا I/O.

العقد:
- القوية: عربية (0600-06FF) وعبرية (0590-05FF) ⇒ rtl؛ لاتينية
  (A-Z a-z) ⇒ ltr؛ الأرقام والحياد لا تُحسب.
- القرار: rtl إذا النسبة ≥0.7، ltr إذا ≤0.3، وإلا mixed؛
  نص بلا محارف قوية ⇒ neutral.
- النص غير نصي ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["BidiMixedText", "BidiError", "RTL_THRESHOLD", "LTR_THRESHOLD"]


RTL_THRESHOLD = 0.7
LTR_THRESHOLD = 0.3


class BidiError(ValueError):
    """تحليل اتجاه تالف — رسائل عربية."""


class BidiMixedText:
    """محلل اتجاه نص مختلط — حتمي."""

    @staticmethod
    def _is_rtl_char(char: str) -> bool:
        return "\u0590" <= char <= "\u08FF" or "\uFB50" <= char <= "\uFEFC"

    @staticmethod
    def _is_ltr_char(char: str) -> bool:
        return ("A" <= char <= "Z") or ("a" <= char <= "z")

    def analyze(self, text: object) -> "dict":
        """يحلل نصًا: عدّادات، نسبة، اتجاه — حتمي."""
        if not isinstance(text, str):
            raise BidiError("النص سلسلة")
        rtl = sum(1 for char in text if self._is_rtl_char(char))
        ltr = sum(1 for char in text if self._is_ltr_char(char))
        strong = rtl + ltr
        if strong == 0:
            return {"direction": "neutral", "rtl": rtl, "ltr": ltr,
                    "ratio": None, "strong": 0, "neutrals": len(text)}
        ratio = round(rtl / strong, 3)
        if ratio >= RTL_THRESHOLD:
            direction = "rtl"
        elif ratio <= LTR_THRESHOLD:
            direction = "ltr"
        else:
            direction = "mixed"
        return {"direction": direction, "rtl": rtl, "ltr": ltr,
                "ratio": ratio, "strong": strong,
                "neutrals": len(text) - strong}

    def first_strong(self, text: object) -> "dict":
        """أول محرف قوي واتجاهه — بلا قوية ⇒ None (قاعدة UAX9 مبسطة)."""
        if not isinstance(text, str):
            raise BidiError("النص سلسلة")
        for index, char in enumerate(text):
            if self._is_rtl_char(char):
                return {"index": index, "direction": "rtl", "char": char}
            if self._is_ltr_char(char):
                return {"index": index, "direction": "ltr", "char": char}
        return {"index": None, "direction": None, "char": None}
