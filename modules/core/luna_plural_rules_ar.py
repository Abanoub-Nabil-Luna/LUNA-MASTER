# -*- coding: utf-8 -*-
"""قواعد الجمع العربية (S-ADJ) — تصنيف CLDR مبسط حتمي.

الواجهة العربية تحتاج صيغة جمع صحيحة؛ هذه القواعد تصنّف
العدد إلى فئات معلنة (صفر/مفرد/مثنى/قليل/كثير/آخر) وفق
قواعد CLDR العربية، وتصوغ جملة عد من قاموس مرر — حتمية
بلا ساعة ولا I/O.

العقد:
- التصنيف: عدد صحيح (أي إشارة) — كسر/منطقي/نص ⇒ خطأ صريح.
- القواعد: 0=صفر، 1=مفرد، 2=مثنى، n%100∈[3,10]=قليل،
  n%100∈[11,99]=كثير، غير ذلك=آخر.
- الصياغة: قاموس {فئة: نص فيه {n}} — فئة غائبة ⇒ خطأ يذكرها.
- المفاتيح إنجليزية ثابتة (zero/one/two/few/many/other) والملصقات عربية.
"""
from __future__ import annotations

__all__ = ["ArabicPluralRules", "PluralError", "CATEGORY_LABELS", "KEYS"]

KEYS = ("zero", "one", "two", "few", "many", "other")

CATEGORY_LABELS = {
    "zero": "صفر",
    "one": "مفرد",
    "two": "مثنى",
    "few": "جمع قليل",
    "many": "جمع كثير",
    "other": "آخر",
}


class PluralError(ValueError):
    """عدد أو صياغة غير صالحة — رسائل عربية."""


class ArabicPluralRules:
    """قواعد جمع عربية: تصنيف وصياغة — حتمية بالكامل."""

    @staticmethod
    def categorize(number: object) -> str:
        """يصنّف عددًا صحيحًا إلى فئة الجمع — التالف يرفض."""
        if isinstance(number, bool) or not isinstance(number, int):
            raise PluralError(f"العدد عدد صحيح: {number!r}")
        if number == 0:
            return "zero"
        if number == 1:
            return "one"
        if number == 2:
            return "two"
        remainder = abs(number) % 100
        if 3 <= remainder <= 10:
            return "few"
        if 11 <= remainder <= 99:
            return "many"
        return "other"

    @staticmethod
    def label(category: object) -> str:
        """ملصق عربي للفئة — فئة غائبة ⇒ خطأ."""
        if not isinstance(category, str) or category not in CATEGORY_LABELS:
            raise PluralError(f"فئة غير معروفة: {category!r}")
        return CATEGORY_LABELS[category]

    def pluralize(self, number: object, forms: object) -> str:
        """يصوغ نصًا من قاموس فئات — {n} تُستبدل بالعدد حتميًا."""
        category = self.categorize(number)
        if not isinstance(forms, dict):
            raise PluralError("الصيغ قاموس {فئة: نص}")
        missing = [key for key in KEYS if key not in forms]
        if missing:
            raise PluralError(f"فئات غائبة في الصيغ: {missing}")
        template = forms[category]
        if not isinstance(template, str) or not template:
            raise PluralError(f"صيغة الفئة {category} نص غير فارغ")
        return template.replace("{n}", str(number))

    def describe(self, number: object) -> "dict":
        """وصف كامل: العدد، الفئة، ملصقها."""
        category = self.categorize(number)
        return {"number": number, "category": category,
                "label": self.label(category)}
