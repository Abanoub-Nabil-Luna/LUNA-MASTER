# -*- coding: utf-8 -*-
"""وحدة LUNA — خريطة ألقاب الاختصار (luna_abbrev_title_map).

جدول حرفي من اختصارات الألقاب العربية إلى صيغها الكاملة، مع
نص صيغة المخاطبة — نصوص خالصة.

العقد:
- الاختصارات المدعومة حرفيًا: "د." و"م." و"أ.د." و"الأستاذ".
- full_title يعيد الصيغة الكاملة أو None؛ وaddress_form يعيد
  صيغة المخاطبة "سيادة ال..." أو None.
- المطابقة بعد الاقتطاع حصرًا (الاختصارات حساسة الحالة لأنها
  عربية).
- غير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["AbbrevTitleError", "TITLE_MAP", "full_title", "address_form"]


class AbbrevTitleError(ValueError):
    """خطأ خريطة الألقاب — الرسائل عربية للمستخدم."""


TITLE_MAP = {
    "د.": ("دكتور", "سيادة الدكتور"),
    "م.": ("مهندس", "سيادة المهندس"),
    "أ.د.": ("أستاذ دكتور", "سيادة الأستاذ الدكتور"),
    "الأستاذ": ("أستاذ", "سيادة الأستاذ"),
}


def _require_text(value) -> None:
    """يفرض نصًا."""
    if not isinstance(value, str):
        raise AbbrevTitleError("اللقب يجب أن يكون نصًا، ووصل: " + type(value).__name__)


def full_title(abbrev: str):
    """يعيد الصيغة الكاملة للقب أو None.

    أمثلة:
    - "د." تعطي "دكتور"، و"بروفيسور" تعطي None.

    العقد: المطابقة الحرفية بعد الاقتطاع؛ وغير الجدول ليس خطأ.
    """
    _require_text(abbrev)
    key = abbrev.strip()
    entry = TITLE_MAP.get(key)
    return entry[0] if entry else None


def address_form(abbrev: str):
    """يعيد صيغة المخاطبة للقب أو None.

    أمثلة:
    - "م." تعطي "سيادة المهندس".

    العقد: النتيجة من جدول المخاطبة حصرًا؛ وغير الجدول None.
    """
    _require_text(abbrev)
    key = abbrev.strip()
    entry = TITLE_MAP.get(key)
    return entry[1] if entry else None
