# -*- coding: utf-8 -*-
"""وحدة LUNA — أسماء علامات الترقيم العربية (luna_arabic_punct_names).

جدول حرفي من علامة الترقيم إلى اسمها العربي، مع فحص الاسم
العكسي — نصوص خالصة.

العقد:
- الجدول الست: الفاصلة "،" والنقطة "." والفاصلة المنقوطة "؛"
  والاستفهام "؟" والتعجب "!" والنقطتان ":".
- name_for_mark يعيد الاسم أو None لغير الجدول (لا خطأ).
- mark_for_name يعيد العلامة أو None؛ والبحث بالاسم بعد
  التطبيع (اقتطاع + حالة صغيرة لا تؤثر على العربية).
- غير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["PunctNamesError", "PUNCT_NAMES", "name_for_mark", "mark_for_name"]


class PunctNamesError(ValueError):
    """خطأ أسماء الترقيم — الرسائل عربية للمستخدم."""


PUNCT_NAMES = {
    "،": "فاصلة",
    ".": "نقطة",
    "؛": "فاصلة منقوطة",
    "؟": "استفهام",
    "!": "تعجب",
    ":": "نقطتان",
}


def _require_text(value, position: str) -> None:
    """يفرض نصًا."""
    if not isinstance(value, str):
        raise PunctNamesError(position + " يجب أن يكون نصًا، ووصل: " + type(value).__name__)


def name_for_mark(mark: str):
    """يعيد الاسم العربي للعلامة أو None.

    أمثلة:
    - "؟" تعطي "استفهام"، و"؟؟" تعطي None (ليست محرفًا واحدًا).

    العقد: المطابقة للمحرف الواحد حصرًا؛ وحتمية كاملة.
    """
    _require_text(mark, "العلامة")
    if len(mark) != 1:
        return None
    return PUNCT_NAMES.get(mark)


def mark_for_name(name: str):
    """يعيد العلامة للاسم العربي أو None.

    أمثلة:
    - "فاصلة" تعطي "،"، و"شرطة" تعطي None.

    العقد: البحث الاسمي بعد الاقتطاع؛ والجدول حرفي فقط.
    """
    _require_text(name, "الاسم")
    target = name.strip()
    for mark, label in PUNCT_NAMES.items():
        if label == target:
            return mark
    return None
