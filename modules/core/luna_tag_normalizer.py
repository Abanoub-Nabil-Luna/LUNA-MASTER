# -*- coding: utf-8 -*-
"""وحدة LUNA — تطبيع الوسوم العربية (luna_tag_normalizer).

يوحّد الوسوم النصية قبل الفهرسة: اقتطاع الفراغات، طي الفراغات
الداخلية، وأدنى/أقصى طول مع مرادفات مكتوبة حرفيًا — بلا أي ساعة
ولا شبكة.

العقد:
- التطبيع: فراغات الطرفين تُقتطع، والفراغات الداخلية المتتابعة
  تطوى إلى فراغ واحد، والأحرف تبقى كما هي (بلا تغيير حالة).
- الوسم الفارغ بعد الاقتطاع مرفوض، وأي أطوال تخرج عن [1, 64]
  مرفوضة برسالة عربية تذكر الحد.
- المرادفات: جدول حرفي خالص مثل "tmam"→"تمام" و"error"→"خطأ".
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["TagNormalizeError", "TAG_ALIASES", "TAG_MIN", "TAG_MAX", "normalize_tag", "alias_tag"]


class TagNormalizeError(ValueError):
    """خطأ تطبيع الوسوم — الرسائل عربية للمستخدم."""


TAG_MIN = 1
TAG_MAX = 64

TAG_ALIASES: Dict[str, str] = {
    "tmam": "تمام",
    "error": "خطأ",
    "todo": "مهمة",
    "ok": "سليم",
}


def _require_tag(tag) -> None:
    """يفرض نصًا ضمن [1, 64] بعد الاقتطاع."""
    if not isinstance(tag, str):
        raise TagNormalizeError("الوسم يجب أن يكون نصًا، ووصل: " + type(tag).__name__)
    stripped = tag.strip()
    if stripped == "":
        raise TagNormalizeError("الوسم لا يمكن أن يكون فارغًا")
    if len(stripped) < TAG_MIN or len(stripped) > TAG_MAX:
        raise TagNormalizeError(
            "طول الوسم خارج النطاق " + str(TAG_MIN) + ".." + str(TAG_MAX) + "، ووصل: " + str(len(stripped))
        )


def normalize_tag(tag: str) -> str:
    """يطبّع وسمًا واحدًا: اقتطاع الأطراف وطي الفراغات الداخلية.

    أمثلة:
    - "  مهمة   عاجلة  " تعطي "مهمة عاجلة".

    العقد: حتمية تمامًا، وبلا تغيير حالة للأحرف.
    """
    _require_tag(tag)
    stripped = tag.strip()
    parts = [part for part in stripped.split(" ") if part != ""]
    return " ".join(parts)


def alias_tag(tag: str) -> str:
    """يترجم الوسم المطبَّع عبر جدول المرادفات إن وُجد، وإلا يعيده.

    أمثلة:
    - "tmam" تعطي "تمام"، و"مهمة" تعطي "مهمة".

    العقد: البحث بعد التطبيع حصرًا؛ والجدول حرفي فقط.
    """
    normalized = normalize_tag(tag)
    lowered = normalized.lower()
    return TAG_ALIASES.get(lowered, normalized)
