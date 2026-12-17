# -*- coding: utf-8 -*-
"""خطة نقل الجهاز المحلي: قائمة خطوات مرتبة لنقل حالة
الخادم المحلي إلى جهاز جديد (نسخة بيانات، بصمة تحقق، إقران
من جديد)، مع تحقق اكتمال قبل/بعد وحالات فشل — محلي
127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


STEPS = [
    "أوقف الخادم المحلي على الجهاز القديم",
    "أنشئ نسخة بيانات كاملة مع بصمة تحقق",
    "انقل النسخة إلى الجهاز الجديد بوسيط محلي",
    "تحقق من بصمة النسخة على الجهاز الجديد",
    "استعد النسخة وافحص العدادات",
    "أعد الإقران مع رفيق Android برمز جديد",
    "ألغِ إقران الجهاز القديم نهائيًا",
]


@dataclass
class TransferPlan:
    done: List[str]
    remaining: List[str]
    verified_fingerprint: Optional[str]


class DeviceSwitchPlanner:
    """مخطط نقل الحالة بين جهازين مع تحقق بصمة."""

    def __init__(self):
        self._done: List[str] = []

    def plan(self, has_backup: bool, fingerprint_ok: bool,
             old_device_unpaired: bool) -> TransferPlan:
        """بناء الخطة من الحالة الفعلية الممررة."""
        self._done = []
        if has_backup:
            self._done.append(STEPS[1])
        if has_backup and fingerprint_ok:
            self._done.extend([STEPS[2], STEPS[3], STEPS[4]])
        if old_device_unpaired:
            self._done.append(STEPS[6])
        remaining = [s for s in STEPS if s not in self._done]
        fp = "verified" if (has_backup and fingerprint_ok) else None
        return TransferPlan(list(self._done), remaining, fp)

    def readiness(self, plan: TransferPlan) -> Tuple[bool, str]:
        """جاهزية النقل: كل الخطوات الحرجة منجزة."""
        critical = {STEPS[0], STEPS[1], STEPS[3], STEPS[4]}
        missing = critical.difference(plan.done)
        if not missing:
            return (True, "جاهز للنقل")
        return (False, "ناقص: " + " | ".join(missing))

    def post_check(self, counts_before: Dict[str, int],
                   counts_after: Dict[str, int]) -> List[str]:
        """فحص بعد الاستعادة: تطابق عدّادات المحادثات/المرفقات."""
        issues: List[str] = []
        for key in sorted(set(counts_before) | set(counts_after)):
            b = counts_before.get(key, 0)
            a = counts_after.get(key, 0)
            if a < b:
                issues.append(key + ": " + str(a) + " < " + str(b))
        return issues

    def step_label(self, index: int) -> str:
        """خطوة بالرقم (1..7) للعرض."""
        if not (1 <= index <= len(STEPS)):
            raise ValueError("رقم خطوة خارج النطاق")
        return str(index) + ". " + STEPS[index - 1]
