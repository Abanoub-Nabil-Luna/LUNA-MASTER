# -*- coding: utf-8 -*-
"""مدقق مقاييس الخط (S-ADJ) — قراءة نصوص عربية على الشاشة.

واجهة عربية تحتاج خطوطًا مقروءة: حجم أدنى، تباعد أسطر كافٍ،
تدرج محدود للأحجام؛ هذا المدقق يفحص مقاييس خط واجهة ضد حدود
القراءة ويقترح تصحيحًا — حتمي وبلا I/O.

العقد:
- القواعد: الحجم ≥ 12px للنص العادي و ≥ 10px للثانوي؛ التباعد 1.2-2.0.
- تدرج الأحجام داخل واجهة ≤ 6 درجات؛ فجوة بين درجتين متتاليتين ≥ 1px.
- الوزن: normal/bold فقط (الوزن الخفيف مرفوض للعربية الصغيرة).
- الدرجات خارج القواعد تُعدَّل لأقرب قيمة مسموحة مع ذكر التعديل.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["FontError", "FontScale", "validate_font_scale", "MIN_BODY", "MIN_SECONDARY"]

MIN_BODY = 12
MIN_SECONDARY = 10
LINE_HEIGHT_RANGE = (1.2, 2.0)
MAX_STEPS = 6


class FontError(ValueError):
    """مقياس خط غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class FontScale:
    """درجة خط: حجم + تباعد + وزن + دور (عادي/ثانوي)."""

    size_px: int
    line_height: float
    weight: str
    role: str

    def to_dict(self) -> "dict":
        return {"size_px": self.size_px, "line_height": self.line_height,
                "weight": self.weight, "role": self.role}


def _validate_scale(scale: Mapping, index: int) -> FontScale:
    if not isinstance(scale, Mapping):
        raise FontError(f"درجة {index} ليست خريطة")
    size = scale.get("size_px")
    if not isinstance(size, int) or isinstance(size, bool) or not (8 <= size <= 72):
        raise FontError(f"درجة {index}: حجم غير منطقي: {size!r}")
    line_height = scale.get("line_height", 1.4)
    if not isinstance(line_height, (int, float)) or isinstance(line_height, bool):
        raise FontError(f"درجة {index}: تباعد غير رقمي: {line_height!r}")
    if not (LINE_HEIGHT_RANGE[0] <= float(line_height) <= LINE_HEIGHT_RANGE[1]):
        raise FontError(f"درجة {index}: تباعد خارج {LINE_HEIGHT_RANGE}: {line_height!r}")
    weight = str(scale.get("weight", "normal")).strip().lower()
    if weight not in ("normal", "bold"):
        raise FontError(f"درجة {index}: وزن غير مدعوم للعربية: {weight!r}")
    role = str(scale.get("role", "body")).strip().lower()
    if role not in ("body", "secondary", "heading"):
        raise FontError(f"درجة {index}: دور غير معروف: {role!r}")
    return FontScale(size_px=size, line_height=round(float(line_height), 2),
                     weight=weight, role=role)


def validate_font_scale(scales: Iterable) -> "dict":
    """يفحص سلّم خطوط كاملًا — يعدّل ويشرح، ويرفض ما لا يصلح."""
    validated = [_validate_scale(scale, index) for index, scale in enumerate(scales)]
    if not validated:
        raise FontError("سلّم فارغ لا يُدقق")
    issues: "list" = []
    fixed: "list" = []
    for scale in validated:
        size = scale.size_px
        weight = scale.weight
        minimum = MIN_SECONDARY if scale.role == "secondary" else MIN_BODY
        if size < minimum:
            corrected = minimum
            issues.append(f"حجم {size} أصغر من حد {scale.role} ({minimum}) — صُحّح إلى {corrected}")
            size = corrected
        if scale.role == "secondary" and weight == "bold":
            weight = "normal"
            issues.append("وزن bold على نص ثانوي — خُفّف إلى normal")
        fixed.append(FontScale(size_px=size, line_height=scale.line_height,
                               weight=weight, role=scale.role))
    distinct_sizes = sorted({scale.size_px for scale in fixed})
    if len(distinct_sizes) > MAX_STEPS:
        issues.append(f"عدد الدرجات {len(distinct_sizes)} يتجاوز {MAX_STEPS}")
    for smaller, larger in zip(distinct_sizes, distinct_sizes[1:]):
        if larger - smaller < 1:
            issues.append(f"درجتان متلاصقتان: {smaller} و{larger}")
    return {"scales": [scale.to_dict() for scale in fixed],
            "issues": issues, "ok": not issues}


def readable_pair(foreground_hex: str, background_hex: str) -> "dict":
    """يقيّم تباين لونين وفق نسبة WCAG المبسطة — حتمي."""
    def luminance(hex_text: str) -> float:
        text = hex_text.strip().lstrip("#")
        if len(text) != 6 or any(c not in "0123456789abcdefABCDEF" for c in text):
            raise FontError(f"لون غير سليم: {hex_text!r}")
        channels = [int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linearized = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linearized[0] + 0.7152 * linearized[1] + 0.0722 * linearized[2]

    l1 = luminance(foreground_hex)
    l2 = luminance(background_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    ratio = (lighter + 0.05) / (darker + 0.05)
    ratio = round(ratio, 2)
    return {"ratio": ratio, "aa_normal": ratio >= 4.5,
            "aa_large": ratio >= 3.0, "aaa_normal": ratio >= 7.0}
