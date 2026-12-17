# -*- coding: utf-8 -*-
"""ضغط نصي بسيط (RLE) لسطور سجل الرفيق.

ترميز طول التكرار لسطور ذات تكرار عالٍ: حرف + عدّاد.
مصمم للسجلات المتكررة فقط — قد يوسّع النصوص المتنوعة،
لذا القرار: نستخدم الناتج فقط إن كان أصغر فعلًا.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompressResult:
    """نتيجة: النص المعالج، هل ضُغط فعلًا، نسبة التوفير."""

    text: str
    compressed: bool
    saved_percent: int


def rle_encode(s: str) -> str:
    """ترميز RLE: كل تسلسل حروف متماثلة يصبح حرفًا وعددًا.

    العدّاد أكبر من 9 يُقسم (a9a9...). السلسلة الفارغة تبقى فارغة.
    """
    if not s:
        return ""
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        run = 1
        while i + run < n and s[i + run] == ch and run < 9:
            run += 1
        if run == 1:
            out.append(ch)
        else:
            out.append(ch + str(run))
        i += run
    return "".join(out)


def rle_decode(s: str) -> str:
    """فك ترميز RLE. خطأ في الشكل يرفع ValueError."""
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch.isdigit():
            raise ValueError("رقم بلا حرف قبله عند الموضع %d" % i)
        if i + 1 < n and s[i + 1].isdigit():
            count = int(s[i + 1])
            out.append(ch * count)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def compress_if_worthy(s: str) -> CompressResult:
    """ضغط فقط إن وفّر 10% فأكثر؛ وإلا النص الأصلي."""
    if not s:
        return CompressResult("", False, 0)
    enc = rle_encode(s)
    if len(enc) < len(s) * 9 // 10:
        saved = ((len(s) - len(enc)) * 100) // len(s)
        return CompressResult(enc, True, saved)
    return CompressResult(s, False, 0)
