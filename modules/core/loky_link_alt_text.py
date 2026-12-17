# -*- coding: utf-8 -*-
"""أوصاف بديلة للمرفقات (جانب الخادم المحلي): بناء وصف
وصولية قصير من بيانات تعريفية فقط (نوع/أبعاد/حجم)، بسقف
حروف وتطبيع أحجام مقروء — محلي 127.0.0.1 فقط، لا قراءة
محتوى فعلي ولا شبكة. نظام #21.
"""
from __future__ import annotations

from typing import Optional


class AltTextBuilder:
    """باني نص بديل للمرفقات."""

    def __init__(self, cap: int = 90):
        if not (20 <= cap <= 200):
            raise ValueError("سقف معقول")
        self._cap = cap

    @staticmethod
    def human_size(num_bytes: int) -> str:
        """512 بايت / 1 كيلوبايت / 2 ميجابايت."""
        if num_bytes < 0:
            raise ValueError("حجم غير سالب")
        kb = 1024.0
        if num_bytes < kb:
            return str(num_bytes) + " بايت"
        if num_bytes < kb * kb:
            v = num_bytes / kb
        else:
            v = num_bytes / (kb * kb)
            if v >= 10 or float(v).is_integer():
                return str(int(v)) + " ميجابايت"
            return ("%.1f" % v) + " ميجابايت"
        if v >= 10 or float(v).is_integer():
            return str(int(v)) + " كيلوبايت"
        return ("%.1f" % v) + " كيلوبايت"

    def describe(self, kind: str, detail: str, num_bytes: int) -> str:
        """وصف بديل: «صورة 1200×800، الحجم 488 كيلوبايت»."""
        if not kind or not kind.strip():
            raise ValueError("نوع المرفق مطلوب")
        if num_bytes < 0:
            raise ValueError("حجم غير سالب")
        k = kind.strip().lower()
        d = detail.strip()
        if k == "image":
            core = "صورة " + d if d else "صورة"
        elif k == "audio":
            core = "مقطع صوتي" + ((" " + d) if d else "")
        elif k == "video":
            core = "مقطع مرئي" + ((" " + d) if d else "")
        elif k in ("pdf", "file"):
            core = "ملف " + (d or k)
        else:
            core = "مرفق"
        full = core + "، الحجم " + self.human_size(num_bytes)
        if len(full) > self._cap:
            return full[: self._cap - 1] + "…"
        return full

    def needs_user_input(self, current: Optional[str]) -> bool:
        """هل الوصف الحالي ضئيل فيُطلب من المستخدم؟"""
        return len((current or "").strip()) < 5

    def merge_user_text(self, generated: str, user_text: str) -> str:
        """كلمة المستخدم أسبق من المولد، مع الالتزام بالسقف."""
        u = (user_text or "").strip()
        if u:
            chosen = u
        else:
            chosen = generated.strip()
        if len(chosen) > self._cap:
            return chosen[: self._cap - 1] + "…"
        return chosen
