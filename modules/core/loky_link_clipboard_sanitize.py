# -*- coding: utf-8 -*-
"""تعقيم حافظة محلي — النظام #21 (محلي فقط).

تنظيف نص ملصوق قبل إدخاله في رسالة: قص طول، إزالة محارف
تحكم، إزالة أسرار منسوخة بالخطأ (رموز/مفاتيح)، وتحويل
أسطر متعددة لرسالة آمنة.
"""

from __future__ import annotations

import re
from typing import Any

MAX_PASTE = 4_000
SECRET_PATTERNS = (
    re.compile(r"eyJ[A-Za-z0-9_-]{10,}"),          # رموز JWT
    re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+PRIVATE KEY-----"),
)

CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class PasteSanitizeError(ValueError):
    """خطأ تحقق في تعقيم اللصق."""


def sanitize_paste(text: Any, max_len: int = MAX_PASTE) -> str:
    """تنظيف نص ملصوق: حجب أسرار، حذف محارف تحكم، قص طول.

    الإدخال غير النصي يعيد سلسلة فارغة (لا يرفع) — لين
    الواجهة. max_len محصور 50..MAX_PASTE.
    """
    if not isinstance(max_len, int) or not 50 <= max_len <= MAX_PASTE:
        raise PasteSanitizeError("حد الطول 50..4000")
    if not isinstance(text, str):
        return ""
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub("[محجوب]", out)
    out = CONTROL_RE.sub("", out)
    out = out.replace("\r\n", "\n").replace("\r", "\n")
    return out[:max_len]


def line_count(text: str) -> int:
    """عدد الأسطر بعد التعقيم (نص فارغ = 0)."""
    if not text:
        return 0
    return len(text.split("\n"))


def is_dangerous(text: str) -> bool:
    """هل النص يحتوي شكل سر معروف قبل التعقيم؟"""
    if not isinstance(text, str) or not text:
        return False
    return any(pat.search(text) for pat in SECRET_PATTERNS)


def safe_preview(text: str, width: int = 80) -> str:
    """معاينة سطر واحد للواجهة: أسطر → مسافات + قص."""
    if not isinstance(text, str):
        return ""
    one = " ".join(text.split())
    return one[:width]
