# -*- coding: utf-8 -*-
"""وحدة LUNA — مفتاح ترتيب بعد أداة التعريف (luna_leading_article_sort_key).

يعيد مفتاح ترتيب يتجاهل أداة التعريف "ال" في أول الاسم، حتميًا.

العقد:
- الاسم البادئ بـ"ال" ويزيد عنها حرفًا يعطي مفتاحًا بلاها.
- ما لا يبدأ بأداة تعريف يعطي نفسه بعد قص الفراغات.
- المفتاح نص غير فارغ حصرًا؛ والمدخل نصًا غير فارغ وإلا رفض.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["ArticleSortKeyError", "article_sort_key"]


class ArticleSortKeyError(ValueError):
    """خطأ مفتاح الترتيب — الرسائل عربية للمستخدم."""


def article_sort_key(name):
    """يعيد مفتاح الترتيب بعد إسقاط أداة التعريف.

    أمثلة:
    - "الخالدي" تعطي "خالدي"، و"أحمد" تعطي "أحمد".

    العقد: المفتاح غير فارغ؛ والإسقاط مرة واحدة فقط.
    """
    if not isinstance(name, str):
        raise ArticleSortKeyError("الاسم يجب أن يكون نصًا")
    trimmed = name.strip()
    if trimmed == "":
        raise ArticleSortKeyError("الاسم يجب أن يكون غير فارغ")
    if trimmed.startswith("ال") and len(trimmed) > 2:
        return trimmed[2:].strip()
    return trimmed
