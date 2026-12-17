# -*- coding: utf-8 -*-
"""luna_title_case_ascii — محوّل حالة العناوين ASCII لنظام LUNA.

يحوّل النصوص القصيرة إلى حالة العناوين الصحفية مع حماية المحارف غير ASCII،
مثل عناوين المقالات وأزرار الواجهة والأسطر الترويجية.

العقد:
1. to_title_case_ascii تستقبل نصًا (str) وتعيد نصًا بحالة العناوين.
2. أول حرف أبجدي ASCII في كل كلمة يُكتب كبيرًا وبقية حروف الكلمة الأبجدية ASCII صغيرة.
3. الكلمات الثانوية في منتصف النص تبقى صغيرة بالكامل (انظر MINOR_WORDS)
   ما لم تكن أول كلمة أو آخر كلمة في النص كله.
4. المحارف غير الأبجدية (أرقام، ترقيم، محارف غير ASCII كالعربية) تمر كما هي
   ولا تكسر قاعدة الكلمة ولا تُعَدّ بداية كلمة جديدة.
5. فواصل المسافات البيضاء (مسافات، أسطر، جدولة) تُحفظ حرفيًا كما وردت.
6. النص الفارغ أو المكوّن من مسافات فقط يعيد نفسه دون تغيير.
7. أي نوع غير str يرفع TitleCaseAsciiError (فئة فرعية من ValueError) برسالة عربية.
8. الدوال نقية: لا تقرأ ولا تعدّل أي حالة خارجية ولا تطبع.
"""

from __future__ import annotations

import re

__all__ = ["MINOR_WORDS", "TitleCaseAsciiError", "to_title_case_ascii"]

# كلمات تُترك بحروف صغيرة في منتصف العنوان وفق الأسلوب الصحفي.
MINOR_WORDS = frozenset({
    "a", "an", "and", "as", "at", "but", "by", "for", "in",
    "nor", "of", "on", "or", "per", "the", "to", "vs", "via",
})

_SPLIT_RE = re.compile(r"(\s+)")


class TitleCaseAsciiError(ValueError):
    """خطأ في مدخلات محوّل حالة العناوين ASCII."""


def _ascii_letters(word):
    """أحرف الكلمة الأبجدية ASCII فقط بأحرف صغيرة."""
    return "".join(ch for ch in word if ch.isascii() and ch.isalpha()).lower()


def _capitalize_ascii(word):
    """أول حرف ASCII كبير والباقي صغير؛ غير الأبجدي يمر كما هو."""
    out = []
    seen = False
    for ch in word:
        if ch.isascii() and ch.isalpha():
            out.append(ch.upper() if not seen else ch.lower())
            seen = True
        else:
            out.append(ch)
    return "".join(out)


def _lower_ascii(word):
    """تصغير كل الأحرف الأبجدية ASCII وترك الباقي."""
    return "".join(
        ch.lower() if (ch.isascii() and ch.isalpha()) else ch for ch in word
    )


def to_title_case_ascii(text):
    """تحويل النص إلى حالة العناوين وفق عقد الوحدة."""
    if not isinstance(text, str):
        raise TitleCaseAsciiError("المدخل يجب أن يكون نصًا (str).")
    parts = _SPLIT_RE.split(text)
    word_idx = [i for i, p in enumerate(parts) if p and not p.isspace()]
    if not word_idx:
        return text
    first_i, last_i = word_idx[0], word_idx[-1]
    out = []
    for i, p in enumerate(parts):
        if i == first_i or i == last_i:
            out.append(_capitalize_ascii(p))
        elif p and not p.isspace() and _ascii_letters(p) in MINOR_WORDS:
            out.append(_lower_ascii(p))
        else:
            out.append(_capitalize_ascii(p))
    return "".join(out)
