# -*- coding: utf-8 -*-
"""مصيّر شريط الحالة (S-ADJ) — مقاطع بفواصل واقتطاع حتمي.

شريط الحالة عرضه محدود؛ هذا المصيّر يجمع مقاطع (ملصق: قيمة)
مرئية بفاصل معلن، يسقط الفارغ، ويقتطع بحد إجمالي بعلامة
«…» — بلا ساعة ولا I/O.

العقد:
- المقطع: {label، value، visible=True} — القيمة الفارغة تُسقط بعدّها.
- الفاصل « | »؛ الاقتطاع: حد كلي (افتراضي 80) — يقتطع النص
  كله بعد الحد ويضيف «…» (الحد يشمل العلامة).
- غير نصي/قيم غير نصية-رقمية ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["StatusBarFormatter", "StatusError", "DEFAULT_MAX_LENGTH", "ELLIPSIS"]


DEFAULT_MAX_LENGTH = 80
ELLIPSIS = "…"


class StatusError(ValueError):
    """مقطع حالة تالف — رسائل عربية."""


class StatusBarFormatter:
    """مصيّر شريط حالة — حتمي."""

    def __init__(self, max_length: object = DEFAULT_MAX_LENGTH,
                 separator: object = " | ") -> None:
        if not isinstance(max_length, int) or isinstance(max_length, bool) \
                or not (20 <= max_length <= 300):
            raise StatusError(f"الحد بين 20 و300: {max_length!r}")
        if not isinstance(separator, str) or not separator or len(separator) > 8:
            raise StatusError(f"فاصل غير صالح: {separator!r}")
        self._max_length = max_length
        self._separator = separator

    @staticmethod
    def _clean_value(value: object, label: str) -> str:
        if isinstance(value, str):
            text = value.strip()
        elif isinstance(value, int) and not isinstance(value, bool):
            text = str(value)
        else:
            raise StatusError(f"قيمة المقطع «{label}» نصية أو رقمية: {value!r}")
        if not text:
            raise StatusError(f"قيمة المقطع «{label}» فارغة (أُسقط مسبقًا)")
        return text

    def render(self, segments: object) -> "dict":
        """يصيّر مقاطع: مرئي غير فارغ فقط — مع إحصاء."""
        if not isinstance(segments, (list, tuple)):
            raise StatusError("المقاطع قائمة")
        parts: "list" = []
        dropped = 0
        for segment in segments:
            if not isinstance(segment, dict):
                raise StatusError(f"مقطع ليس قاموسًا: {segment!r}")
            label = segment.get("label")
            if not isinstance(label, str) or not label.strip():
                raise StatusError(f"ملصق مقطع مطلوب: {label!r}")
            visible = segment.get("visible", True)
            if not isinstance(visible, bool):
                raise StatusError(f"visibility منطقي في «{label}»")
            if not visible:
                continue
            try:
                value = self._clean_value(segment.get("value"), label)
            except StatusError as exc:
                if "فارغة" in str(exc):
                    dropped += 1
                    continue
                raise
            parts.append(f"{label.strip()}: {value}")
        joined = self._separator.join(parts)
        truncated = False
        if len(joined) > self._max_length:
            keep = self._max_length - len(ELLIPSIS)
            joined = joined[:keep].rstrip() + ELLIPSIS
            truncated = True
        return {"text": joined, "parts": len(parts), "dropped": dropped,
                "truncated": truncated, "length": len(joined)}
