# -*- coding: utf-8 -*-
"""وحدة LUNA — عدّاد الجمل (luna_sentence_split_count).

يعدّ الجمل غير الفارغة في نص عربي عند نهايات الجملة، حتميًا.

العقد:
- نهايات الجملة الثلاثة حصرًا: النقطة وعلامة الاستفهام
  العربية والتعجب.
- تتابع النهايات يُعدّ نهاية واحدة لا جملًا فارغة.
- الجملة تُعدّ فقط إن احوت محارف غير فراغية.
- النص الفارغ أو الفراغات يعطي صفرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["SentenceCountError", "SENTENCE_ENDINGS", "sentence_count"]

SENTENCE_ENDINGS = ".\u061f!"
_SENT_ENDINGS = SENTENCE_ENDINGS


class SentenceCountError(ValueError):
    """خطأ عدّاد الجمل — الرسائل عربية للمستخدم."""


def sentence_count(text):
    """يعيد عدد الجمل غير الفارغة في النص.

    أمثلة:
    - "أ. ب." تعطي 2، و"أ..؟" تعطي 1، و"" تعطي 0.

    العقد: النتيجة عدد صحيح غير سالب؛ والفارغ صفر.
    """
    if not isinstance(text, str):
        raise SentenceCountError("المدخل يجب أن يكون نصًا")
    count = 0
    current_has_content = False
    for ch in text:
        if ch in _SENT_ENDINGS:
            if current_has_content:
                count += 1
                current_has_content = False
            continue
        if ch != " " and ch != "\t" and ch != "\n" and ch != "\r":
            current_has_content = True
    if current_has_content:
        count += 1
    return count
