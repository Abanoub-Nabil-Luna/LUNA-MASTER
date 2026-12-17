# -*- coding: utf-8 -*-
"""قواعد تحليل القيم المنطقية (S-ADJ) — عربي/إنجليزي حتمي.

الإعدادات النصية تحمل منطقيات بألفاظ متعددة؛ هذه القواعد
تحلل (نعم/لا/صح/خطأ/true/false/1/0/on/off) بإحكام، مع
وضع صارم يرفض أي لفظ غير معلن — حتمية بلا I/O.

العقد:
- الصادق: نعم صح true on 1 — الكاذب: لا خطأ false off 0.
- المقارنة صغيرة الحالة بعد إزالة الأطراف.
- strict=True: أي لفظ آخر ⇒ خطأ صريح؛ strict=False ⇒ (None).
- غير نصي/فارغ ⇒ خطأ دائمًا.
"""
from __future__ import annotations

__all__ = ["BooleanParsingRules", "BoolError", "TRUTHY", "FALSY"]


TRUTHY = frozenset(("نعم", "اجل", "صح", "صحيح", "true", "on", "1"))
FALSY = frozenset(("لا", "خطا", "خاطئ", "false", "off", "0"))


class BoolError(ValueError):
    """قيمة منطقية تالف — رسائل عربية."""


class BooleanParsingRules:
    """محلل منطقيات — حتمي."""

    @staticmethod
    def parse(text: object, strict: object = True) -> "dict":
        """يحلل لفظًا منطقيًا — يعيد {value، matched} أو يرفض."""
        if not isinstance(text, str):
            raise BoolError(f"القيمة نص: {text!r}")
        if not isinstance(strict, bool):
            raise BoolError(f"strict منطقي: {strict!r}")
        cleaned = text.strip().lower()
        if not cleaned:
            raise BoolError("القيمة فارغة")
        if cleaned in TRUTHY:
            return {"value": True, "matched": cleaned}
        if cleaned in FALSY:
            return {"value": False, "matched": cleaned}
        if strict:
            raise BoolError(f"لفظ منطقي غير معلن: {text!r}")
        return {"value": None, "matched": None}

    @staticmethod
    def parse_or_default(text: object, default: object) -> "dict":
        """يحلل مع افتراض عند عدم المعرفة — الافتراضي منطقي إلزامي."""
        if not isinstance(default, bool):
            raise BoolError(f"الافتراضي منطقي: {default!r}")
        result = BooleanParsingRules.parse(text, strict=False)
        if result["value"] is None:
            return {"value": default, "matched": None, "defaulted": True}
        return {"value": result["value"], "matched": result["matched"],
                "defaulted": False}
