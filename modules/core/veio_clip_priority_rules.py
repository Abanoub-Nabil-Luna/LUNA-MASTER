# -*- coding: utf-8 -*-
"""وحدة VEIO — أولوية اقتطاع المحتوى (veio_clip_priority_rules).

يقرر أي أسطر المحفوظة تُقتطع عند تجاوز حجم العرض: الأسطر ذات
الأولوية العالية تبقى أولًا، والعناوين لا تُقتطع أبدًا — بلا
ساعة ولا شبكة.

العقد:
- الأولويات الحرفية: "title" (لا يُقتطع)، ثم "summary"، ثم "body".
- الإدخال قائمة أسطر على شكل (first_class, text)؛ والترتيب:
  تُحفظ عناوين بلا حد، ثم الملخصات حتى الحد، ثم المتون بترتيبها
  الأصلي داخل كل فئة.
- الفئة غير المعروفة تعامل معاملة المتون.
- النتيجة قائمة نصوص محفوظة فقط، بترتيب الإدخال النسبي داخل كل
  فئة ثم بترتيب الفئات (عنوان ثم ملخص ثم متن).
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["ClipPriorityError", "PRIORITIES", "clip_lines"]


class ClipPriorityError(ValueError):
    """خطأ أولوية الاقتطاع — الرسائل عربية للمستخدم."""


PRIORITIES = ("title", "summary", "body")


def _require_lines(lines) -> None:
    """يفرض قائمة أزواج صالحة."""
    if not isinstance(lines, (list, tuple)):
        raise ClipPriorityError("الأسطر يجب أن تكون قائمة")
    for item in lines:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ClipPriorityError("كل سطر يجب أن يكون زوجًا (الفئة، النص)")
        first_class, text = item
        if not isinstance(first_class, str):
            raise ClipPriorityError("فئة السطر يجب أن تكون نصًا")
        if not isinstance(text, str):
            raise ClipPriorityError("نص السطر يجب أن يكون نصًا")


def _require_limit(limit) -> None:
    """يفرض حدًا صحيحًا غير سالب."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
        raise ClipPriorityError("الحد يجب أن يكون عددًا صحيحًا غير سالب")


def clip_lines(lines: List[Tuple[str, str]], limit: int) -> List[str]:
    """يحفظ حتى limit سطرًا حسب الأولوية ويحفظ العناوين دائمًا.

    أمثلة:
    - زوجان من المتون وlimit=1 يحفظ الأول فقط.

    العقد: العناوين خارج العد؛ وترتيب النتيجة: العناوين ثم
    الملخصات ثم المتون، وداخل الفئة ترتيب الإدخال.
    """
    _require_lines(lines)
    _require_limit(limit)
    titles = [text for first_class, text in lines if first_class == "title"]
    summaries = [text for first_class, text in lines if first_class == "summary"]
    bodies = [text for first_class, text in lines if first_class not in ("title", "summary")]
    kept: List[str] = []
    kept.extend(titles)
    remaining = max(0, limit - len(titles))
    for text in summaries:
        if len(kept) - len(titles) >= remaining:
            break
        kept.append(text)
    room = max(0, limit - len(kept))
    kept.extend(bodies[:room])
    return kept
