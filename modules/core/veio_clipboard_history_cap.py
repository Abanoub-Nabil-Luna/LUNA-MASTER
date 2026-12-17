# -*- coding: utf-8 -*-
"""وحدة VEIO — سقف سجل الحافظة (veio_clipboard_history_cap).

يحصر سجل النسخ بعنصر أحدث أولًا حتى سقف صريح — قوائم خالصة
بلا ساعة ولا شبكة.

العقد:
- الإدخال قائمة نصوص بترتيب من الأقدم إلى الأحدث؛ والمخرج
  بالعكس: الأحدث أولًا، مقصوصًا عند السقف.
- السقف 0 يعطي قائمة فارغة؛ والسقف الأكبر من الطول يعيد الكل
  معكوسًا.
- السقف عدد صحيح غير سالب؛ والعناصر نصوص؛ وغير ذلك مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["ClipboardCapError", "cap_history", "peek_latest"]


class ClipboardCapError(ValueError):
    """خطأ سقف الحافظة — الرسائل عربية للمستخدم."""


def _require_items(items) -> None:
    """يفرض قائمة نصوص."""
    if not isinstance(items, (list, tuple)):
        raise ClipboardCapError("السجل يجب أن يكون قائمة")
    for item in items:
        if not isinstance(item, str):
            raise ClipboardCapError("كل عنصر يجب أن يكون نصًا، ووصل: " + type(item).__name__)


def _require_cap(cap) -> None:
    """يفرض سقفًا صحيحًا غير سالب."""
    if isinstance(cap, bool) or not isinstance(cap, int):
        raise ClipboardCapError("السقف يجب أن يكون عددًا صحيحًا")
    if cap < 0:
        raise ClipboardCapError("السقف لا يمكن أن يكون سالبًا")


def cap_history(items: List[str], cap: int) -> List[str]:
    """يقصص السجل إلى السقف ويعيده الأحدث أولًا.

    أمثلة:
    - (["أ", "ب", "ج", "د"], 2) تعطي ["د", "ج"].

    العقد: الترتيب معكوس حصرًا؛ والقص يحفظ الأحدث حصرًا.
    """
    _require_items(items)
    _require_cap(cap)
    if cap == 0:
        return []
    latest = items[-cap:]
    return list(reversed(latest))


def peek_latest(items: List[str], default: str = "") -> str:
    """يعيد أحدث عنصر دون تعديل السجل، أو الافتراضي للفارغ.

    أمثلة:
    - ["أ", "ب"] تعطي "ب"، و[] تعطي الافتراضي.

    العقد: العنصر الافتراضي نص؛ والقائمة الأصلية لا تُعدل.
    """
    _require_items(items)
    if not isinstance(default, str):
        raise ClipboardCapError("الافتراضي يجب أن يكون نصًا")
    if len(items) == 0:
        return default
    return items[-1]
