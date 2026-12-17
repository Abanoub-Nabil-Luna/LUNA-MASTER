# -*- coding: utf-8 -*-
"""وحدة LUNA — تباعد علامات الترقيم العربية (luna_punct_spacing_ar).

يصحح التباعد حول علامات الترقيم في النص العربي وفق قواعد حرفية:
لا فراغ قبل الفاصلة/النقطة، وفراغ واحد بعدها — بلا شبكة.

العقد:
- العلامات المعالجة حرفيًا: الفاصلة "،" والنقطة "." والفاصلة
  المنقوطة "؛" والاستفهام "؟" والتعجب "!" والنقطتان ":".
- الفراغ قبل العلامة يُحذف، وبعدها يبقى فراغ واحد إن وُجد نص بعده.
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
        pair = text[index:index + 2]
        if len(pair) == 2 and pair[0] == pair[1] and pair[0] in PUNCT_CHARS:
            return True
    return False


def fix_spacing(text: str) -> str:
    """يصحح الفراغ حول علامات الترقيم ويطوي التكرار المتشابه.

    أمثلة:
    - "كلام ، كلام" تعطي "كلام، كلام".

    العقد: حتمية تمامًا؛ ولا تلمس الأحرف غير العلامات.
    """
    _require_text(text)
    collapsed: list = []
    for char in text:
        if collapsed and char in PUNCT_CHARS and collapsed[-1] == char:
            continue
        collapsed.append(char)
    joined = "".join(collapsed)
    output_chars: list = []
    for index, char in enumerate(joined):
        if char == " " and index + 1 < len(joined) and joined[index + 1] in PUNCT_CHARS:
            continue
        output_chars.append(char)
        if char in PUNCT_CHARS:
            next_index = index + 1
            if next_index < len(joined) and joined[next_index] not in (" ", ""):
                output_chars.append(" ")
    return "".join(output_chars).strip()
