# -*- coding: utf-8 -*-
"""جرد تخزين محلي — النظام #21 (محلي فقط).

جرد فئات المحتوى (رسائل/مرفقات/سجلات/نسخ احتياطية)،
إجماليات، فئات أكبر من نصيب، واقتراحات تنظيف عربية.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

KNOWN_CATEGORIES = ("messages", "attachments", "logs", "backups")


class StorageInventoryError(ValueError):
    """خطأ تحقق في جرد التخزين."""


def build_inventory(rows: List[Dict[str, Any]]) -> Dict[str, int]:
    """تجميع بايتات بالفئة؛ صفوف بلا فئة معروفة تُهمَل."""
    out: Dict[str, int] = {c: 0 for c in KNOWN_CATEGORIES}
    for row in rows:
        cat = row.get("category")
        if cat not in KNOWN_CATEGORIES:
            continue
        size = row.get("bytes", 0)
        if not isinstance(size, int) or size < 0:
            raise StorageInventoryError("حجم غير صالح في صف")
        out[cat] += size
    return out


def total_bytes(inventory: Dict[str, int]) -> int:
    """إجمالي الجرد."""
    return sum(inventory.get(c, 0) for c in KNOWN_CATEGORIES)


def oversize_categories(inventory: Dict[str, int], total: Optional[int] = None,
                        share_pct: int = 40) -> List[str]:
    """فئات تجاوزت نصيبًا من الإجمالي (افتراضي 40%)."""
    if not 1 <= share_pct <= 100:
        raise StorageInventoryError("النصيب يجب أن يكون 1..100")
    t = total if total is not None else total_bytes(inventory)
    if t == 0:
        return []
    return [c for c in KNOWN_CATEGORIES
            if inventory.get(c, 0) * 100 > t * share_pct]


def cleanup_suggestions(inventory: Dict[str, int]) -> List[str]:
    """اقتراحات عربية حسب الحالة، بلا حذف فعلي هنا."""
    tips: List[str] = []
    if inventory.get("logs", 0) > 50 * 1024 * 1024:
        tips.append("السجلات كبيرة: قلّم سجلات أقدم من 30 يومًا")
    if inventory.get("backups", 0) > 500 * 1024 * 1024:
        tips.append("النسخ الاحتياطية كثيرة: أبقِ آخر نسختين فقط")
    if inventory.get("attachments", 0) > total_bytes(inventory) * 0.6:
        tips.append("المرفقات تسيطر على المساحة: راجع مرفقات يتيمة")
    if not tips:
        tips.append("لا اقتراحات: التخزين ضمن الحدود")
    return tips


def humanize(bytes_value: int) -> str:
    """حجم مقروء عربيًا."""
    if bytes_value < 0:
        raise StorageInventoryError("حجم سالب")
    if bytes_value < 1024:
        return str(bytes_value) + " بايت"
    kb = bytes_value / 1024
    if kb < 1024:
        return str(round(kb, 1)) + " كيلوبايت"
    mb = kb / 1024
    if mb < 1024:
        return str(round(mb, 1)) + " ميغابايت"
    return str(round(mb / 1024, 2)) + " غيغابايت"
