# -*- coding: utf-8 -*-
"""وحدة LUNA — بصمات تحقق النصوص (luna_text_checksum_verifier).

تحسب بصمة حتمية قصيرة لنص (FNV-1a بعرض 64 بت) وبصمة جمع بسيطة
للمقارنة السريعة، وتتحقق من تطابق بصمة متوقعة — كل ذلك بلا ملفات
ولا شبكة ولا ساعة.

العقد:
- نفس النص يعطي نفس البصمة دائمًا على أي جهاز (ترميز UTF-8 ثابت).
- البصمة سداسية عشرية صغيرة بطول ثابت 16 محرفًا لـ FNV.
- نص متوقع لا يطابق البصمة الفعلية يرفع ChecksumError برسالة عربية
  في verify_or_raise، بينما verify تعيد False بلا خطأ.
- offscreen بالكامل: بلا واجهات ولا شبكة ولا ملفات.
"""

__all__ = ["ChecksumError", "FNV_OFFSET_BASIS", "checksum", "simple_sum", "verify", "verify_or_raise"]


class ChecksumError(ValueError):
    """خطأ تحقق البصمات — الرسائل عربية للمستخدم."""


# أساس FNV-1a بعرض 64 بت؛ بصمة النص الفارغ تساويه.
FNV_OFFSET_BASIS = 0xcbf29ce484222325

FNV_PRIME = 0x100000001b3
MASK_64 = 0xFFFFFFFFFFFFFFFF


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise ChecksumError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def checksum(text: str) -> str:
    """يحسب بصمة FNV-1a بعرض 64 بت كسداسي عشري صغير بطول 16.

    العقد: الطول 16 دائمًا؛ والنص الفارغ يعطي أساس FNV نفسه.
    """
    _require_text(text)
    h = FNV_OFFSET_BASIS
    for byte in text.encode("utf-8"):
        h = ((h ^ byte) * FNV_PRIME) & MASK_64
    return format(h, "016x")


def simple_sum(text: str) -> str:
    """يحسب بصمة جمع رموز يونيكود بمعامل 65536 كرقم عشري نصي.

    العقد: بصمة النص الفارغ "0"؛ والبصمة حتمية لكنها ضعيفة — للمقارنة
    السريعة فقط لا للسلامة.
    """
    _require_text(text)
    total = 0
    for ch in text:
        total += ord(ch)
    return str(total % 65536)


def verify(text: str, expected: str) -> bool:
    """يقارن بصمة النص بقيمة متوقعة بمقارنة غير حساسة لحالة الأحرف.

    العقد: القيمة المتوقعة غير النصية تعطي False لا خطأ؛ والبصمة
    الفعلية تُحسب من النص دائمًا.
    """
    _require_text(text)
    if not isinstance(expected, str):
        return False
    return checksum(text) == expected.strip().lower()


def verify_or_raise(text: str, expected: str) -> None:
    """يرفع ChecksumError عند عدم التطابق، ولا يعيد شيئًا عند التطابق.

    العقد: النجاح يعني أن verify(text, expected) تساوي True تمامًا.
    """
    if not verify(text, expected):
        raise ChecksumError(
            "البصمة لا تطابق: المتوقع " + str(expected) + " والفعلي " + checksum(text)
        )

