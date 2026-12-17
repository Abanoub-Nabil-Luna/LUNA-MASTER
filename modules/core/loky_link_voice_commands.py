# -*- coding: utf-8 -*-
"""أوامر صوتية نصية محلية: تحليل نص الأمر المفرّغ خارجيًا
إلى (فعل، وسيطة) من قائمة محصورة — إرسال، بحث، فتح محادثة،
إرفاق صورة — مع مطابقة بادئة متسامحة. بلا شبكة ولا أسرار،
والتنفيذ الفعلي في طبقة أخرى. نظام #21.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple


VERBS = {
    "send": ("أرسل", "ارسل"),
    "search": ("ابحث", "بحث"),
    "open": ("افتح", "فتح"),
    "attach": ("أرفق", "ارفق"),
}


def _normalize(text: str) -> str:
    """تطبيع خفيف: توحيد همزات وتاء وفراغات."""
    out = str(text).strip()
    for src, dst in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        out = out.replace(src, dst)
    return re.sub(r"\s+", " ", out)


def parse_command(text: str) -> Optional[Tuple[str, str]]:
    """تحليل أمر: (فعل_إنجليزي، وسيطة) أو None إن لم يُفهم."""
    t = _normalize(text)
    if not t:
        return None
    for action, variants in VERBS.items():
        for v in variants:
            v_n = _normalize(v)
            if t.startswith(v_n + " "):
                arg = t[len(v_n):].strip()
                # حذف «رسالة إلى/عن» من الوسيطة للأفعال الموجّهة
                arg = re.sub(r"^رسالة\s+الى\s+", "", arg)
                arg = re.sub(r"^عن\s+", "", arg) if action == "search" else arg
                arg = re.sub(r"^صورة\s*$", "", arg) if action == "attach" else arg
                return (action, arg)
    return None


def is_uncertain(text: str) -> bool:
    """هل النص قصير جدًا فيُطلب إعادة القول؟"""
    return len(_normalize(text)) < 3


def help_text() -> str:
    """قائمة الأوامر المدعومة للعرض."""
    return "أوامر: أرسل رسالة إلى … | ابحث عن … | افتح … | أرفق صورة"
