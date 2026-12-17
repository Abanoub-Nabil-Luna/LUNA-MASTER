# -*- coding: utf-8 -*-
"""أدوات النص ثنائي الاتجاه (S-ADJ) — تنظيف وعرض عربي حتمي.

واجهة عربية تخلط عربيًا مع إنجليزيًا وأرقامًا؛ هذه الأدوات تطبع
اتجاه الفقرة، تفصل الأسطر المختلطة، تطبع عرض التقدير للمرايا
النصية، وتقصّ بلا كسر للحروف العربية — كلها نقيّة بلا I/O.

العقد:
- الاتجاه: أول حرف قوي (عربي/عبري ⇒ RTL، لاتيني ⇒ LTR) — محايد ⇒ RTL افتراضي.
- القص: على حدود كلمات، بلا قطع محرف عربي مشكّل عن تنوينه.
- الأرقام: تُحفظ كما كُتبت (هندية أو عربية) — لا تحويل صامت.
"""
from __future__ import annotations

import re
from typing import Iterable

__all__ = ["detect_direction", "normalize_rtl_text", "clip_rtl", "RTL_MARK", "LTR_MARK"]

RTL_MARK = "\u200f"
LTR_MARK = "\u200e"
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN_RE = re.compile(r"[A-Za-z]")
_DIACRITICS = "\u064B-\u065F\u0670"


def detect_direction(text: str) -> str:
    """اتجاه الفقرة من أول محرف قوي — محايد ⇒ rtl."""
    for char in str(text):
        if _ARABIC_RE.match(char):
            return "rtl"
        if _LATIN_RE.match(char):
            return "ltr"
    return "rtl"


def normalize_rtl_text(text: str) -> str:
    """تطبيع عرض: بلا محارف تحكم اتجاه مزدوجة، وتوحيد الفراغات."""
    cleaned = str(text).replace(RTL_MARK, "").replace(LTR_MARK, "")
    cleaned = cleaned.replace("\u202a", "").replace("\u202b", "").replace("\u202c", "")
    return " ".join(cleaned.split())


def clip_rtl(text: str, limit: int = 80) -> str:
    """قص على حدود كلمات مع الحفاظ على التشكيل الملحق بآخر حرف محفوظ."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 10:
        raise ValueError(f"حد القص عدد صحيح ≥ 10: {limit!r}")
    normalized = normalize_rtl_text(text)
    if len(normalized) <= limit:
        return normalized
    head = normalized[:limit]
    if " " in head:
        head = head.rsplit(" ", 1)[0]
    # ألحق التشكيل التالي إن كان آخر محرف أساسًا والتالي تشكيلًا
    tail_index = len(head)
    while tail_index < len(normalized) and re.match(f"[{_DIACRITICS}]", normalized[tail_index]):
        tail_index += 1
    return normalized[:tail_index] + "…"


def split_bidi_lines(lines: Iterable) -> dict:
    """يفصل الأسطر حسب الاتجاه — التقرير يحصي كل فئة بلا خلط."""
    rtl: list = []
    ltr: list = []
    neutral: list = []
    skipped = 0
    for line in lines:
        if not isinstance(line, str):
            skipped += 1
            continue
        direction = detect_direction(line)
        if direction == "rtl":
            rtl.append(line)
        else:
            ltr.append(line)
    return {"rtl": rtl, "ltr": ltr, "neutral": neutral, "skipped": skipped,
            "rtl_count": len(rtl), "ltr_count": len(ltr)}
