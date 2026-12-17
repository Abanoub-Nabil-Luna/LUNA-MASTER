# -*- coding: utf-8 -*-
"""وحدة LUNA — تحويل العرض الكامل إلى ASCII (luna_fullwidth_to_ascii).

جدول حرفي محاذى يحوّل المحارف ذات العرض الكامل الشائعة (أرقام
وحروف لاتينية وعلامات ترقيم) إلى مقابلاتها — نصوص خالصة.

العقد:
- الجدول سلسلتان متساويتا الطول موضعيًا: عرض كامل مقابل ASCII.
- المحارف غير الموجودة في الجدول تبقى كما هي (بما فيها العربية).
- is_fullwidth يفحص وجود محرف عرض كامل من الجدول واحدًا على الأقل.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["FullwidthError", "FULLWIDTH_CHARS", "ASCII_CHARS", "normalize_fullwidth", "is_fullwidth"]


class FullwidthError(ValueError):
    """خطأ تحويل العرض الكامل — الرسائل عربية للمستخدم."""


FULLWIDTH_CHARS = "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ！？：；（），．"
ASCII_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!?:;(),."


def _require_text(text) -> None:
    """يفرض نصًا وجدولًا محاذى."""
    if not isinstance(text, str):
        raise FullwidthError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)
    if len(FULLWIDTH_CHARS) != len(ASCII_CHARS):
        raise FullwidthError("جدول التحويل غير محاذى — خطأ برمجي")


def normalize_fullwidth(text: str) -> str:
    """يحوّل محارف العرض الكامل إلى ASCII حسب الجدول.

    أمثلة:
    - "２０２６" تعطي "2026"، و"（ملاحظة）" تبقى كما هي (عربية).

    العقد: حتمية تمامًا؛ وغير الجدول لا يُمس.
    """
    _require_text(text)
    output: list = []
    for char in text:
        index = FULLWIDTH_CHARS.find(char)
        output.append(ASCII_CHARS[index] if index >= 0 else char)
    return "".join(output)


def is_fullwidth(text: str) -> bool:
    """يفحص وجود محرف عرض كامل من الجدول.

    أمثلة:
    - "２０" تعطي True و"20" تعطي False.

    العقد: فحص حتمي نصي خالص.
    """
    _require_text(text)
    for char in text:
        if FULLWIDTH_CHARS.find(char) >= 0:
            return True
    return False
