# -*- coding: utf-8 -*-
"""وحدة LUNA — بتر النصوص بعلامة حذف (luna_text_truncation_ellipsis).

يقصّ النص الطويل إلى حد أقصى صريح مع علامة حذف، أو يقطع عند حدود
الكلمات حتى لا تنشطر كلمة في المنتصف — قواعد عرض خالصة بلا واجهة.

العقد:
- النص ضمن الحد يعود كما هو دون أي علامة.
- النص الأطول يُقص إلى الحد بالضبط، وعلامة الحذف جزء من الحد لا
  زيادة عليه.
- الحد يجب أن يسمح بعلامة الحذف ومحرف واحد على الأقل منها؛ والقص
  بالكلمات يضمن طولًا ≤ الحد دائمًا.
- نوع غير نصي أو حد غير صحيح يرفع TruncationError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TruncationError", "DEFAULT_ELLIPSIS", "truncate", "truncate_words"]


class TruncationError(ValueError):
    """خطأ بتر النصوص — الرسائل عربية للمستخدم."""


DEFAULT_ELLIPSIS = "…"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise TruncationError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _require_limit(max_len, ellipsis: str) -> None:
    """يفرض حدًا صحيحًا يتسع لعلامة الحذف ومحرف واحد."""
    if not isinstance(max_len, int) or isinstance(max_len, bool):
        raise TruncationError("الحد يجب أن يكون عددًا صحيحًا")
    if not isinstance(ellipsis, str) or not ellipsis:
        raise TruncationError("علامة الحذف يجب أن تكون نصًا غير فارغ")
    if max_len < len(ellipsis) + 1:
        raise TruncationError(
            "الحد " + str(max_len) + " أصغر من علامة الحذف ومحرف واحد (" + str(len(ellipsis) + 1) + ")"
        )


def truncate(text: str, max_len: int, ellipsis: str = DEFAULT_ELLIPSIS) -> str:
    """يقص النص إلى الحد مع علامة الحذف عند التجاوز.

    أمثلة:
    - نص طوله 20 بحد 10 يعطي أول 9 محارف ثم "…".
    - نص ضمن الحد يعود كما هو بلا علامة.

    العقد: طول الناتج ≤ max_len دائمًا؛ والنص القصير لا يتغير إطلاقًا.
    """
    _require_text(text)
    _require_limit(max_len, ellipsis)
    if len(text) <= max_len:
        return text
    keep = max_len - len(ellipsis)
    return text[:keep] + ellipsis


def truncate_words(text: str, max_len: int, ellipsis: str = DEFAULT_ELLIPSIS) -> str:
    """يقص النص عند آخر فراغ داخل الحد قبل علامة الحذف.

    أمثلة:
    - "كلمة كلمة كلمة" بحد 12 يعطي "كلمة كلمة…" بلا كلمة منشقة.

    العقد: الناتج ≤ الحد دائمًا؛ وإن لم يوجد فراغ داخل الحد يُقص قصًا
    صلبًا كما في truncate؛ والنص القصير لا يتغير.
    """
    _require_text(text)
    _require_limit(max_len, ellipsis)
    if len(text) <= max_len:
        return text
    keep = max_len - len(ellipsis)
    window = text[:keep]
    if " " not in window:
        return window + ellipsis
    cut = window.rfind(" ")
    return window[:cut] + ellipsis
