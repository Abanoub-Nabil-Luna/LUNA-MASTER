# -*- coding: utf-8 -*-
"""وحدة LUNA — تجميع أرقام الهواتف (luna_phone_digit_grouping).

ينسّق سلسلة أرقام هاتف إلى مجموعات مفصولة بمسافات وفق مخطط تجميع
صريح (افتراضيًا 3-4-4 للهواتف المصرية)، ويوفر تحويل الأرقام
العربية-الهندية إلى ما يقابلها الغربي قبل التنسيق.

العقد:
- التنسيق يقبل الأرقام الغربية 0-9 فقط؛ والأرقام العربية-الهندية
  تمر أولًا في to_ascii_digits.
- مجموع طول المخطط يجب أن يساوي طول الأرقام وإلا رُفض الطلب.
- أي حرف غير رقمي أو سلسلة فارغة أو مخطط غير صحيح يرفع
  DigitGroupError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شبكة ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["DigitGroupError", "ARABIC_INDIC", "to_ascii_digits", "format_groups", "format_phone"]


class DigitGroupError(ValueError):
    """خطأ تجميع الأرقام — الرسائل عربية للمستخدم."""


ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"


def to_ascii_digits(text: str) -> str:
    """يحوّل الأرقام العربية-الهندية في النص إلى 0-9 ويبقي الباقي.

    أمثلة:
    - "٠١٠" تصير "010".
    - الحروف والمسافات تبقى كما هي.

    العقد: التحويل محرفي حتمي؛ والنص بلا أرقام هندية يعود كما هو.
    """
    if not isinstance(text, str):
        raise DigitGroupError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)
    out = []
    for ch in text:
        if ch in ARABIC_INDIC:
            out.append(str(ARABIC_INDIC.index(ch)))
        else:
            out.append(ch)
    return "".join(out)


def _validate_digits(digits: str) -> None:
    """يفرض أن السلسلة كلها أرقام غربية 0-9 وغير فارغة."""
    if not isinstance(digits, str):
        raise DigitGroupError("الأرقام يجب أن تكون نصًا، ووصل: " + type(digits).__name__)
    if not digits:
        raise DigitGroupError("سلسلة الأرقام لا يمكن أن تكون فارغة")
    for ch in digits:
        if ch not in "0123456789":
            raise DigitGroupError("محرف غير رقمي في السلسلة: " + ch)


def _validate_groups(groups) -> None:
    """يفرض مخطط تجميع صحيحًا: أعداد صحيحة موجبة."""
    if not isinstance(groups, (tuple, list)) or not groups:
        raise DigitGroupError("مخطط التجميع يجب أن يكون صفًا أو قائمة غير فارغة")
    for size in groups:
        if not isinstance(size, int) or isinstance(size, bool) or size < 1:
            raise DigitGroupError("حجم كل مجموعة يجب أن يكون عددًا صحيحًا 1 على الأقل")


def format_groups(digits: str, groups: Tuple[int, ...] = (3, 4, 4)) -> str:
    """يجمع الأرقام إلى مجموعات مفصولة بمسافة واحدة.

    أمثلة:
    - "01012345678" بالمخطط (3, 4, 4) تعطي "010 1234 5678".
    - "12345" بالمخطط (2, 3) تعطي "12 345".

    العقد: عدد المجموعات = طول المخطط؛ والفاصل مسافة واحدة؛
    وعدم تطابق الطول الكلي مرفض برسالة تذكر الطولين.
    """
    _validate_digits(digits)
    _validate_groups(groups)
    expected = sum(groups)
    if len(digits) != expected:
        raise DigitGroupError(
            "طول الأرقام " + str(len(digits)) + " لا يطابق مجموع المخطط " + str(expected)
        )
    parts: List[str] = []
    cursor = 0
    for size in groups:
        parts.append(digits[cursor:cursor + size])
        cursor += size
    return " ".join(parts)


def format_phone(digits: str) -> str:
    """ينسّق رقم هاتف بالتحويل التلقائي ثم مخطط 3-4-4.

    العقد: يقبل الأرقام العربية-الهندية ويحولها أولًا؛ والناتج دائمًا
    ثلاث مجموعات مفصولة بمسافتين فراغيتين واحدة بين كل مجموعتين.
    """
    return format_groups(to_ascii_digits(digits), (3, 4, 4))
