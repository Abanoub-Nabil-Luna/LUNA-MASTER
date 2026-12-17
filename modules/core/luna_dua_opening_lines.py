# -*- coding: utf-8 -*-
"""وحدة LUNA — أسطر الافتتاح الدعوية (luna_dua_opening_lines).

قائمة ثابتة من خمسة أسطر افتتاح دعوية تُجلب بالفهرس، حتميًا.

العقد:
- خمسة أسطر حصرًا بترتيب ثابت؛ والفهرس من صفر إلى أربعة.
- الفهرس خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الأسطر نصوص عربية نقية بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["DuaLinesError", "OPENING_LINES", "opening_line", "OPENING_LINES_COUNT"]

OPENING_LINES_COUNT = 5

OPENING_LINES = (
    "اللهم بارك في يومي واجعل خيره أمامه",
    "أعوذ بك من هموم اليوم وأحزانه",
    "اللهم افتح لي أبواب فضلك اليوم",
    "ارزقني في يومي برًّا وتقوى",
    "الحمد لله الذي أحيا بعد ما أمات",
)


class DuaLinesError(ValueError):
    """خطأ أسطر الافتتاح — الرسائل عربية للمستخدم."""


def opening_line(index):
    """يعيد سطر الافتتاح عند الفهرس المطلوب من صفر إلى أربعة.

    أمثلة:
    - 0 تعطي أول سطر، و4 تعطي آخر سطر.

    العقد: النتيجة من OPENING_LINES حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(index, bool) or not isinstance(index, int):
        raise DuaLinesError("الفهرس يجب أن يكون عددًا صحيحًا")
    if index < 0 or index >= OPENING_LINES_COUNT:
        raise DuaLinesError("الفهرس خارج المدى من صفر إلى أربعة")
    return OPENING_LINES[index]
