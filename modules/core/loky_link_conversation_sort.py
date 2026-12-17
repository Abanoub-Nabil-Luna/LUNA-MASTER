# -*- coding: utf-8 -*-
"""فرز قائمة المحادثات للنظام #21 (اتصال رفيق VEIO محلي فقط).

قواعد الفرز: آخر حدث، غير المقروء أولًا، تثبيت أعلى،
مع كسر التعادل زمنيًا. كل البيانات ممررة كوسائط.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _parse_ts(value: Any) -> int:
    """تحويل طابع زمني نصي أو رقمي إلى ثوانٍ؛ الفشل يعيد 0."""
    if value is None:
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def sort_conversations(conversations: List[Dict[str, Any]],
                       mode: str = "recent") -> List[Dict[str, Any]]:
    """إرجاع قائمة مرتبة جديدة دون تعديل الأصل.

    الأنماط: recent (الأحدث أولًا)، unread_first (غير المقروء
    ثم الأحدث)، pinned_first (المثبت ثم غير المقروء ثم الأحدث).
    النمط غير المعروف يرجع recent.
    """
    if mode not in ("recent", "unread_first", "pinned_first"):
        mode = "recent"

    def key(conv: Dict[str, Any]):
        pinned = 1 if conv.get("pinned") else 0
        unread = 1 if conv.get("unread_count", 0) else 0
        ts = _parse_ts(conv.get("last_ts"))
        if mode == "recent":
            return (0, 0, -ts)
        if mode == "unread_first":
            return (0, -unread, -ts)
        return (-pinned, -unread, -ts)

    return sorted(conversations, key=key)


def mark_read(conversations: List[Dict[str, Any]], conv_id: str) -> int:
    """تصفير غير المقروء لمحادثة بعينها؛ يعيد عدد المحادثات المعدلة."""
    changed = 0
    for conv in conversations:
        if conv.get("id") == conv_id and conv.get("unread_count"):
            conv["unread_count"] = 0
            changed += 1
    return changed


def pinned_ids(conversations: List[Dict[str, Any]]) -> List[str]:
    """معرّفات المحادثات المثبتة بترتيب إدراجها."""
    return [c["id"] for c in conversations if c.get("pinned") and c.get("id")]
