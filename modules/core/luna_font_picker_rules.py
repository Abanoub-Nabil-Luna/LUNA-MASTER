# -*- coding: utf-8 -*-
"""قواعد اختيار الخطوط (S-ADJ) — توافق عربي وقياسات معلنة.

واجهة اللقطة تحتاج خطوطًا آمنة؛ هذه القواعد تتحقق من الخط
(عائلة معلنة، حجم بين 8 و72، وزن معلن) وتقيّم دعم العربية
والأرقام من جدول عائلات معلن — حتمية بلا I/O.

العقد:
- الخط: {family، size، weight} — الوزن 100-900 بمضاعفات 100.
- التقييم: ok/warn/reject مع أسباب عربية مرقّمة.
- العربية: عائلة بلا دعم عربي ⇒ reject؛ دعم جزئي ⇒ warn.
- الأحجام النقدية: أقل من 9 للنص العربي ⇒ warn (قراءة).
"""
from __future__ import annotations

__all__ = ["FontPickerRules", "FontSpec", "FontRulesError", "FAMILY_SUPPORT",
           "MIN_SIZE", "MAX_SIZE", "MIN_WEIGHT", "MAX_WEIGHT"]


MIN_SIZE = 8
MAX_SIZE = 72
MIN_WEIGHT = 100
MAX_WEIGHT = 900
ARABIC_MIN_SIZE = 9

# عائلات معلنة: دعم عربي كامل/جزئي/لا شيء + monospace
FAMILY_SUPPORT = {
    "segoe ui": {"arabic": "full", "mono": False},
    "consolas": {"arabic": "none", "mono": True},
    "tahoma": {"arabic": "full", "mono": False},
    "arial": {"arabic": "full", "mono": False},
    "courier new": {"arabic": "none", "mono": True},
    "noto sans arabic": {"arabic": "full", "mono": False},
    "amiri": {"arabic": "full", "mono": False},
    "cascadia code": {"arabic": "partial", "mono": True},
    "comic sans ms": {"arabic": "none", "mono": False},
    "دبي": {"arabic": "full", "mono": False},
}


class FontRulesError(ValueError):
    """خط غير صالح — رسائل عربية."""


class FontSpec:
    """خط مُتحقق: عائلة مطبّعة وحجم ووزن."""

    __slots__ = ("family", "size", "weight")

    def __init__(self, family: str, size: int, weight: int) -> None:
        self.family = family
        self.size = size
        self.weight = weight

    def to_dict(self) -> "dict":
        return {"family": self.family, "size": self.size, "weight": self.weight}


class FontPickerRules:
    """قواعد اختيار خط: تحقق وتقييم — حتمية."""

    def __init__(self, known_families: "dict" = None) -> None:
        self._families = known_families if known_families is not None else FAMILY_SUPPORT

    def parse(self, family: object, size: object, weight: object = 400) -> FontSpec:
        """يحلل خطًا — تالف ⇒ خطأ بأسبابه."""
        if not isinstance(family, str) or not family.strip():
            raise FontRulesError("اسم العائلة مطلوب")
        family_text = " ".join(family.strip().lower().split())
        if not isinstance(size, int) or isinstance(size, bool) or not (MIN_SIZE <= size <= MAX_SIZE):
            raise FontRulesError(f"الحجم بين {MIN_SIZE} و{MAX_SIZE}: {size!r}")
        weight_value = 400 if weight is None else weight
        if not isinstance(weight_value, int) or isinstance(weight_value, bool):
            raise FontRulesError(f"الوزن عدد صحيح: {weight_value!r}")
        if not (MIN_WEIGHT <= weight_value <= MAX_WEIGHT) or weight_value % 100 != 0:
            raise FontRulesError(f"الوزن {MIN_WEIGHT}-{MAX_WEIGHT} بمضاعفات 100: {weight_value}")
        return FontSpec(family_text, size, weight_value)

    def evaluate(self, spec: FontSpec, usage: object = "ui") -> "dict":
        """يقيّم الخط: ok/warn/reject مع أسباب عربية."""
        if not isinstance(spec, FontSpec):
            raise FontRulesError("التقييم يحتاج FontSpec")
        if usage not in ("ui", "code", "arabic_text"):
            raise FontRulesError(f"استخدام غير معروف: {usage!r}")
        reasons: "list" = []
        info = self._families.get(spec.family)
        if info is None:
            reasons.append(f"عائلة غير معلنة: {spec.family}")
            status = "reject"
        else:
            status = "ok"
            arabic = info["arabic"]
            if usage == "code" and not info["mono"]:
                reasons.append("خط برمجية بلا ثبات العرض")
                status = max_status(status, "warn")
            if usage in ("ui", "arabic_text"):
                if arabic == "none":
                    reasons.append("العائلة بلا دعم عربي")
                    status = "reject"
                elif arabic == "partial":
                    reasons.append("الدعم العربي جزئي")
                    status = max_status(status, "warn")
            if usage == "arabic_text" and spec.size < ARABIC_MIN_SIZE:
                reasons.append(f"حجم صغير للعربية (<{ARABIC_MIN_SIZE})")
                status = max_status(status, "warn")
        return {"status": status, "reasons": reasons,
                "family": spec.family, "size": spec.size, "weight": spec.weight}

    def candidates(self, usage: object = "ui") -> "list":
        """عائلات مرشحة بترتيب معلن للطلب."""
        if usage not in ("ui", "code", "arabic_text"):
            raise FontRulesError(f"استخدام غير معروف: {usage!r}")
        result = []
        for family, info in self._families.items():
            fits = (info["mono"] if usage == "code"
                    else info["arabic"] != "none")
            if fits:
                result.append({"family": family, "mono": info["mono"],
                               "arabic": info["arabic"]})
        return result


def max_status(current: str, candidate: str) -> str:
    """يرفع الحالة: reject > warn > ok."""
    order = {"ok": 0, "warn": 1, "reject": 2}
    return candidate if order[candidate] > order[current] else current
