# -*- coding: utf-8 -*-
"""خطة دفعات مزامنة محلية — النظام #21 (محلي فقط).

تقسيم قائمة عناصر إلى دفعات بحجم أقصى، ترتيب بالأولوية،
ومعرفات دفعات مستقرة. بلا شبكة ولا قرص.
"""

from __future__ import annotations

from typing import Any, Dict, List

MAX_BATCH = 100
PRIORITY_ORDER = {"urgent": 0, "normal": 1, "low": 2}


class BatchPlanError(ValueError):
    """خطأ في بناء خطة الدفعات."""


def _norm_priority(p: Any) -> str:
    s = str(p or "normal").lower()
    return s if s in PRIORITY_ORDER else "normal"


def build_batches(items: List[Dict[str, Any]], batch_size: int = 20) -> List[Dict[str, Any]]:
    """بناء دفعات مرتبة بالأولوية ثم الزمن.

    حجم الدفعة 1..MAX_BATCH. العناصر بلا معرف تُرفض.
    """
    if not isinstance(batch_size, int) or batch_size < 1 or batch_size > MAX_BATCH:
        raise BatchPlanError("حجم دفعة غير صالح")
    valid = []
    for it in items:
        if not it.get("id"):
            raise BatchPlanError("عنصر بلا معرّف")
        valid.append(it)
    ordered = sorted(valid, key=lambda i: (
        PRIORITY_ORDER[_norm_priority(i.get("priority"))],
        int(i.get("ts", 0)) if str(i.get("ts", 0)).lstrip("-").isdigit() else 0,
    ))
    batches = []
    for start in range(0, len(ordered), batch_size):
        chunk = ordered[start:start + batch_size]
        batches.append({
            "batch_id": "b" + str(start // batch_size).zfill(4),
            "count": len(chunk),
            "ids": [c["id"] for c in chunk],
        })
    return batches


def batch_of(batches: List[Dict[str, Any]], item_id: Any) -> str:
    """معرّف الدفعة التي تحوي عنصرًا، أو سلسلة فارغة."""
    for b in batches:
        if item_id in b["ids"]:
            return b["batch_id"]
    return ""


def total_items(batches: List[Dict[str, Any]]) -> int:
    """إجمالي العناصر عبر الدفعات."""
    return sum(b["count"] for b in batches)
