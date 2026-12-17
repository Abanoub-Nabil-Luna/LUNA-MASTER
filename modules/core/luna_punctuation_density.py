# -*- coding: utf-8 -*-
"""وحدة LUNA — كثافة علامات الترقيم (luna_punctuation_density).

يقيس نسبة علامات الترقيم إلى المحارف غير الفراغية كنسبة مئوية
صحيحة، حتميًا.

العقد:
- علامات الترقيم المعدودة: الفاصلة العربية واللاتينية والفاصلة
  المنقوطة باللغتين وعلامتا الاستفهام والتعجب والنقطة والنقطتان.
- المقام محارف غير فراغية حصرًا؛ والنص الفارغ يعطي صفرًا.
- النتيجة عدد صحيح من صفر إلى مئة بالقص.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["PunctuationDensityError", "punctuation_density_percent"]

_PUNCT = set(",.;:?!\u060c\u061b\u061f")


class PunctuationDensityError(ValueError):
    """خطأ كثافة الترقيم — الرسائل عربية للمستخدم."""


def punctuation_density_percent(text):
    """يعيد نسبة علامات الترقيم مئويًا بالقص نحو الأسفل.

    أمثلة:
    - "أ، ب." تعطي 28 بالتقريب للأسفل (2 من 7 = 28).
    - "أبجد" تعطي 0، و"" تعطي 0.

    العقد: النتيجة عدد صحيح 0 إلى 100 حصرًا؛ والفراغ خارج المقام.
    """
    if not isinstance(text, str):
        raise PunctuationDensityError("المدخل يجب أن يكون نصًا")
    marks = 0
    nonws = 0
    for ch in text:
        if ch == " " or ch == "\t" or ch == "\n" or ch == "\r":
            continue
        nonws += 1
        if ch in _PUNCT:
            marks += 1
    if nonws == 0:
        return 0
    value = marks * 100 // nonws
    if value > 100:
        value = 100
    return value
