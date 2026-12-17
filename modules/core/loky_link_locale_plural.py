# -*- coding: utf-8 -*-
"""صيغ الجمع العربية (فئات CLDR): صفر/واحد/اثنان/قليل (3-10)/
كثير (11-99)/آخر (100+) مع أمثلة أسماء شائعة — قواعد نحوية
خالصة محليًا 127.0.0.1، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from typing import Dict, Tuple


DEFAULT_NOUNS: Dict[str, Tuple[str, str, str, str, str, str]] = {
    # (صفر، واحد، اثنان، قليل 3-10، كثير 11-99، مئات)
    "رسالة": ("لا رسائل", "رسالة واحدة", "رسالتان", "رسائل", "رسالة", "رسالة"),
    "مرفق": ("لا مرفقات", "مرفق واحد", "مرفقان", "مرفقات", "مرفقًا", "مرفق"),
    "دقيقة": ("صفر دقيقة", "دقيقة واحدة", "دقيقتان", "دقائق", "دقيقة", "دقيقة"),
    "محادثة": ("لا محادثات", "محادثة واحدة", "محادثتان", "محادثات", "محادثة", "محادثة"),
}


def plural_category(n: int) -> str:
    """فئة الجمع العربية للعدد الصحيح غير السالب."""
    if n < 0:
        raise ValueError("عدد غير سالب")
    if n == 0:
        return "zero"
    if n == 1:
        return "one"
    if n == 2:
        return "two"
    if 3 <= n % 100 <= 10:
        return "few"
    if 11 <= n % 100 <= 99:
        return "many"
    return "other"   # 100, 101, 110, 1000...


def phrase(n: int, noun: str, forms: Tuple[str, str, str, str, str, str]) -> str:
    """عبارة جاهزة: «5 رسائل»، «رسالة واحدة»، «لا رسائل»…"""
    cat = plural_category(n)
    idx = {"zero": 0, "one": 1, "two": 2, "few": 3, "many": 4, "other": 5}[cat]
    form = forms[idx]
    if cat in ("zero", "one", "two"):
        return form
    return str(n) + " " + form


def phrase_default(n: int, noun: str) -> str:
    """عبارة باسم من القاموس الافتراضي."""
    if noun not in DEFAULT_NOUNS:
        raise KeyError("اسم غير معروف: " + noun)
    return phrase(n, noun, DEFAULT_NOUNS[noun])


def minutes_phrase(n: int) -> str:
    """اختصار شائع: «منذ 5 دقائق»/«منذ دقيقة واحدة»."""
    if n < 0:
        raise ValueError("عدد غير سالب")
    if n == 1:
        return "منذ دقيقة واحدة"
    if n == 2:
        return "منذ دقيقتين"
    return "منذ " + str(n) + " دقيقة"
