# -*- coding: utf-8 -*-
"""وحدة VEIO — خريطة أنواع الشبكة (veio_network_kind_map).

جدول حتمي من نوع الاتصال إلى وصفه العربي، مع سقوط آمن إلى "غير
معروف" — نصوص خالصة.

العقد:
- الأنواع المدعومة حرفيًا: wifi وethernet وloopback وvpn و
  cellular، بأوصافها العربية الثابتة.
- غير المعروف يسقط إلى "غير معروف" دون رفع خطأ؛ والنص غير النصي
  مرفوض برسالة عربية.
- المطابقة بعد الاقتطاع وتحويل الحالة إلى صغيرة.
- offscreen بالكامل: بلا واجهات ولا شبكة فعلية.
"""

from typing import Dict

__all__ = ["NetworkKindError", "KIND_LABELS", "FALLBACK_LABEL", "label_for_kind"]


class NetworkKindError(ValueError):
    """خطأ خريطة أنواع الشبكة — الرسائل عربية للمستخدم."""


FALLBACK_LABEL = "غير معروف"

KIND_LABELS: Dict[str, str] = {
    "wifi": "لاسلكي",
    "ethernet": "سلكي",
    "loopback": "محلي",
    "vpn": "شبكة خاصة",
    "cellular": "خلوي",
}


def label_for_kind(kind: str) -> str:
    """يعيد الوصف العربي لنوع الاتصال أو "غير معروف".

    أمثلة:
    - "wifi" تعطي "لاسلكي"، و"satellite" تعطي "غير معروف".

    العقد: النتيجة من جدول الخمسة أو السقوط؛ وحتمية كاملة.
    """
    if not isinstance(kind, str):
        raise NetworkKindError("نوع الاتصال يجب أن يكون نصًا، ووصل: " + type(kind).__name__)
    lowered = kind.strip().lower()
    return KIND_LABELS.get(lowered, FALLBACK_LABEL)
