# -*- coding: utf-8 -*-
"""وحدة LUNA — قسمة الإدخالات صباحًا ومساءً (luna_morning_evening_split).

يقسم قائمة إدخالات (ساعة، نص) إلى قائمتين: صباحية ومسائية —
قوائم خالصة بترتيب الوارد.

العقد:
- الحدود الحرفية: الساعات 5..16 صباحًا، وما عداها (17..4) مساءً.
- الساعة عدد صحيح 0..23؛ وخارجها أو النص الفارغ مرفوض برسالة
  عربية.
- ترتيب الوارد محفوظ داخل كل قائمة؛ ولا فرز.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["SplitEntriesError", "MORNING_START", "MORNING_END", "split_morning_evening"]


class SplitEntriesError(ValueError):
    """خطأ قسمة الإدخالات — الرسائل عربية للمستخدم."""


MORNING_START = 5
MORNING_END = 16


def _require_entries(entries) -> None:
    """يفرض قائمة أزواج (ساعة، نص) صالحة."""
    if not isinstance(entries, (list, tuple)):
        raise SplitEntriesError("الإدخالات يجب أن تكون قائمة")
    for item in entries:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise SplitEntriesError("كل إدخال يجب أن يكون زوجًا (الساعة، النص)")
        hour, text = item
        if isinstance(hour, bool) or not isinstance(hour, int):
            raise SplitEntriesError("الساعة يجب أن تكون عددًا صحيحًا")
        if hour < 0 or hour > 23:
            raise SplitEntriesError("الساعة خارج النطاق 0..23، ووصل: " + str(hour))
        if not isinstance(text, str) or text == "":
            raise SplitEntriesError("نص الإدخال يجب أن يكون نصًا غير فارغ")


def split_morning_evening(entries) -> dict:
    """يقسم الإدخالات إلى صباحية ومسائية.

    أمثلة:
    - [(8, "درس"), (20, "مراجعة")] تعطي {"صباح": ["درس"], "مساء":
      ["مراجعة"]}.

    العقد: المفاتيح "صباح" و"مساء" دائمًا ولو بقائمة فارغة؛
      والترتيب كما ورد.
    """
    _require_entries(entries)
    morning: list = []
    evening: list = []
    for hour, text in entries:
        if MORNING_START <= hour <= MORNING_END:
            morning.append(text)
        else:
            evening.append(text)
    return {"صباح": morning, "مساء": evening}
