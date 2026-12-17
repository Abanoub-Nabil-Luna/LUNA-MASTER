# -*- coding: utf-8 -*-
"""وحدة VEIO — قائمة حظر إيموجي الحالة (veio_status_emoji_blocklist).

يفحص نص حالة واجهة ويرفض الرموز التعبيرية غير المسموحة فيه —
نصوص خالصة.

العقد:
- القائمة عشرة رموز شائعة مكتوبة حرفيًا في BLOCKED_EMOJI.
- is_clean(text): لا يحوي أي رمز من القائمة.
- first_blocked(text): أول رمز محظور أو None.
- remove_blocked(text): يحذف رموز القائمة ويبقي الباقي.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["EmojiBlocklistError", "BLOCKED_EMOJI", "is_clean", "first_blocked", "remove_blocked"]


class EmojiBlocklistError(ValueError):
    """خطأ قائمة الحظر — الرسائل عربية للمستخدم."""


BLOCKED_EMOJI = ("😀", "😎", "🔥", "💯", "🤖", "🎉", "👀", "🚀", "💛", "⚡")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise EmojiBlocklistError("نص الحالة يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def is_clean(text: str) -> bool:
    """يفحص خلو نص الحالة من الرموز المحظورة.

    أمثلة:
    - "جاهز" تعطي True، و"جاهز 🚀" تعطي False.

    العقد: الفحص من القائمة الحرفية حصرًا؛ وحتمية كاملة.
    """
    _require_text(text)
    for char in text:
        if char in BLOCKED_EMOJI:
            return False
    return True


def first_blocked(text: str):
    """يعيد أول رمز محظور أو None.

    أمثلة:
    - "أ ⚡ ب 🚀" تعطي "⚡".

    العقد: أول ورود بترتيب المحارف؛ ولا رمز يعطي None لا خطأ.
    """
    _require_text(text)
    for char in text:
        if char in BLOCKED_EMOJI:
            return char
    return None


def remove_blocked(text: str) -> str:
    """يحذف الرموز المحظورة ويبقي كل ما عداها.

    أمثلة:
    - "جاهز 🚀 الآن" تعطي "جاهز  الآن".

    العقد: حذف دون طي الفراغات الناتجة؛ وترتيب الباقي محفوظ.
    """
    _require_text(text)
    output: list = []
    for char in text:
        if char in BLOCKED_EMOJI:
            continue
        output.append(char)
    return "".join(output)
