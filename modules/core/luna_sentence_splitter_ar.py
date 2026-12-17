# -*- coding: utf-8 -*-
"""وحدة LUNA — قاطع الجمل العربية (luna_sentence_splitter_ar).

يقسم نصًا عربيًا إلى جمل عند نهاياتها (. ؟ ! …) بشرط أن يلي نهاية
الجملة فراغ أو نهاية النص، حتى لا تنكسر الأرقام العشرية مثل 3.5 —
وهو ملاحظة مقصودة في العقد لا سهو.

العقد:
- نهاية الجملة: محرف من SENTENCE_ENDERS يليه فراغ أو نهاية النص.
- الفاصلة "،" لا تقسم الجمل إطلاقًا.
- كل جملة تُشذّب فراغي طرفيها وتُحفظ علامة النهاية ملحقة بها؛
  وذيل بلا علامة نهاية يعود جملة أخيرة إن لم يكن فراغًا.
- نص فارغ أو فراغي يعطي قائمة فارغة؛ ونوع غير نصي يرفع
  SentenceError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["SentenceError", "SENTENCE_ENDERS", "split_sentences", "count_sentences"]


class SentenceError(ValueError):
    """خطأ قاطع الجمل — الرسائل عربية للمستخدم."""


SENTENCE_ENDERS = frozenset(".؟!…")

_WHITESPACE = " \t\n\r"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise SentenceError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def split_sentences(text: str) -> List[str]:
    """يقسم النص إلى جمل حسب قاعدة نهاية الجملة في العقد.

    أمثلة:
    - "أهلاً. كيف حالك؟" تعطي ["أهلاً.", "كيف حالك؟"].
    - "عدد 3.5 صحيح" تبقى جملة واحدة لأن النقطة يليها رقم.

    العقد: لا جملة فارغة في الناتج؛ والترتيب يطابق ترتيب النص؛
    وعلامة النهاية ملحقة بآخر محرف في جملتها.
    """
    _require_text(text)
    if not text.strip():
        return []
    sentences: List[str] = []
    current = ""
    for index, ch in enumerate(text):
        current += ch
        if ch in SENTENCE_ENDERS:
            next_is_break = (index + 1 == len(text)) or (text[index + 1] in _WHITESPACE)
            if next_is_break:
                trimmed = current.strip()
                if trimmed:
                    sentences.append(trimmed)
                current = ""
    tail = current.strip()
    if tail:
        sentences.append(tail)
    return sentences


def count_sentences(text: str) -> int:
    """يعد الجمل الناتجة عن التقسيم.

    العقد: الناتج يساوي طول split_sentences(text) بالضبط.
    """
    _require_text(text)
    return len(split_sentences(text))
