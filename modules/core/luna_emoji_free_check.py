# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص خلو النص من الإيموجي (luna_emoji_free_check).

جدول إيموجي شائع مكتوب حرفيًا: كشف و存在 وجوده وإزالته من النص —
نصوص خالصة بلا تحليل يونيكود عميق.

العقد:
- الجدول عشرة رموز شائعة مكتوبة حرفيًا في ثابت EMOJI_MARKS.
- الكشف: وجود أي رمز من الجدول يعني وجود إيموجي.
- الإزالة: تحذف رموز الجدول فقط، وتبقي كل ما عداها (بما فيه
  العربية والترميم).
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["EmojiCheckError", "EMOJI_MARKS", "contains_emoji", "strip_emoji"]


class EmojiCheckError(ValueError):
    """خطأ فحص الإيموجي — الرسائل عربية للمستخدم."""


EMOJI_MARKS = ("😀", "😂", "👍", "❤", "🎉", "🔥", "⭐", "✅", "❌", "⚠")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise EmojiCheckError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def contains_emoji(text: str) -> bool:
    """يفحص وجود أي رمز من الجدول في النص.

    أمثلة:
    - "تم ✅" تعطي True، و"تم" تعطي False.

    العقد: الكشف من الجدول الحرفي حصرًا؛ وحتمية كاملة.
    """
    _require_text(text)
    for char in text:
        if char in EMOJI_MARKS:
            return True
    return False


def strip_emoji(text: str) -> str:
    """يحذف رموز الجدول من النص ويبقي كل ما عداها.

    أمثلة:
    - "تم ✅ بحمد الله" تعطي "تم  بحمد الله".

    العقد: حذف الرمز دون إعادة ترتيب؛ والفراغان المتجاوران بعد
    الحذف يبقيان كما هما (لا طي).
    """
    _require_text(text)
    output: list = []
    for char in text:
        if char in EMOJI_MARKS:
            continue
        output.append(char)
    return "".join(output)
