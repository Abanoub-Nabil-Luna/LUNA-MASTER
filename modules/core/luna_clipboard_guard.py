# -*- coding: utf-8 -*-
"""حارس الحافظة (S-ADJ) — فحص النص قبل وضعه في الحافظة أو لصقه.

اللصق التلقائي مدخل خطر: أسرار، روابط تتبع، نصوص عملاقة، محارف
تحكم غير مرئية. هذا الحارس يقيّم نصًا ويعيد قرارًا (allow/warn/block)
بقواعد معلنة، مع تنقية اختيارية — بلا وصول فعلي للحافظة وبلا I/O.

العقد:
- القرار: block لأي سر مكتشف (أنماط معلنة) أو محارف تحكم خارج \t\n.
- warn للروابط ذات معلمات تتبع أو النص فوق الحد الطولي.
- التنقية: إزالة معلمات التتبع من الروابط + توحيد الفراغات — لا تعديل آخر.
"""
from __future__ import annotations

import re
from typing import Mapping

__all__ = ["ClipboardGuard", "GuardVerdict", "DEFAULT_MAX_LENGTH", "TRACKING_PARAMS"]

DEFAULT_MAX_LENGTH = 100_000
TRACKING_PARAMS = ("utm_source", "utm_medium", "utm_campaign", "utm_term",
                   "utm_content", "fbclid", "gclid", "ref_src", "ref_url")
_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key\s*[=:])\s*\S+"),
    re.compile(r"(?i)(secret\s*[=:])\s*\S+"),
    re.compile(r"(?i)(password\s*[=:])\s*\S+"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._-]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
_CONTROL_RE = re.compile(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]")
_URL_RE = re.compile(r"https?://\S+")


class GuardVerdict:
    """قرار الحارس: الحالة + الأسباب + النص المنقّى."""

    __slots__ = ("status", "reasons", "cleaned")

    def __init__(self, status: str, reasons: tuple, cleaned: str) -> None:
        self.status = status
        self.reasons = reasons
        self.cleaned = cleaned

    def to_dict(self) -> dict:
        return {"status": self.status, "reasons": list(self.reasons), "cleaned": self.cleaned}


class ClipboardGuard:
    """حارس نصوص الحافظة بحدود مهيأة — حتمي بالكامل."""

    def __init__(self, max_length: int = DEFAULT_MAX_LENGTH) -> None:
        if not isinstance(max_length, int) or isinstance(max_length, bool) or max_length < 1:
            raise ValueError(f"حد الطول عدد صحيح موجب: {max_length!r}")
        self._max_length = max_length

    def _strip_tracking(self, url: str) -> str:
        def repl(match: "re.Match") -> str:
            cleaned = match.group(0)
            for param in TRACKING_PARAMS:
                cleaned = re.sub(rf"[?&]{param}=[^&#]*", "", cleaned, flags=re.IGNORECASE)
            return cleaned.replace("?&", "?").replace("&&", "&").rstrip("?&")
        return _URL_RE.sub(repl, url)

    def inspect(self, text: object, *, clean: bool = False) -> GuardVerdict:
        """يفحص النص ويعيد القرار — block يسقط قبل أي شيء آخر."""
        if not isinstance(text, str):
            raise ValueError("النص مطلوب نصًا")
        reasons: list = []
        status = "allow"

        for pattern in _SECRET_PATTERNS:
            if pattern.search(text):
                reasons.append("سر مكتشف في النص")
                status = "block"
                break

        if _CONTROL_RE.search(text):
            reasons.append("محارف تحكم غير مرئية")
            status = "block"

        if len(text) > self._max_length:
            reasons.append(f"النص أطول من الحد: {len(text)} > {self._max_length}")
            if status == "allow":
                status = "warn"

        if re.search(r"[?&](utm_|fbclid|gclid)", text, flags=re.IGNORECASE):
            reasons.append("روابط تحمل معلمات تتبع")
            if status == "allow":
                status = "warn"

        cleaned = self._strip_tracking(" ".join(text.split())) if clean else text
        return GuardVerdict(status=status, reasons=tuple(reasons), cleaned=cleaned)


def policy_from(mapping: Mapping) -> ClipboardGuard:
    """يبني حارسًا من خريطة إعدادات — تحقق مبكر برسائل عربية."""
    if not isinstance(mapping, Mapping):
        raise ValueError("الإعدادات ليست خريطة")
    max_length = mapping.get("max_length", DEFAULT_MAX_LENGTH)
    return ClipboardGuard(max_length=max_length)
