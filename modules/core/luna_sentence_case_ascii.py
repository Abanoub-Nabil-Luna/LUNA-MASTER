# -*- coding: utf-8 -*-
"""luna_sentence_case_ascii — محوّل حالة الجُمل ASCII لنظام LUNA.

يحوّل نصًا إلى حالة الجُمل: أول حرف من كل جملة كبير والباقي صغير،
مع حفظ الاختصارات الحرفية (مثل LUNA وUSB) كما هي.

العقد:
1. to_sentence_case_ascii تستقبل نصًا (str) وتعيد نصًا بحالة الجُمل.
2. نهايات الجُمل هي المحارف . ! ? وما بعدها من مسافات بيضاء يُحفظ كما هو.
3. داخل كل جملة: أول حرف أبجدي ASCII ليس جزءًا من اختصار يُكتب كبيرًا،
   وبقية حروف ASCII الأبجدية غير الاختصارات تُصغَّر.
4. الاختصار: سلسلة متصلة من حرفين كبيرين ASCII فأكثر (LUNA، USB، TV) تُحفظ كما هي
   ولا تُعَد بداية جملة؛ حرف كبير مفرد لا يُعَد اختصارًا ويُصغَّر.
5. المحارف غير الأبجدية وأرقام ومحارف غير ASCII (كالعربية) تمر كما هي.
6. النص الفارغ أو من مسافات فقط يعيد نفسه.
7. حد معروف بصدق: اختصارات مثل "Dr." تُعامَل كنهاية جملة عادية فتصبح "Dr." كبيرة
   وبداية الجملة التالية كذلك؛ لا توجد قائمة استثناءات اختصارات.
8. أي نوع غير str يرفع SentenceCaseAsciiError (فئة فرعية من ValueError) برسالة عربية.
9. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

__all__ = ["SentenceCaseAsciiError", "sentence_count", "to_sentence_case_ascii"]

_TERMINATORS = ".!?"


class SentenceCaseAsciiError(ValueError):
    """خطأ في مدخلات محوّل حالة الجُمل ASCII."""


def _split_sentences(text):
    """تقسيم النص إلى مقاطع تنتهي بكلٍ منها بنهاية جملة (النهاية مضمنة)."""
    parts = []
    buf = []
    for ch in text:
        buf.append(ch)
        if ch in _TERMINATORS:
            parts.append("".join(buf))
            buf = []
    if buf:
        parts.append("".join(buf))
    return parts


def _acronym_flags(segment):
    """قائمة منطقية: True حيث الحرف ضمن اختصار (حرفان كبيران متصلان فأكثر)."""
    flags = [False] * len(segment)
    run_start = -1
    for i, ch in enumerate(segment):
        is_upper = ch.isascii() and ch.isalpha() and ch.isupper()
        if is_upper:
            if run_start < 0:
                run_start = i
        else:
            if run_start >= 0 and i - run_start >= 2:
                for j in range(run_start, i):
                    flags[j] = True
            run_start = -1
    if run_start >= 0 and len(segment) - run_start >= 2:
        for j in range(run_start, len(segment)):
            flags[j] = True
    return flags


def _fix_segment(segment):
    """تطبيق حالة الجملة على مقطع واحد مع صيانة الاختصارات."""
    flags = _acronym_flags(segment)
    out = []
    fixed = False
    for i, ch in enumerate(segment):
        is_ascii_alpha = ch.isascii() and ch.isalpha()
        if flags[i]:
            out.append(ch)
        elif is_ascii_alpha and not fixed:
            out.append(ch.upper())
            fixed = True
        elif is_ascii_alpha:
            out.append(ch.lower())
        else:
            out.append(ch)
    return "".join(out)


def to_sentence_case_ascii(text):
    """تحويل النص إلى حالة الجُمل وفق عقد الوحدة."""
    if not isinstance(text, str):
        raise SentenceCaseAsciiError("المدخل يجب أن يكون نصًا (str).")
    if not text.strip():
        return text
    return "".join(_fix_segment(s) for s in _split_sentences(text))


def sentence_count(text):
    """عدد الجُمل غير الفارغة (المقاطع ذات محارف غير مسافية)."""
    if not isinstance(text, str):
        raise SentenceCaseAsciiError("المدخل يجب أن يكون نصًا (str).")
    return sum(1 for s in _split_sentences(text) if s.strip())
