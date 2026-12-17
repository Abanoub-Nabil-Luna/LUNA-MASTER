# -*- coding: utf-8 -*-
"""وحدة LUNA — مطابقة بادئة النص (luna_text_prefix_match).

يبحث عن أول بادئة من قائمة تبدأ بها جملة بعد قص الفراغات،
حتميًا.

العقد:
- القائمة تُفحص بترتيبها؛ وأول تطابق يُعاد حصرًا.
- لا تطابق يعطي صفرًا النصي فارغ لا خطأ.
- الفراغات البادئة تُقص قبل الفحص حصرًا لا بعده.
- المدخلان نصان حصرًا؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["PrefixMatchError", "match_prefix"]


class PrefixMatchError(ValueError):
    """خطأ مطابقة البادئة — الرسائل عربية للمستخدم."""


def match_prefix(text, prefixes):
    """يعيد أول بادئة تطابق بداية النص أو فارغًا.

    أمثلة:
    - ("افتح الموسيقى", ["شغل", "افتح"]) تعطي "افتح".
    - ("أغلق النافذة", ["افتح"]) تعطي "".

    العقد: الناتج إما إحدى البادئات أو فارغ؛ والقص قبل الفحص.
    """
    if not isinstance(text, str):
        raise PrefixMatchError("النص يجب أن يكون نصًا")
    if not isinstance(prefixes, (list, tuple)):
        raise PrefixMatchError("البادئات يجب أن تكون قائمة")
    for p in prefixes:
        if not isinstance(p, str):
            raise PrefixMatchError("كل بادئة يجب أن تكون نصًا")
    trimmed = text.lstrip()
    for p in prefixes:
        if p != "" and trimmed.startswith(p):
            return p
    return ""
