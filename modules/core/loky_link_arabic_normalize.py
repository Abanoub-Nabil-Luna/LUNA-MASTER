# -*- coding: utf-8 -*-
"""تطبيع النص العربي للبحث: إزالة التشكيل، توحيد الهمزات
والتاء المربوطة والألف المقصورة وكشف الألف، وتوحيد الأرقام
العربية-الهندية — محلي 127.0.0.1، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

import re
from typing import Dict, List

# مدى التشكيل والمدّ في يونيكود (نص خام داخل r"")
_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")

# أرقام عربية-هندية وممتدة → لاتينية
_AR_DIGITS = str.maketrans({
    "\u0660": "0", "\u0661": "1", "\u0662": "2", "\u0663": "3", "\u0664": "4",
    "\u0665": "5", "\u0666": "6", "\u0667": "7", "\u0668": "8", "\u0669": "9",
    "\u06F0": "0", "\u06F1": "1", "\u06F2": "2", "\u06F3": "3", "\u06F4": "4",
    "\u06F5": "5", "\u06F6": "6", "\u06F7": "7", "\u06F8": "8", "\u06F9": "9",
})

# توحيد الحروف: همزات، تاء مربوطة، ألف مقصورة
_HAMZA_MAP: Dict[str, str] = {
    "\u0623": "\u0627",  # أ ← ا
    "\u0625": "\u0627",  # إ ← ا
    "\u0622": "\u0627",  # آ ← ا
    "\u0624": "\u0648",  # ؤ ← و
    "\u0626": "\u064A",  # ئ ← ي
    "\u0629": "\u0647",  # ة ← ه
    "\u0649": "\u064A",  # ى ← ي
}

_TATWEEL = "\u0640"


def strip_tashkeel(text: str) -> str:
    """إزالة الحركات والشدّة والتطويل."""
    return _TASHKEEL.sub("", text).replace(_TATWEEL, "")


def unify_letters(text: str) -> str:
    """توحيد الهمزات والتاء المربوطة والألف المقصورة."""
    return "".join(_HAMZA_MAP.get(ch, ch) for ch in text)


def unify_digits(text: str) -> str:
    """تحويل الأرقام العربية-الهندية إلى لاتينية."""
    return text.translate(_AR_DIGITS)


def normalize(text: str) -> str:
    """التطبيع الكامل: تشكيل ثم حروف ثم أرقام ثم تبسيط فراغات."""
    if not isinstance(text, str):
        raise TypeError("المدخل نص")
    out = strip_tashkeel(text)
    out = unify_letters(out)
    out = unify_digits(out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def normalize_query(q: str) -> str:
    """تطبيع استعلام بحث: كذلك إسقاط واو العطف المفردة «و»."""
    words = [w for w in normalize(q).split() if w != "و"]
    return " ".join(words)


def highlight_ranges(haystack_norm: str, needle_norm: str) -> List[List[int]]:
    """مواضع التطابق في النص المطبّع: قوائم [بداية، نهاية)."""
    ranges: List[List[int]] = []
    if not needle_norm or not haystack_norm:
        return ranges
    start = 0
    while True:
        idx = haystack_norm.find(needle_norm, start)
        if idx < 0:
            break
        ranges.append([idx, idx + len(needle_norm)])
        start = idx + len(needle_norm)
    return ranges
