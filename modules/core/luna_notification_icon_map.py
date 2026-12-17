# -*- coding: utf-8 -*-
"""وحدة LUNA — خريطة أيقونات التنبيهات (luna_notification_icon_map).

جدول حتمي من نوع التنبيه إلى اسم الأيقونة، مع أيقونة افتراضية
آمنة — نصوص خالصة بلا واجهات.

العقد:
- الأنواع المدعومة حرفيًا: success وwarning وerror وinfo وsync.
- الأيقونة الافتراضية "icon_info" لكل نوع غير معروف، والدالة
  لا ترفض النوع غير المعروف بل تسقط للافتراضي.
- الأنواع تُطابَق بعد تحويل الحالة إلى صغيرة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["NotificationIconError", "ICON_MAP", "DEFAULT_ICON", "icon_for_kind", "known_kinds"]


class NotificationIconError(ValueError):
    """خطأ خريطة الأيقونات — الرسائل عربية للمستخدم."""


DEFAULT_ICON = "icon_info"

ICON_MAP: Dict[str, str] = {
    "success": "icon_success",
    "warning": "icon_warning",
    "error": "icon_error",
    "info": "icon_info",
    "sync": "icon_sync",
}


def known_kinds():
    """يعيد قائمة الأنواع المدعومة بترتيب الجدول.

    العقد: القائمة حرفية ثابتة في كل استدعاء.
    """
    return list(ICON_MAP.keys())


def icon_for_kind(kind: str) -> str:
    """يعيد اسم الأيقونة لنوع التنبيه أو الافتراضي.

    أمثلة:
    - "success" تعطي "icon_success"، و"unknown" تعطي "icon_info".

    العقد: النوع غير النصي مرفوض؛ والغير المعروف يسقط للافتراضي
    دون رفع خطأ.
    """
    if not isinstance(kind, str):
        raise NotificationIconError("نوع التنبيه يجب أن يكون نصًا، ووصل: " + type(kind).__name__)
    lowered = kind.strip().lower()
    return ICON_MAP.get(lowered, DEFAULT_ICON)
