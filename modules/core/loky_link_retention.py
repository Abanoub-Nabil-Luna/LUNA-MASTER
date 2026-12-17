# -*- coding: utf-8 -*-
"""سياسة احتفاظ ببيانات محلية — النظام #21 (محلي فقط).

تحديد سجلات أقدم من حد الأيام، حد أقصى للعدد، والإبقاء
دائمًا على المثبتة. تنظيف قائمة في الذاكرة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

DEFAULT_DAYS = 30
MAX_KEEP = 5_000


def _ts_of(item: Dict[str, Any]) -> int:
    try:
        return int(item.get("ts", 0))
    except (TypeError, ValueError):
        return 0


def expired(items: List[Dict[str, Any]], now_ts: int,
            days: int = DEFAULT_DAYS) -> List[Dict[str, Any]]:
    """إرجاع العناصر الأقدم من حد الأيام (غير المثبتة)."""
    if days <= 0:
        return list(items)
    cutoff = now_ts - days * 86_400
    return [i for i in items if not i.get("pinned") and _ts_of(i) < cutoff]


def enforce(items: List[Dict[str, Any]], now_ts: int,
            days: int = DEFAULT_DAYS, max_keep: int = MAX_KEEP) -> Tuple[List[Dict[str, Any]], int]:
    """تطبيق السياسة: حذف منتهية ثم تقليم الزائد (مع الأحدث أولًا).

    يعيد (القائمة النظيفة، عدد المحذوف). المثبتة لا تُحذف
    بالتقليم إلا إذا تجاوزت الحد وحدها.
    """
    alive = [i for i in items if i not in expired(items, now_ts, days)]
    removed = len(items) - len(alive)
    if len(alive) > max_keep:
        alive_sorted = sorted(alive, key=lambda i: (
            0 if i.get("pinned") else 1, -_ts_of(i)))
        keep = alive_sorted[:max_keep]
        removed += len(alive) - len(keep)
        alive = keep
    return alive, removed


def summary(items: List[Dict[str, Any]], now_ts: int,
            days: int = DEFAULT_DAYS) -> Dict[str, int]:
    """ملخص عددي: الكل، المنتهية، المثبتة."""
    return {
        "total": len(items),
        "expired": len(expired(items, now_ts, days)),
        "pinned": sum(1 for i in items if i.get("pinned")),
    }
