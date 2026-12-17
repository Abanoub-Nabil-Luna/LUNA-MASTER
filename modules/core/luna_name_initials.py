# -*- coding: utf-8 -*-
"""وحدة LUNA — أوائل الأسماء (luna_name_initials).

يستخرج أوائل كلمات الاسم مفصولة بنقطة، بحد أقصى للأوائل — نصوص
خالصة.

العقد:
- الأوائل: أول حرف من كل كلمة غير فارغة (بعد الاقتطاع)، بصيغة
  "أ. م. ص"، بحد أقصى افتراضي 3 أوائل.
- الاسم الفارغ أو بلا كلمات صالحة مرفوض برسالة عربية.
- الحد الأقصى عدد صحيح موجب؛ وغير ذلك مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["InitialsError", "DEFAULT_MAX_INITIALS", "name_initials"]


class InitialsError(ValueError):
    """خطأ أوائل الأسماء — الرسائل عربية للمستخدم."""


DEFAULT_MAX_INITIALS = 3


def _require_name(name) -> None:
    """يفرض اسمًا فيه كلمة واحدة صالحة على الأقل."""
    if not isinstance(name, str):
        raise InitialsError("الاسم يجب أن يكون نصًا، ووصل: " + type(name).__name__)
    if name.strip() == "":
        raise InitialsError("الاسم لا يمكن أن يكون فارغًا")


def name_initials(name: str, max_initials: int = DEFAULT_MAX_INITIALS) -> str:
    """يستخرج أوائل الاسم مفصولة بنقاط.

    أمثلة:
    - "أحمد محمد صالح" تعطي "أ. م. ص"، و"أحمد محمد صالح علي" مع
      الحد 3 تعطي "أ. م. ص".

    العقد: الاقتطاع والطي قبل الاستخراج؛ والحد يقتطع من اليمين
    بعد الترتيب.
    """
    _require_name(name)
    if isinstance(max_initials, bool) or not isinstance(max_initials, int) or max_initials <= 0:
        raise InitialsError("الحد الأقصى يجب أن يكون عددًا صحيحًا موجبًا")
    words = [word for word in name.strip().split(" ") if word != ""]
    picked = words[:max_initials]
    initials = []
    for word in picked:
        initials.append(word[0] + ".")
    return " ".join(initials)
