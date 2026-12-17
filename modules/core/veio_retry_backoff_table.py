# -*- coding: utf-8 -*-
"""وحدة VEIO — جدول التراجع التصاعدي (veio_retry_backoff_table).

يحسب مهل إعادة المحاولة بمضاعفة أسية حتمية مع حد أقصى — أرقام
خالصة بلا ساعة ولا شبكة.

العقد:
- مهلة المحاولة رقم n (من صفر) = القاعدة × 2 أس n، مقصوصة عند
  الحد الأقصى.
- القاعدة عدد صحيح موجب؛ والحد الأقصى لا يقل عن القاعدة؛ ورقم
  المحاولة غير سالب.
- جدول_المهل يعيد قائمة محسوبة لعدد محاولات مطلوب حتميًا.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["BackoffError", "delay_for", "delay_table"]


class BackoffError(ValueError):
    """خطأ جدول التراجع — الرسائل عربية للمستخدم."""


def _require_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise BackoffError(name + " يجب أن يكون عددًا صحيحًا")


def delay_for(attempt: int, base_ms: int, max_ms: int) -> int:
    """يعيد مهلة المحاولة بالمللي ثانية.

    أمثلة:
    - (0, 100, 1000) تعطي 100 و(3, 100, 1000) تعطي 800 و
      (10, 100, 1000) تعطي 1000.

    العقد: التقطيع عند الحد الأقصى حصري؛ والمحاولة غير سالبة.
    """
    _require_int(attempt, "رقم المحاولة")
    _require_int(base_ms, "القاعدة")
    _require_int(max_ms, "الحد الأقصى")
    if attempt < 0:
        raise BackoffError("رقم المحاولة لا يمكن أن يكون سالبًا")
    if base_ms <= 0:
        raise BackoffError("القاعدة يجب أن تكون موجبة")
    if max_ms < base_ms:
        raise BackoffError("الحد الأقصى لا يمكن أن يقل عن القاعدة")
    return min(base_ms * (2 ** attempt), max_ms)


def delay_table(count: int, base_ms: int, max_ms: int) -> List[int]:
    """يبني جدول مهل لعدد محاولات محدد.

    أمثلة:
    - (4, 100, 1000) تعطي [100, 200, 400, 800].

    العقد: عدد المحاولات غير سالب؛ والصفر يعطي قائمة فارغة؛
    والترتيب تصاعدي حتى الحد.
    """
    _require_int(count, "عدد المحاولات")
    if count < 0:
        raise BackoffError("عدد المحاولات لا يمكن أن يكون سالبًا")
    return [delay_for(index, base_ms, max_ms) for index in range(count)]
