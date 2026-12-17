# -*- coding: utf-8 -*-
"""وحدة LUNA — تباعد علامات الترقيم العربية (luna_punct_spacing_ar).

يصحح التباعد حول علامات الترقيم في النص العربي وفق قواعد حرفية:
لا فراغ قبل الفاصلة/النقطة، وفراغ واحد بعدها — بلا شبكة.

العقد:
- العلامات المعالجة حرفيًا: الفاصلة "،" والنقطة "." والفاصلة
  المنقوطة "؛" والاستفهام "؟" والتعجب "!" والنقطتان ":".
- الفراغ قبل العلامة يُحذف، وبعدها يبقى فراغ واحد إن وُجد نص بعده
  (الفراغات المتعددة بعدها تطوى إلى واحد).
- تكرار العلامات المتشابهة (مثل "،،") يطوى إلى واحدة.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["PunctSpacingError", "PUNCT_CHARS", "fix_spacing", "has_double_punct"]


class PunctSpacingError(ValueError):
    """خطأ تباعد الترقيم — الرسائل عربية للمستخدم."""


PUNCT_CHARS = ("،", ".", "؛", "؟", "!", ":")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise PunctSpacingError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def has_double_punct(text: str) -> bool:
    """يفحص وجود علامتين متطابقتين متتاليتين.

    أمثلة:
    - "بسم،، الله" تعطي True و"بسم، الله" تعطي False.

    العقد: فحص حتمي نصي خالص.
    """
    _require_text(text)
    for index in range(len(text) - 1):
        first = text[index]
        second = text[index + 1]
        if first == second and first in PUNCT_CHARS:
            return True
    return False


def fix_spacing(text: str) -> str:
    """يصحح الفراغ حول علامات الترقيم ويطوي التكرار المتشابه.

    أمثلة:
    - "كلام ، كلام" تعطي "كلام، كلام".

    العقد: حتمية تمامًا؛ ولا تلمس الأحرف غير العلامات؛ والفراغات
    المتعددة بعد العلامة تطوى إلى فراغ واحد.
    """
    _require_text(text)
    collapsed: list = []
    for char in text:
        if collapsed and char in PUNCT_CHARS and collapsed[-1] == char:
            continue
        collapsed.append(char)
    joined = "".join(collapsed)
    output: list = []
    length = len(joined)
    index = 0
    while index < length:
        char = joined[index]
        if char == " " and index + 1 < length and joined[index + 1] in PUNCT_CHARS:
            index += 1
            continue
        output.append(char)
        if char in PUNCT_CHARS:
            lookahead = index + 1
            while lookahead < length and joined[lookahead] == " ":
                lookahead += 1
            if lookahead < length:
                output.append(" ")
            index = lookahead
            continue
        index += 1
    return "".join(output).strip()
