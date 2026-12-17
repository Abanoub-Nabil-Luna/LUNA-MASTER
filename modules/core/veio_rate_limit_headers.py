# -*- coding: utf-8 -*-
"""وحدة VEIO — قراءة ترويسات حدود المعدل (veio_rate_limit_headers).

يستخرج قيم الحد والمتبقي والتصفير من قاموس ترويسات بمطابقة غير
حساسة للحالة — أرقام خالصة بلا شبكة.

العقد:
- المفاتيح: X-RateLimit-Limit وX-RateLimit-Remaining و
  X-RateLimit-Reset، بالمطابقة بعد تحويل المفاتيح إلى صغيرة.
- القيم: عدد صحيح أو نص أرقام فقط؛ وغير ذلك مرفوض برسالة عربية.
- المفتاح الغائب يعطي None في موضعه؛ والقاموس غير القاموسي
  مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

from typing import Dict, Optional

__all__ = ["RateLimitHeadersError", "KEY_LIMIT", "KEY_REMAINING", "KEY_RESET", "parse_rate_limit"]


class RateLimitHeadersError(ValueError):
    """خطأ قراءة الترويسات — الرسائل عربية للمستخدم."""


KEY_LIMIT = "x-ratelimit-limit"
KEY_REMAINING = "x-ratelimit-remaining"
KEY_RESET = "x-ratelimit-reset"


def _to_int_or_none(value) -> Optional[int]:
    """يحول قيمة ترويسة إلى عدد صحيح أو None للغائب."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise RateLimitError_bool()
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    raise RateLimitHeadersError("قيمة الترويسة يجب أن تكون عددًا صحيحًا أو نص أرقام، ووصل: " + repr(value))


def RateLimitError_bool():
    """يرفع خطأ منطقية النوع برسالة عربية."""
    return RateLimitHeadersError("قيمة الترويسة لا يمكن أن تكون منطقية")


def _lookup(headers: Dict[str, object], key: str) -> object:
    """يبحث عن مفتاح بعد تحويل المفاتيح إلى صغيرة."""
    lowered = key.lower()
    for header_key, header_value in headers.items():
        if isinstance(header_key, str) and header_key.lower() == lowered:
            return header_value
    return None


def parse_rate_limit(headers: Dict[str, object]) -> Dict[str, Optional[int]]:
    """يستخرج الحد والمتبقي والتصفير من قاموس الترويسات.

    أمثلة:
    - {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": 59}
      تعطي {"limit": 60, "remaining": 59, "reset_seconds": None}.

    العقد: المفاتيح الثلاثة الثابتة؛ والغائب None؛ وحتمية كاملة.
    """
    if not isinstance(headers, dict):
        raise RateLimitHeadersError("الترويسات يجب أن تكون قاموسًا، ووصل: " + type(headers).__name__)
    return {
        "limit": _to_int_or_none(_lookup(headers, KEY_LIMIT)),
        "remaining": _to_int_or_none(_lookup(headers, KEY_REMAINING)),
        "reset_seconds": _to_int_or_none(_lookup(headers, KEY_RESET)),
    }
