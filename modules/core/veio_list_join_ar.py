# -*- coding: utf-8 -*-
"""وحدة VEIO — عطف القوائم وعدّ العبارات بالعربية (veio_list_join_ar).

يعطف قائمة كلمات عربية بحرف العطف "و" ملتصقًا بالعنصر التالي،
ويكوّن عبارة عدّ وفق قواعد العدد العربية (المفرد للمفرد، والجمع
لـ 3..10، والمفرد من 11 فأكثر، و"لا" للصفر) — نصوص خالصة.

العقد:
- العطف: قائمة فارغة تعطي نصًا فارغًا؛ وعنصر واحد يعود كما هو؛
  وما فوق ذلك يفصل بمسافة و"و" ملتصقة بالتالي.
- عبارة العد: 0 تعطي "لا " + الجمع؛ و1 المفرد؛ و3..10 العدد + الجمع؛
  و11 فأكثر العدد + المفرد؛ والعدد الصحيح غير المنطقي ≥ 0 فقط.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["ListJoinError", "join_ar", "count_phrase"]


class ListJoinError(ValueError):
    """خطأ عطف القوائم — الرسائل عربية للمستخدم."""


def _require_count(count) -> None:
    """يفرض عددًا صحيحًا غير سالب دون منطقية."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise ListJoinError("العدد يجب أن يكون عددًا صحيحًا")
    if count < 0:
        raise ListJoinError("العدد لا يمكن أن يكون سالبًا، ووصل: " + str(count))


def join_ar(items: List[str]) -> str:
    """يعطف عناصر القائمة بـ "و" العربية الملتصقة.

    أمثلة:
    - ["تفاح", "ب", "ج"] تعطي "تفاح وب وج".

    العقد: العناصر غير النصية أو الفارغة مرفوضة؛ والترتيب محفوظ.
    """
    if not isinstance(items, (list, tuple)):
        raise ListJoinError("القائمة يجب أن تكون قائمة أو صفًا")
    for item in items:
        if not isinstance(item, str):
            raise ListJoinError("كل عنصر يجب أن يكون نصًا، ووصل: " + type(item).__name__)
        if item == "":
            raise ListJoinError("لا يمكن عطف عنصر فارغ")
    if len(items) == 0:
        return ""
    if len(items) == 1:
        return items[0]
    parts: List[str] = [items[0]]
    for item in items[1:]:
        parts.append("و" + item)
    return " ".join(parts)


def count_phrase(count: int, singular: str, plural: str) -> str:
    """يكوّن عبارة عدّ عربية صحيحة الاتفاق.

    أمثلة:
    - (0, "عنصر", "عناصر") تعطي "لا عناصر".
    - (3, "عنصر", "عناصر") تعطي "3 عناصر" و(11, ...) تعطي "11 عنصر".

    العقد: المفرد والجمع نصان غير فارغين؛ والقواعد حتمية كما في
    العقد.
    """
    _require_count(count)
    if not isinstance(singular, str) or not singular:
        raise ListJoinError("المفرد يجب أن يكون نصًا غير فارغ")
    if not isinstance(plural, str) or not plural:
        raise ListJoinError("الجمع يجب أن يكون نصًا غير فارغ")
    if count == 0:
        return "لا " + plural
    if count == 1:
        return singular
    if count <= 10:
        return str(count) + " " + plural
    return str(count) + " " + singular
