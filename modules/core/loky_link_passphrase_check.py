# -*- coding: utf-8 -*-
"""فحص عبارة مرور النسخ الاحتياطي (جانب الخادم المحلي):
نقاط قوة 0..4 (طول، تنوع فئات، عقوبات كلمات شائعة وتكرار)
وتوصيات عربية — محلي 127.0.0.1 فقط، بلا شبكة ولا تشفير
فعلي هنا، ولا تُخزن العبارة أبدًا. نظام #21.
"""
from __future__ import annotations

import re
from typing import List

_COMMON = {"123456", "password", "كلمة", "السر", "روبوت", "لونا", "veio"}


def _classes(p: str) -> int:
    c = 0
    if re.search(r"[^0-9\u0600-\u06FFa-zA-Z]", p):
        c += 1
    if re.search(r"[0-9]", p):
        c += 1
    if re.search(r"[\u0600-\u06FFa-zA-Z]", p):
        c += 1
    return c


def _is_repeated(p: str) -> bool:
    if len(p) < 4:
        return False
    unit = p[: len(p) // 2]
    return len(unit) >= 2 and p == unit + unit


def score(passphrase: str) -> int:
    """نقاط القوة 0..4."""
    if len(passphrase) > 256:
        raise ValueError("عبارة طويلة جدًا")
    if not passphrase:
        return 0
    s = 0
    if len(passphrase) >= 8:
        s += 1
    if len(passphrase) >= 14:
        s += 1
    cl = _classes(passphrase)
    if cl >= 2:
        s += 1
    if cl >= 3:
        s += 1
    low = passphrase.lower()
    if any(w in low for w in _COMMON):
        s -= 1
    if _is_repeated(passphrase):
        s -= 2
    return max(0, min(4, s))


def label(s: int) -> str:
    """تسمية عربية للنتيجة."""
    return {0: "ضعيفة جدًا", 1: "ضعيفة", 2: "مقبولة", 3: "جيدة", 4: "قوية"}[s]


def acceptable(passphrase: str) -> bool:
    """مقبولة للنسخ الاحتياطي؟ (2 فأكثر)"""
    return score(passphrase) >= 2


def advice(passphrase: str) -> List[str]:
    """توصيات محددة للنص الإرشادي."""
    out: List[str] = []
    if len(passphrase) < 14:
        out.append("أضف كلمات لتصبح 14 حرفًا فأكثر")
    if _classes(passphrase) < 2:
        out.append("اخلط حروفًا وأرقامًا أو رموزًا")
    low = passphrase.lower()
    if any(w in low for w in _COMMON):
        out.append("تجنب الكلمات الشائعة")
    if _is_repeated(passphrase):
        out.append("تجنب تكرار نفس المقطع")
    return out
