# -*- coding: utf-8 -*-
"""دفتر حصة استخدام محلي — النظام #21 (محلي فقط).

قيود أسبوعية لعدد عمليات (رفع مرفق، مزامنة) مع تتبع
بالسبت بداية أسبوع، وتصدير ملخص. في الذاكرة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

OPERATIONS = ("upload", "sync", "export")
WEEK_SECONDS = 7 * 86_400


class QuotaLedgerError(ValueError):
    """خطأ تحقق في دفتر الحصة."""


class QuotaLedger:
    """حدود أسبوعية لكل عملية: {"upload": 100, ...}."""

    def __init__(self, weekly_limits: Dict[str, int]):
        for op, lim in weekly_limits.items():
            if op not in OPERATIONS:
                raise QuotaLedgerError("عملية غير معروفة: " + str(op))
            if not isinstance(lim, int) or lim < 0:
                raise QuotaLedgerError("حد غير صالح لـ" + op)
        self._limits = dict(weekly_limits)
        self._counts: Dict[str, List[int]] = {op: [] for op in OPERATIONS}

    def record(self, op: str, ts: int) -> Tuple[bool, int]:
        """تسجيل عملية: (مسموح؟، العدد بعد التسجيل).

        يُقلّم السجل لأحداث آخر 7 أيام أولًا.
        """
        if op not in OPERATIONS:
            raise QuotaLedgerError("عملية غير معروفة: " + str(op))
        self._prune(op, ts)
        limit = self._limits.get(op)
        used = len(self._counts[op])
        if limit is not None and used >= limit:
            return False, used
        self._counts[op].append(int(ts))
        return True, used + 1

    def _prune(self, op: str, now_ts: int) -> None:
        self._counts[op] = [t for t in self._counts[op] if now_ts - t < WEEK_SECONDS]

    def usage(self, op: str, now_ts: int) -> Dict[str, Any]:
        """استخدام العملية: المستخدم والحد والمتبقي."""
        if op not in OPERATIONS:
            raise QuotaLedgerError("عملية غير معروفة: " + str(op))
        self._prune(op, now_ts)
        used = len(self._counts[op])
        limit = self._limits.get(op)
        remaining = None if limit is None else max(0, limit - used)
        return {"used": used, "limit": limit, "remaining": remaining}

    def summary(self, now_ts: int) -> List[str]:
        """ملخص عربي لكل عملية."""
        lines = []
        labels = {"upload": "الرفع", "sync": "المزامنة", "export": "التصدير"}
        for op in OPERATIONS:
            u = self.usage(op, now_ts)
            limit_text = "بلا حد" if u["limit"] is None else str(u["limit"])
            lines.append(labels[op] + ": " + str(u["used"]) + " من " + limit_text)
        return lines
